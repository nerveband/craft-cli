package api

import (
	"os"
	"strings"
	"testing"
	"time"

	"github.com/ashrafali/craft-cli/internal/models"
)

func liveRESTClient(t *testing.T) *Client {
	t.Helper()
	if os.Getenv("CRAFT_LIVE_TESTS") != "1" {
		t.Skip("set CRAFT_LIVE_TESTS=1 to run live REST tests")
	}
	url := firstEnv("CRAFT_LIVE_REST_URL", "CRAFT_API_URL")
	if url == "" {
		t.Skip("set CRAFT_LIVE_REST_URL or CRAFT_API_URL")
	}
	key := firstEnv("CRAFT_LIVE_REST_KEY", "CRAFT_API_KEY")
	if key != "" {
		return NewClientWithKey(url, key)
	}
	return NewClient(url)
}

func requireLiveMutations(t *testing.T) {
	t.Helper()
	if os.Getenv("CRAFT_LIVE_TESTS") != "1" || os.Getenv("CRAFT_LIVE_MUTATION_TESTS") != "1" {
		t.Skip("set CRAFT_LIVE_TESTS=1 and CRAFT_LIVE_MUTATION_TESTS=1 to run live mutation tests")
	}
}

func liveArtifactPrefix() string {
	return "craft-cli-live-test-" + time.Now().Format("20060102-150405")
}

func firstEnv(names ...string) string {
	for _, name := range names {
		if value := os.Getenv(name); value != "" {
			return value
		}
	}
	return ""
}

// TestLiveRESTRead is the scheduled upstream smoke test: read-only calls for the
// REST surfaces the CLI depends on, asserting the fields the CLI reads are present.
// JSON decoding ignores renamed fields, so empty IDs are the signal for a rename.
func TestLiveRESTRead(t *testing.T) {
	client := liveRESTClient(t)

	conn, err := client.GetConnection()
	if err != nil {
		t.Fatalf("GetConnection() live error = %v", err)
	}
	if conn.Space.ID == "" {
		t.Error("connection: space.id missing")
	}

	docs, err := client.GetDocumentsFiltered("", "")
	if err != nil {
		t.Fatalf("GetDocumentsFiltered() live error = %v", err)
	}
	if len(docs.Items) == 0 {
		t.Fatal("documents: no items; smoke endpoint needs at least one document")
	}
	for _, d := range docs.Items {
		if d.ID == "" {
			t.Fatalf("documents: item without id: %+v", d)
		}
	}

	blocks, err := client.GetDocumentBlocksWithDepth(docs.Items[0].ID, 1)
	if err != nil {
		t.Fatalf("GetDocumentBlocks() live error = %v", err)
	}
	if blocks.ID == "" || blocks.Type == "" {
		t.Errorf("blocks: root id/type missing: id=%q type=%q", blocks.ID, blocks.Type)
	}
	for _, b := range blocks.Content {
		if b.ID == "" || b.Type == "" {
			t.Errorf("blocks: child id/type missing: id=%q type=%q", b.ID, b.Type)
		}
	}

	if _, err := client.SearchDocumentsAdvanced("test", SearchOptions{}); err != nil {
		t.Fatalf("SearchDocumentsAdvanced() live error = %v", err)
	}

	folders, err := client.GetFolders()
	if err != nil {
		t.Fatalf("GetFolders() live error = %v", err)
	}
	for _, f := range folders.Items {
		if f.ID == "" {
			t.Errorf("folders: item without id: %+v", f)
		}
	}

	tasks, err := client.GetTasks("active")
	if err != nil {
		t.Fatalf("GetTasks() live error = %v", err)
	}
	for _, task := range tasks.Items {
		if task.ID == "" || task.State == "" {
			t.Errorf("tasks: id/state missing: %+v", task)
		}
	}

	collections, err := client.GetCollections("")
	if err != nil {
		t.Fatalf("GetCollections() live error = %v", err)
	}
	for _, c := range collections.Items {
		if c.ID == "" || c.DocumentID == "" {
			t.Errorf("collections: id/documentId missing: %+v", c)
		}
	}
	if len(collections.Items) > 0 {
		items, err := client.GetCollectionItems(collections.Items[0].ID, 1)
		if err != nil {
			t.Fatalf("GetCollectionItems() live error = %v", err)
		}
		for _, item := range items.Items {
			if item.ID == "" {
				t.Errorf("collection items: item without id: %+v", item)
			}
		}
	}
}

func TestLiveRESTWriteOnlyState(t *testing.T) {
	if os.Getenv("CRAFT_LIVE_TESTS") != "1" {
		t.Skip("set CRAFT_LIVE_TESTS=1 to run live write-only state test")
	}
	url := os.Getenv("CRAFT_LIVE_WRITEONLY_URL")
	if url == "" {
		t.Skip("set CRAFT_LIVE_WRITEONLY_URL")
	}
	client := NewClient(url)
	_, err := client.GetDocumentsFiltered("", "")
	if err != nil {
		t.Logf("write-only read failed cleanly: %v", err)
		return
	}
	t.Log("write-only read returned limited data; endpoint allows this state")
}

func TestLiveRESTMutationCreateUpdateDelete(t *testing.T) {
	requireLiveMutations(t)
	client := liveRESTClient(t)
	prefix := liveArtifactPrefix()

	doc, err := client.CreateDocument(&models.CreateDocumentRequest{
		Title:    prefix,
		Markdown: "temporary craft-cli live test document",
	})
	if err != nil {
		t.Fatalf("CreateDocument() live error = %v", err)
	}
	if !strings.HasPrefix(doc.Title, "craft-cli-live-test-") {
		t.Fatalf("refusing to mutate unexpected title %q", doc.Title)
	}
	t.Cleanup(func() {
		if err := client.DeleteDocument(doc.ID); err != nil {
			t.Logf("cleanup DeleteDocument(%s) failed: %v", doc.ID, err)
		}
	})

	if _, err := client.UpdateDocument(doc.ID, &models.UpdateDocumentRequest{Markdown: "live update"}); err != nil {
		t.Fatalf("UpdateDocument() live error = %v", err)
	}

	task, err := client.AddTask(prefix+" task", "inbox", "", "", "", nil)
	if err != nil {
		t.Fatalf("AddTask() live error = %v", err)
	}
	t.Cleanup(func() {
		if err := client.DeleteTask(task.ID); err != nil {
			t.Logf("cleanup DeleteTask(%s) failed: %v", task.ID, err)
		}
	})
	if err := client.UpdateTask(task.ID, "done", "", "", nil); err != nil {
		t.Fatalf("UpdateTask() live error = %v", err)
	}
	if err := client.DeleteTask(task.ID); err != nil {
		t.Fatalf("DeleteTask() live error = %v", err)
	}
}
