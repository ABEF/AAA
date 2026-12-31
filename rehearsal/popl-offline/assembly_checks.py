"""Negative controls for the offline release review. Use the same verified private inputs."""
import argparse
import copy
import json
from pathlib import Path
import runpy
import unittest

A = runpy.run_path(str(Path(__file__).with_name('assembly_review.py')))
P = runpy.run_path(str(Path(__file__).with_name('vault_probe.py')))
C = A['C']


class Controls(unittest.TestCase):
    def test_move_pending_flag(self):
        units = self.doc['sources']
        path = 'src/ZZZOracle.sol'
        changed = copy.deepcopy(units[path])
        execution = next(n for n in A['walk'](changed['ast'])
                         if n.get('canonicalName') == 'ZZZOracle.Execution')
        execution['members'][13:15] = reversed(execution['members'][13:15])
        with self.assertRaisesRegex(ValueError,'Oracle payload'):
            A['transient']({**units, path:changed})

    def test_shift_bitmap_and_lp_spill(self):
        for name, label in [('ZZZRoyaltyRewards','ends'),('ZZZRewards','wide')]:
            with self.subTest(field=label):
                path = 'src/'+name+'.sol'
                layout = copy.deepcopy(self.doc['contracts'][path][name]['storageLayout'])
                row, = [r for t in layout['types'].values() for r in t.get('members',[]) if r['label']==label]
                row['slot'] = '2'
                with self.assertRaisesRegex(ValueError,'Assembly storage layout'):
                    A['storage']({**self.doc['contracts'],path:{name:{'storageLayout':layout}}})

    def test_unexpected_helper_write(self):
        call = dict(nodeType='YulFunctionCall',functionName={'nodeType':'YulIdentifier','name':'sstore'})
        block = dict(nodeType='InlineAssembly',flags=['memory-safe'],src='0:1:0',AST=call)
        with self.assertRaisesRegex(ValueError,'Helper state'):
            A['assembly']({'frontend_api/helper.sol':dict(ast=block,id=0)})

    def test_missing_transient_warning(self):
        errors = [e for e in self.doc['errors'] if e['errorCode']!='2394']
        with self.assertRaisesRegex(ValueError,'Unexpected warnings'):
            A['warnings'](errors,self.sources)

    def test_code_and_payload_boundaries(self):
        self.assertEqual(A['sizes'](24576,49152)['runtime_margin'],0)
        for runtime, init in [(24577,49152),(24576,49153)]:
            with self.assertRaisesRegex(ValueError,'Code limit'):
                A['sizes'](runtime,init)
        self.assertEqual([x['runtime'] for x in A['carrier_sizes'](bytes(24573),455)], [24576,3])
        self.assertEqual([x['runtime'] for x in A['carrier_sizes'](bytes(49146),455)], [24576,24576])
        with self.assertRaisesRegex(ValueError,'Royalty ledger payload'):
            A['carrier_sizes'](bytes(49147),455)

    def test_probe_only_factors_the_reference(self):
        text = self.sources[P['SOURCE']]['content']
        changed = P['variant'](text)
        helper = '    function _budgetRef() private view returns (ZZZMigrationBudget) { return migrationBudget; }\n\n'
        self.assertEqual(changed.count(helper),1)
        self.assertEqual(changed.replace(helper,'').replace('_budgetRef()', 'migrationBudget'),text)
        with self.assertRaisesRegex(ValueError,'Reference set'):
            P['variant'](text.replace('migrationBudget.validateReservation','other.validateReservation'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('assembly','capture'):
        parser.add_argument('--'+param,type=Path,required=True)
    args = parser.parse_args()
    build, spec, _ = C['inputs'](args.assembly.resolve())
    Controls.sources = spec['sources']
    Controls.doc = json.loads(C['read'](args.capture.resolve()/'normal.json',build['output_sha256'],32*C['MIB']))
    unittest.main(argv=[__file__], verbosity=2)
