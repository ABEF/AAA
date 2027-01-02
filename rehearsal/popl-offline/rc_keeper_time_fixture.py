"""Extract only the offline reset rehearsal fixtures from AAA main at 8df90375.

The caller supplies the original checkout and packages the returned Python
sources alongside a separately verified 38-file keeper. Never import the full
checkout or include test methods, configuration files or existing journals.
"""
import ast
from hashlib import sha256
from pathlib import Path


REVISION = '8df90375f0e494550dc2783ab384d3c590815655'
INPUTS = {
    'tests_python/__init__.py': '01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b',
    'tests_python/test_keeper_deadline_recovery.py': 'eebd6eabc5b9de93b7fdf781b7083e36d40a2e52b01e9005da6381b0fc692966',
    'tests_python/test_keeper_v12_writer.py': 'b2bc1fa7ae5a71e5c1d80ae4510c483ff485e0362380c32d35dd18fec9ed2377',
    'tests_python/test_keeper_v12_review.py': 'f8f152c19135670d054f1d698a14461675f9e265b2e953bdbd2e7b65b8436597',
    'tests_python/test_keeper_execution_price.py': 'b6a1c637a0c9828aa4056633d946e84870c9a563778de40a7fc1b18a369f14bd',
    'tests_python/test_exact_lp_profile7.py': '0d60a942f7f04892f5c16655563d6d4482d6684286091acd4755e013c6212375',
    'tests_python/test_keeper_policy_v6.py': '74962b1a953a18ff31ec4ebd68399b13986ebd2942e7631fbbe2b765b204c455',
    'tests_python/residual_physical_fixture.py': 'dec35613c8c1f77d2c92a2ca34075f5cdc8166071b074b625a7813d3c1d4c5c4',
    'tests_python/test_protocol_policy_v6.py': '12b11f24923bfa85c9f918d584c3e30a0bbfbc48b12f0906fdcfdd60ccdeca9a',
    'tests_python/test_keeper_portfolio_policy.py': '1120202af36e676fe623af5ca4df7e137b9982891b70b0fc38adfb1dfa1ed0da',
    'tests_python/test_keeper_operation_review.py': '8dd0126c3d4498b6f808e50fe169a47eb37373827429e7ea6a1f2323c8cb8283',
    'tests_python/test_keeper_compound_range_policy.py': '5b3518e9843028bdf37b43fe1f500bffba560ec6cae8a2eeab873fb03531b607',
    'tests_python/test_frontend_api.py': 'a9334c246cb2ab5b073863dc1331a28fcbe3e4dec4e2912303ab1e6e7f8bd01c',
    'tests_python/test_keeper.py': '1d974a75679b1b88c46600a85cccde1d9b57bf0fe3fe5da08ff717ed60d19afe',
}
DEFINITIONS = {
    'test_keeper_deadline_recovery': ('DeadlineRecovery',),
    'test_keeper_v12_writer': ('make_release_config',),
    'test_keeper_v12_review': ('FixedArtworkKeeperReview',),
    'test_keeper_execution_price': ('KeeperExecutionPriceTests',),
    'test_exact_lp_profile7': ('Fresh7KeeperRPC',),
    'test_keeper_policy_v6': ('PolicyRPC',),
    'residual_physical_fixture': ('attach_current_physical',),
    'test_protocol_policy_v6': ('PolicyTranscript',),
    'test_keeper_portfolio_policy': ('PortfolioRPC',),
    'test_keeper_operation_review': ('ReportRPC',),
    'test_keeper_compound_range_policy': ('words', 'PhysicalTranscript'),
    'test_frontend_api': ('addr',),
    'test_keeper': ('A',),
}
METHODS = {
    'DeadlineRecovery': ('setUp', 'start_patch', 'call'),
    'FixedArtworkKeeperReview': ('setUp', 'put'),
    'KeeperExecutionPriceTests': ('fixture',),
}


def _extract(path, source):
    tree = ast.parse(source, path)
    names = DEFINITIONS[Path(path).stem]
    blocks = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and [ast.unparse(t) for t in node.targets] == ['A'] and names == ('A',):
            blocks.append(node)
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names:
            if node.name in METHODS:
                methods = METHODS[node.name]
                node.body = [f for f in node.body if isinstance(f, ast.FunctionDef) and f.name in methods]
                if len(node.body) != len(methods):
                    raise ValueError(f'Incomplete fixture class in {path}')
            blocks.append(node)
    if len(blocks) != len(names):
        raise ValueError(f'Incomplete fixture in {path}')

    used = {n.id for block in blocks for n in ast.walk(block) if isinstance(n, ast.Name)}
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            node.names = [a for a in node.names if (a.asname or a.name) in used]
            if node.names:
                # production_v6.physical_amounts delegates directly to this
                # exact implementation already included in the keeper.
                if isinstance(node, ast.ImportFrom) and node.module == 'zzz_ops.production_v6':
                    node.module = 'zzz_ops.physical_portfolio'
                imports.append(node)

    tree.body = imports + blocks
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            raise ValueError(f'Unexpected test method in {path}')
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            # ReportRPC uses dummy failure markers for unrelated redaction tests.
            if node.value == 'https://PRIVATE-ENDPOINT.invalid':
                node.value = 'http://127.0.0.1:1'
            elif node.value == 'PRIVATE-ENDPOINT secret price failure':
                node.value = 'synthetic price failure'
            elif '://' in node.value:
                raise ValueError(f'Unexpected endpoint in {path}')
    result = (ast.unparse(tree) + '\n').encode()
    compile(result, path, 'exec')
    return result


def fixtures(root: Path) -> dict[str, bytes]:
    """Return original relative paths mapped to minimized synthetic fixture bytes."""
    result = {}
    for path, digest in INPUTS.items():
        source = (root / path).read_bytes()
        if sha256(source).hexdigest() != digest:
            raise ValueError(f'Fixture source mismatch in {path}')
        result[path] = source if path == 'tests_python/__init__.py' else _extract(path, source)
    return result
