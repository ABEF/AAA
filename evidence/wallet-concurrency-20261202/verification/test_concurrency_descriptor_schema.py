"""NEW pure schema controls; synthetic descriptors, no financial or live proof."""
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

BASE = Path(__file__).resolve().parent
sha = lambda value: hashlib.sha256(value).hexdigest()
encode = lambda value: (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def reward_expression(source):
    function = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == 'prepare_context')
    common = next(node.value for node in function.body if isinstance(node, ast.Assign) and
                  any(isinstance(target, ast.Name) and target.id == 'common' for target in node.targets))
    return next(value for key, value in zip(common.keys, common.values) if isinstance(key, ast.Constant) and key.value == 'reward_assets')


class DescriptorSchemaControls(unittest.TestCase):
    def setUp(self):
        self.cfg = {'assets': [{'address': '0x'+format(index, '040x'), 'symbol': 'T'+str(index),
                               'decimals': 18 if index == 0 else 6, 'code_hash': '0x'+'12'*32} for index in range(66)]}
        self.saved = copy.deepcopy(self.cfg)

    def context_rows(self):
        node = reward_expression(NEW)
        self.assertIsInstance(node, ast.ListComp)
        self.assertIsInstance(node.elt, ast.DictComp)
        self.assertEqual([key.value for key in node.elt.generators[0].iter.elts], ['address', 'symbol', 'decimals'])
        self.assertIsInstance(node.elt.value, ast.Subscript)
        return eval(compile(ast.Expression(node), '<actual-context-reward-expression>', 'eval'), {'__builtins__': {}}, {'cfg': self.cfg})

    def reference_rows(self):
        node = next(node.value for node in ast.walk(ast.parse(BUILDER)) if isinstance(node, ast.Assign) and
                    any(isinstance(target, ast.Name) and target.id == 'rewards' for target in node.targets))
        self.assertIsInstance(node, ast.ListComp)
        self.assertIsInstance(node.elt, ast.Call)
        self.assertEqual(node.elt.func.id, 'dict')
        self.assertEqual([item.arg for item in node.elt.keywords], ['address', 'symbol', 'decimals'])
        projection = SimpleNamespace(assets={row['address']: SimpleNamespace(symbol=row['symbol'], decimals=row['decimals'])
                                           for row in self.cfg['assets']})
        return eval(compile(ast.Expression(node), '<actual-manifest-reward-expression>', 'eval'),
                    {'__builtins__': {'dict': dict}}, {'projection': projection})

    def context_reference(self):
        rows = self.reference_rows()
        context = dict(source_generation_sha256='e6b16f592bbd3a22d16e1a19217f559b36ee0278c10eb1a8e3b4a988fcd5922b',
            owner='0x'+'34'*20, nft_contract='0x'+'56'*20, chain_id=4663, block_number=99,
            block_hash='0x'+'78'*32, block_timestamp=100000, confirmations=1,
            configuration_sha256='90'*32, token_ids=list(map(str, range(1, 1001))), reward_assets=self.context_rows())
        reference = dict(complete=True, source_generation_sha256=CHECKER.GENERATION,
            actual_full_result_sha256=CHECKER.C859_RESULT,
            descriptor_table=[{'index': n, 'decimals': row['decimals'], 'descriptor_sha256': sha(encode(row))} for n, row in enumerate(rows)],
            wallet_raw_earnings={period: [[n, '0', '0', '0'] for n in range(66)] for period in ('all_time', 'last_24h')},
            LP_USD_18='0', claimable_ETH_wei='0')
        return context, reference

    def test_actual_context_projection_matches_actual_manifest_expression(self):
        rows = self.context_rows()
        expected = self.reference_rows()
        self.assertEqual(rows, expected)
        self.assertEqual(self.cfg, self.saved, 'Source code hashes must not be changed')
        old_node = reward_expression(OLD)
        self.assertIsInstance(old_node, ast.Subscript)
        old_rows = eval(compile(ast.Expression(old_node), '<actual-old-context-expression>', 'eval'), {'__builtins__': {}}, {'cfg': self.cfg})
        self.assertTrue(all(sha(encode(old)) != sha(encode(new)) for old, new in zip(old_rows, rows)))
        context, reference = self.context_reference()
        CHECKER._prepare(context, reference)
        context['reward_assets'] = old_rows
        with self.assertRaisesRegex(ValueError, '^reference currency descriptor differs$'):
            CHECKER._prepare(context, reference)

    def test_exact_identity_precision_and_symbol_changes_still_refuse(self):
        for field, value in (('address', '0x'+'ff'*20), ('symbol', 'DIFFERENT'), ('decimals', 7)):
            with self.subTest(field=field):
                context, reference = self.context_reference()
                context['reward_assets'][20][field] = value
                with self.assertRaisesRegex(ValueError, '^reference currency descriptor differs$'):
                    CHECKER._prepare(context, reference)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--new-control-sha256', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    new_path = BASE/'normal_control_r11_c863.py'
    old_path = BASE/'normal_control_r11_c862.py'
    builder_path = BASE.parent/'verify/build_source10_maximum_manifest_r10.py'
    checker_path = BASE/'concurrency_assertions_r10.py'
    NEW, OLD, BUILDER = (path.read_bytes() for path in (new_path, old_path, builder_path))
    assert sha(NEW) == args.new_control_sha256
    assert sha(BUILDER) == '1827fe49b5391d651535ebad69422e1f5c6802292430b53dc198b5220765a41d'
    assert sha(checker_path.read_bytes()) == 'a06cfb5ae515cfb2c85d59024afced58d352e33e6261033210f2ebafe5e65717'
    spec = importlib.util.spec_from_file_location('exact_pure_concurrency_checker', checker_path)
    CHECKER = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(CHECKER)
    output = BASE/args.output
    assert output.parent == BASE and not output.exists()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DescriptorSchemaControls)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    receipt = {'schema': 1, 'complete': result.wasSuccessful(), 'NEW_unique_methods': result.testsRun,
               'failures': len(result.failures), 'errors': len(result.errors), 'old_methods_rerun': 0,
               'RPC_calls': 0, 'application_imports': False, 'remote_checks': 0,
               'scope': 'Actual old/new context and manifest AST expressions with66 synthetic descriptors; unchanged pure checker representation controls only. No financial, F6 or live workload qualification.',
               'sources': {str(path.relative_to(BASE.parents[1])).replace('\\', '/'): sha(path.read_bytes())
                           for path in (new_path, old_path, builder_path, checker_path, Path(__file__))}}
    with output.open('x') as handle:
        handle.write(json.dumps(receipt, sort_keys=True, indent=2)+'\n')
    print(json.dumps(receipt, sort_keys=True))
    raise SystemExit(0 if result.wasSuccessful() else 1)
