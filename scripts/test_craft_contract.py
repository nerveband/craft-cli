import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from craft_contract import classify

def spec(**kw):
    base = {'paths': {'/x': {'post': {
        'parameters': [{'name': 'q', 'in': 'query', 'schema': {'type': 'string'}}],
        'requestBody': {'content': {'application/json': {'schema': {'type': 'object', 'properties': {'a': {'type': 'string'}}}}}},
        'responses': {'200': {'content': {'application/json': {'schema': {'type': 'object', 'properties': {'id': {'type': 'string'}}}}}}}}}}}
    return base

def levels(old, new): return {c[0] for c in classify(old, new)}

class Classify(unittest.TestCase):
    def test_identical(self): self.assertEqual(classify(spec(), spec()), [])
    def test_description_only(self):
        n = spec(); n['paths']['/x']['post']['description'] = 'new'; self.assertEqual(classify(spec(), n), [])
    def test_new_endpoint_is_additive(self):
        n = spec(); n['paths']['/y'] = {'get': {}}; self.assertEqual(levels(spec(), n), {'additive'})
    def test_removed_endpoint_breaks(self):
        o = spec(); o['paths']['/y'] = {'get': {}}; self.assertEqual(levels(o, spec()), {'breaking'})
    def test_new_optional_property_is_additive(self):
        n = spec(); n['paths']['/x']['post']['requestBody']['content']['application/json']['schema']['properties']['b'] = {'type': 'string'}
        self.assertEqual(levels(spec(), n), {'additive'})
    def test_removed_property_breaks(self):
        n = spec(); del n['paths']['/x']['post']['responses']['200']['content']['application/json']['schema']['properties']['id']
        self.assertEqual(levels(spec(), n), {'breaking'})
    def test_type_change_breaks(self):
        n = spec(); n['paths']['/x']['post']['responses']['200']['content']['application/json']['schema']['properties']['id']['type'] = 'integer'
        self.assertEqual(levels(spec(), n), {'breaking'})
    def test_new_required_request_field_breaks_response_does_not(self):
        n = spec(); n['paths']['/x']['post']['requestBody']['content']['application/json']['schema']['required'] = ['a']
        self.assertEqual(levels(spec(), n), {'breaking'})
        n = spec(); n['paths']['/x']['post']['responses']['200']['content']['application/json']['schema']['required'] = ['id']
        self.assertEqual(levels(spec(), n), {'additive'})
    def test_new_parameter(self):
        n = spec(); n['paths']['/x']['post']['parameters'].append({'name': 'z', 'in': 'query'})
        self.assertEqual(levels(spec(), n), {'additive'})
        n['paths']['/x']['post']['parameters'][1]['required'] = True
        self.assertEqual(levels(spec(), n), {'breaking'})
    def test_existing_parameter_made_required_breaks(self):
        n = spec(); n['paths']['/x']['post']['parameters'][0]['required'] = True
        self.assertEqual(levels(spec(), n), {'breaking'})
    def test_pattern_change_is_not_breaking(self):
        o = spec(); o['paths']['/x']['post']['parameters'][0]['schema']['pattern'] = 'a'
        n = spec(); n['paths']['/x']['post']['parameters'][0]['schema']['pattern'] = 'b'
        self.assertEqual(levels(o, n), {'additive'})
    def test_enum_value_removed_breaks(self):
        o = spec(); o['paths']['/x']['post']['parameters'][0]['schema']['enum'] = ['a', 'b']
        n = spec(); n['paths']['/x']['post']['parameters'][0]['schema']['enum'] = ['a']
        self.assertEqual(levels(o, n), {'breaking'})
if __name__ == '__main__': unittest.main()
