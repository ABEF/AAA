"""NEW offline controls for the private R10 reviewer identity correction only."""
import ast
import hashlib
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parent
OLD=ROOT/'review_maximum_checkpoint_r10.py'
NEW=ROOT/'review_maximum_checkpoint_r10_v2.py'
OLD_SHA='cc8d9b4c1b7bad3ee7167b6705617ffc9e02a8fc4a9b491c9f8887b16b12f7f8'
NEW_SHA='97a14d9df32282eeb6b0e9a0b63657b77a37b468181d3352624e6df4d9d43a06'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def body(path):
    tree=ast.parse(path.read_bytes())
    return next(node.body for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='run')


def assignment(nodes):
    return next(node for node in nodes if isinstance(node,ast.Assign) and
                any(isinstance(target,ast.Name) and target.id=='expected_identity' for target in node.targets))


class NewR10IdentityControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert hashlib.sha256(OLD.read_bytes()).hexdigest()==OLD_SHA
        assert hashlib.sha256(NEW.read_bytes()).hexdigest()==NEW_SHA
        cls.old_nodes=body(OLD)
        cls.new_nodes=body(NEW)
        guard=next(node for node in cls.new_nodes if isinstance(node,ast.Expr) and
                   isinstance(node.value,ast.Call) and len(node.value.args)==2 and
                   isinstance(node.value.args[1],ast.Constant) and
                   node.value.args[1].value=='Exact enabled complete-summary configuration required')
        cls.guard=compile(ast.fix_missing_locations(ast.Module(body=[guard],type_ignores=[])),str(NEW),'exec')

    def test_exact_typed_flag_domain(self):
        for config in ({},{'wallet_summary_batch':None},{'wallet_summary_batch':False},
                       {'wallet_summary_batch':True},{'wallet_summary_batch':0},
                       {'wallet_summary_batch':-1},{'wallet_summary_batch':2},
                       {'wallet_summary_batch':'1'},{'wallet_summary_batch':1.0}):
            with self.subTest(config=config):
                with self.assertRaisesRegex(ValueError,'Exact enabled complete-summary configuration required'):
                    exec(self.guard,{'config':config,'need':need})
        exec(self.guard,{'config':{'wallet_summary_batch':1},'need':need})

    def test_independent_identity_adds_only_required_flag(self):
        config={'deployment_block':31,'deployment_block_hash':'block-identity',
                'contracts':{name:{'address':name,'code_hash':name+'-code'}
                             for name in ('nft','rewards','royalties')},
                'history':{'start_block':31,'start_parent_hash':'parent-identity',
                           'contracts':['royalties','nft','rewards']}}
        profile=[{'fees':{'address':'fees','code_hash':'fees-code'},
                  'membership':{'address':'membership','code_hash':'membership-code'}}]
        results=[]
        for nodes in (self.old_nodes,self.new_nodes):
            env={'config':config,'profile':profile,'descriptors':{'asset':{'decimals':18}}}
            code=compile(ast.fix_missing_locations(ast.Module(body=[assignment(nodes)],type_ignores=[])),str(NEW),'exec')
            exec(code,env)
            results.append(env['expected_identity'])
        previous,current=results
        self.assertNotIn('wallet_summary_batch',previous)
        self.assertEqual(current,{**previous,'wallet_summary_batch':1})
        self.assertIs(type(current['wallet_summary_batch']),int)


if __name__=='__main__':
    unittest.main()
