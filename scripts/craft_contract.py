#!/usr/bin/env python3
"""Extract Craft's embedded OpenAPI data without executing remote JavaScript."""
import argparse, hashlib, json, pathlib, re, sys, urllib.request

class DataParser:
    def __init__(self, text): self.text, self.pos, self.refs = text, 0, {}
    def value(self):
        s = self.text
        while s[self.pos].isspace(): self.pos += 1
        ref = re.match(r'\$R\[(\d+)\]', s[self.pos:])
        if ref:
            self.pos += len(ref[0]); key = int(ref[1])
            if s[self.pos:self.pos+1] == '=':
                self.pos += 1; v = self.value(); self.refs[key] = v; return v
            if key not in self.refs: raise ValueError('Unresolved loader reference')
            return self.refs[key]
        c = s[self.pos]
        if c == '"':
            end = self.pos + 1
            while end < len(s):
                if s[end] == '\\': end += 2; continue
                if s[end] == '"': break
                end += 1
            token = s[self.pos:end+1]
            token = re.sub(r'\\x([0-9A-Fa-f]{2})', lambda m: '\\u00'+m[1], token)
            token = token.replace("\\'", "'").replace('\\v', '\\u000b')
            v = json.loads(token); self.pos = end + 1; return v
        if c in '{[':
            obj = {} if c == '{' else []; end = '}' if c == '{' else ']'; self.pos += 1
            while s[self.pos] != end:
                if c == '{':
                    if s[self.pos] == '"': key = self.value()
                    else:
                        match = re.match(r'(?:[A-Za-z_$][\w$]*|[0-9]+)', s[self.pos:])
                        if not match: raise ValueError('Invalid object key')
                        key = match[0]; self.pos += len(key)
                    if s[self.pos] != ':': raise ValueError('Expected colon')
                    self.pos += 1; obj[key] = self.value()
                else: obj.append(self.value())
                if s[self.pos] == ',': self.pos += 1
                elif s[self.pos] != end: raise ValueError('Invalid separator')
            self.pos += 1; return obj
        for token, value in [('!0', True), ('!1', False), ('true', True), ('false', False), ('null', None), ('void 0', None), ('undefined', None)]:
            if s.startswith(token, self.pos): self.pos += len(token); return value
        match = re.match(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?', s[self.pos:])
        if not match: raise ValueError('Unsupported loader data near position '+str(self.pos))
        self.pos += len(match[0]); return json.loads(match[0])

def extract(html):
    start = html.find('{openapi:')
    if start < 0: raise ValueError('Craft page has no embedded OpenAPI document')
    result = DataParser(html[start:]).value()
    if not isinstance(result.get('paths'), dict): raise ValueError('Missing paths')
    return result

def canonical(spec): return json.dumps(spec, sort_keys=True, ensure_ascii=True, separators=(',', ':'))

# Drift classification. Exit codes of --check: 0 identical, 10 non-breaking drift
# (additive or documentation-only), 1 breaking drift.
DOC_KEYS = {'description', 'title', 'summary', 'example', 'examples', 'externalDocs', 'x-displayName'}
# Constraint values the CLI passes through to Craft without validating locally.
CONSTRAINT_KEYS = {'pattern', 'minLength', 'maxLength', 'minimum', 'maximum', 'minItems', 'maxItems', 'default'}
# Changes to these on an existing node can break callers.
SHAPE_KEYS = {'type', 'format', 'in', 'nullable', 'const', '$ref', 'openapi'}

def _is_request(path): return 'requestBody' in path or 'parameters' in path

def _keyed(items):
    """Key list items by title or name when every item has a unique one, else by index."""
    for field in ('name', 'title'):
        if items and all(isinstance(i, dict) and isinstance(i.get(field), str) for i in items):
            keys = [i[field] + ('@' + i['in'] if 'in' in i else '') for i in items]
            if len(set(keys)) == len(keys): return dict(zip(keys, items))
    return {str(n): i for n, i in enumerate(items)}

def classify(old, new, path='', out=None):
    """Return [(level, path, detail)], level in {'breaking', 'additive'}."""
    out = [] if out is None else out
    req = _is_request(path)
    if isinstance(old, dict) and isinstance(new, dict):
        for k in sorted(set(old) | set(new)):
            here = path + '/' + k
            if k in DOC_KEYS: continue
            if k not in new:
                if k == 'required': out.append(('additive', here, 'required list removed'))
                elif k in CONSTRAINT_KEYS: out.append(('additive', here, 'constraint removed'))
                else: out.append(('breaking', here, 'removed'))
            elif k not in old:
                if k == 'required': out.append(('breaking' if req else 'additive', here, 'required added'))
                elif k in CONSTRAINT_KEYS: out.append(('additive', here, 'constraint added'))
                elif k in SHAPE_KEYS: out.append(('breaking', here, 'shape key added'))
                else: out.append(('additive', here, 'added'))
            else: classify(old[k], new[k], here, out)
    elif isinstance(old, list) and isinstance(new, list):
        leaf = path.rsplit('/', 1)[-1]
        if leaf in ('required', 'enum') and all(not isinstance(i, (dict, list)) for i in old + new):
            for v in sorted(set(map(str, old)) - set(map(str, new))):
                out.append(('additive' if leaf == 'required' else 'breaking', path, leaf + ' dropped ' + v))
            for v in sorted(set(map(str, new)) - set(map(str, old))):
                out.append(('breaking' if leaf == 'required' and req else 'additive', path, leaf + ' added ' + v))
        else:
            a, b = _keyed(old), _keyed(new)
            for k in a:
                if k not in b: out.append(('breaking', path + '/' + k, 'removed'))
            for k in b:
                if k not in a: out.append(('breaking' if req and isinstance(b[k], dict) and b[k].get('required') is True else 'additive', path + '/' + k, 'added'))
                elif k in a: classify(a[k], b[k], path + '/' + k, out)
    elif old != new:
        leaf = path.rsplit('/', 1)[-1]
        if leaf in CONSTRAINT_KEYS: out.append(('additive', path, 'constraint changed'))
        else: out.append(('breaking', path, 'changed ' + json.dumps(old)[:60] + ' -> ' + json.dumps(new)[:60]))
    return out

def report(old, new):
    changes = classify(old, new)
    breaking = [c for c in changes if c[0] == 'breaking']
    lines = ['%d breaking, %d non-breaking' % (len(breaking), len(changes) - len(breaking))]
    lines += ['%s %s: %s' % c for c in sorted(changes, key=lambda c: (c[0] != 'breaking', c[1]))[:200]]
    return bool(breaking), changes, '\n'.join(lines)

def main():
    p = argparse.ArgumentParser(); p.add_argument('--url', default='https://connect.craft.do/link/HHRuPxZZTJ6/docs/v1'); p.add_argument('--html'); p.add_argument('--check', action='store_true'); p.add_argument('--output', default='docs/contracts/craft-rest-space-openapi.json'); args=p.parse_args()
    html = pathlib.Path(args.html).read_text() if args.html else urllib.request.urlopen(urllib.request.Request(args.url, headers={'User-Agent':'craft-cli-contract-check'}), timeout=45).read().decode()
    spec = extract(html); target=pathlib.Path(args.output)
    digest=hashlib.sha256(canonical(spec).encode()).hexdigest()
    if args.check:
        old=json.loads(target.read_text())
        if canonical(old)!=canonical(spec):
            breaking, changes, text = report(old, spec)
            print(text)
            if breaking:
                print('Craft contract has BREAKING changes. Review the diff, update fixtures and code, then refresh the pin.', file=sys.stderr)
                raise SystemExit(1)
            print('Non-breaking drift: refresh the pin with `python3 scripts/craft_contract.py`.')
            print('Craft contract SHA256: '+digest); raise SystemExit(10)
    else: target.write_text(json.dumps(spec,indent=2,ensure_ascii=True)+'\n')
    print('Craft contract SHA256: '+digest)
if __name__=='__main__':main()
