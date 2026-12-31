"""Reconstruct the read-only Ubuntu controls without contacting a provider."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry_bindings as probe
import preview_capacity
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError


class PublicReaders(unittest.TestCase):
    def cases(self):
        raw = preview_capacity.UBUNTU_BINDING_SOURCE.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), preview_capacity.UBUNTU_BINDING_PIN)
        evidence = json.loads(raw)['public_probe']['result']['proofs']
        for kind in ('sealed','configuration','portfolio'):
            code, args, expected = probe.fixture(kind)
            reader = b'Binding' if kind == 'sealed' else b'Entry'
            header = (keccak256(b'PoPL.Wallet'+reader+b'Batch.v1') + (4663).to_bytes(32,'big')
                      + keccak256(args) + len(expected).to_bytes(32,'big'))
            answer = '0x'+header.hex()+''.join(v[2:] for v in expected)
            yield kind, code, args, expected, answer, evidence[kind]

    def test_exact_inputs_and_every_public_word(self):
        for kind, code, args, expected, answer, row in self.cases():
            self.assertEqual(len(expected), row['rows'])
            self.assertEqual((len(code), sha256(code).hexdigest()),(row['input_bytes'], row['input_sha256']))
            self.assertEqual(len(answer), 2+row['output_bytes']*2)
            self.assertEqual(probe.verify(kind, answer, args, expected), row['output_sha256'])

    def test_proof_refuses_wrong_chain_plan_and_individual_word(self):
        for kind, _, args, expected, answer, _ in self.cases():
            for proof, supplied in ((answer[:-2],args), (answer,args+b'x'),
                                    (answer[:66]+'0'*64+answer[130:],args)):
                with self.assertRaises(RpcError):
                    probe.verify(kind, proof, supplied, expected)
            wrong = answer[:-2]+f'{int(answer[-2:],16)^1:02x}'
            with self.assertRaises(probe.screen.Refused):
                probe.verify(kind, wrong, args, expected)


if __name__ == '__main__':
    unittest.main()
