"""Small independent refusal fixtures for the guarded release screen."""
from pathlib import Path
import runpy
import tempfile
import unittest

CHECK = runpy.run_path(str(Path(__file__).with_name('screen_release.py')))


def call(name):
    return {'nodeType':'YulFunctionCall','functionName':{'name':name},'arguments':[]}


def obj(name, functions, children=None):
    rows = [{'nodeType':'YulFunctionDefinition','name':key,
             'body':{'nodeType':'YulBlock','statements':[call(n) for n in edges]}}
            for key,edges in functions.items()]
    return {'name':name,'nodeType':'YulObject',
            'code':{'block':{'nodeType':'YulBlock','statements':rows}},'subObjects':children or []}


class ScreenChecks(unittest.TestCase):
    def test_rewritten_capture_index_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp).resolve()/'complete.json'
            receipt.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'Digest'):
                CHECK['read'](receipt,CHECK['CAPTURE'])

    def test_intersecting_cycles_in_nested_code(self):
        nested = obj('runtime',{'f':['g'],'g':['f','h'],'h':['g']})
        with self.assertRaisesRegex(ValueError,'recursive generated calls in runtime'):
            CHECK['ir_counts'](obj('creation',{},[nested]))

    def test_no_cycle_across_object_boundary(self):
        child = obj('runtime',{'second':['first'],'first':['add']})
        creation = obj('creation',{'first':['second'],'second':['mul']},[child])
        counts,_ = CHECK['ir_counts'](creation)
        self.assertEqual((counts['objects'],counts['internal_edges']),(2,2))

    def test_indirect_dispatch_and_self_recursion_refused(self):
        for edges in ({'call':['dispatch'],'dispatch':['impl'],'impl':['call']},{'self':['self']}):
            with self.subTest(edges=edges),self.assertRaisesRegex(ValueError,'recursive'):
                CHECK['ir_counts'](obj('example',edges))

    def test_source_features_outside_function_declarations(self):
        children = [
            {'nodeType':'MemberAccess','memberName':'runtimeCode'},
            {'nodeType':'FunctionCall','expression':{'name':'require'},
             'arguments':[{}, {'nodeType':'FunctionCall','expression':{'name':'CustomError'},
                              'arguments':[], 'names':['second','first']}]},
            {'nodeType':'StructDefinition','id':1,'members':[{'nodeType':'ArrayTypeName',
             'baseType':{'nodeType':'UserDefinedTypeName','referencedDeclaration':1}}]},
            {'nodeType':'InlineAssembly','externalReferences':[{'isSlot':True,'src':'1:2:3'}],
             'AST':{'nodeType':'YulAssignment','variableNames':[{'src':'1:2:3'}]}}]
        source = {'ast':{'nodeType':'SourceUnit','nodes':children}}
        result = CHECK['source_screen']({'sources':{'stub':source}})
        for key in ('runtime_code','named_errors','recursive_structs','slot_rebindings'):
            self.assertEqual(result[key],1)

    def test_declared_storage_extent_includes_packed_offset(self):
        layout = {'storage':[{'slot':str(2**256-1),'offset':24,'type':'pair'}],
                  'types':{'pair':{'numberOfBytes':'16'}}}
        with self.assertRaisesRegex(ValueError,'wraps'):
            CHECK['storage_extent']({'contracts':{'stub':{'name':{'storageLayout':layout}}}})

    def test_diagnostics_bound_to_exact_generated_code(self):
        artifact = {'abi':[],'evm':{'bytecode':{'object':'1234'},'deployedBytecode':{'object':'abcd'}}}
        for key in ('bytecode','deployedBytecode'):
            other = {'abi':[],'evm':{**artifact['evm'],key:{'object':'0000'}}}
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'bytecode changed'):
                CHECK['compare'](artifact,other,False)
        with self.assertRaisesRegex(ValueError,'Reader creation'):
            CHECK['compare'](artifact,{'abi':[],'creation_bytecode':'0x4321'},True)
        with self.assertRaisesRegex(ValueError,'ABI changed'):
            CHECK['compare'](artifact,{'abi':[{}]},True)


if __name__ == '__main__':
    unittest.main()
