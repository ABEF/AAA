"""Use the joined source tree to ingest and independently compare a synthetic window."""
import argparse
from collections import Counter
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'cache-popl-release-pub16/vault-rc1'
COMMAND = HERE/'rc_unified_history.py'
REVIEW = '2944451afc8588f41e58120314b54b4a037089984fa76e8481440ab494086d60'
FIXTURE = 'beb8b406e651ec3e1bd00ec5bb1f74b5a4bb23324fb09f6929e77f35ecb02777'
CANARY = 'synthetic-audit-marker'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder, release):
    source = COMMAND.read_bytes()
    need(hashlib.sha256(source).hexdigest() == REVIEW, 'command')
    review = dict(__file__=str(COMMAND), __name__='review')
    exec(compile(source, str(COMMAND), 'exec'), review)
    shared = review['tools']()
    reader = review['install_reader'](release, shared)
    f = shared['load_tool'](HERE/'rc_history_boundary.py', FIXTURE)
    from indexer.monitor import Indexer
    data = shared['read'](LAB/'wrestore41b/input.json', f['TEMPLATE'], 1 << 20)
    profile = json.loads(data)
    profile.pop('runtime_catalogue')
    profile['earnings_history'].pop('checkpoint')
    profile['rpc_urls'] = ['http://localhost:1/'+CANARY]
    profile['deployment_block_hash'] = f['block'](10)
    db = folder/'history.sqlite'
    profile['history'].update(database=str(db), start_parent_hash=f['block'](9))
    extra, = profile['earnings_history']['deployments']
    roles = {key:profile['contracts'][key]['address']
             for key in ('nft', 'vault', 'rewards', 'royalties', 'handoff')}
    roles.update({key:extra[key]['address'] for key in ('fees', 'membership')})
    fixture = f['Fixture'](roles)
    fixture.safe = 25
    ix = Indexer(dict(profile['history'], chain_id=f['CHAIN'], confirmations=12), fixture)
    try:
        need(ix.step() == 16, 'ingestion')
    finally:
        ix.close()
    db_digest = sha(db)
    calls = Counter()
    results = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers['Content-Length'])
            need(0 < length < 32768 and self.path == '/'+CANARY, 'transport')
            message = json.loads(self.rfile.read(length))
            method, params = message['method'], message['params']
            calls[method] += 1
            result = fixture.call(method, params)
            if method == 'eth_getLogs':
                if self.server.case == 'omission':
                    result = [e for e in result if e['blockNumber'] != hex(20) or int(e['logIndex'],16) > 1]
                if self.server.case == 'changed_input':
                    with changed.open('ab') as stream:
                        stream.write(b' ')
            body = json.dumps(dict(jsonrpc='2.0', id=message['id'], result=result)).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        second = dict(schema=1, provider_id='synthetic_review', independence_review_sha256=FIXTURE,
                      rpc_urls=[f'http://127.0.0.1:{server.server_port}/'+CANARY])
        config, other, changed = (folder/(name+'.json') for name in ('local', 'secondary', 'transient'))
        config.write_bytes(json.dumps(profile).encode())
        other.write_bytes(json.dumps(second).encode())
        changed.write_bytes(other.read_bytes())
        controls = dict(release=reader.root, config=config, config_sha256=sha(config),
                        audit_rpc_config=other, audit_rpc_config_sha256=sha(other),
                        controller=extra['controller'], from_block=10, to_block=25)
        env = {k:v for k,v in os.environ.items() if not k.lower().endswith('_proxy')}
        env['NO_PROXY'] = '*'

        def invoke(name, status='unavailable', **options):
            server.case = name
            out = folder/(name+'.json')
            args = [sys.executable, '-I', '-B', str(COMMAND)]
            for k, v in dict(controls, **options, output=out).items():
                args.extend(['--'+k.replace('_', '-'), str(v)])
            before = calls.copy()
            run = subprocess.run(args, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=60)
            need(run.returncode == (0 if status == 'matched' else 2) and not run.stderr, name+' exit')
            summary = json.loads(run.stdout)
            need(summary['status'] == status, name+' status')
            posts = sum((calls-before).values())
            text = run.stdout
            if status == 'unavailable':
                need(summary['error'] == 'review_refused' and not out.exists(), name+' receipt')
                need((posts > 0) == (name == 'changed_input'), name+' refusal timing')
                report = summary
            else:
                report = json.loads(out.read_bytes())
                need(sha(out) == summary['receipt_sha256'] and report['status'] == status
                     and report['release_manifest_sha256'] == review['MANIFEST']
                     and report['service_map_sha256'] == review['SERVICE']
                     and report['release_tree_sha256'] == review['TREE']
                     and report['audit_source_sha256'] == shared['AUDIT']
                     and report['production_approved'] is False, name+' proof')
                text += out.read_bytes()
            need(all(term.encode() not in text for term in (CANARY, str(folder), 'secondary.json')), 'disclosure')
            need(sha(db) == db_digest and sha(config) == controls['config_sha256']
                 and sha(other) == controls['audit_rpc_config_sha256'], name+' fixed inputs changed')
            results[name] = dict(status=status, posts=posts, receipt=out.exists())
            return report

        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            intact = invoke('intact', 'matched')
            need(intact['local_logs'] == intact['rpc_logs'] == 64 and
                 intact['local_logs_sha256'] == intact['rpc_logs_sha256'], 'inventory')
            omitted = invoke('omission', 'mismatch')
            need(omitted['discrepancies']['absent_from_rpc'] == dict(count=2, examples=[
                dict(block_number=20, log_index=i) for i in (0,1)]), 'omitted events')
            invoke('changed_input', audit_rpc_config=changed)
            need(sha(changed) != sha(other), 'missing synthetic input change')
            invoke('old_guard', release=LAB/'krel45a/candidate')
            invoke('old_reader', release=LAB/'release40/candidate')
        finally:
            server.shutdown()
            thread.join(5)
        need(not thread.is_alive() and set(calls) == {'eth_getBlockByNumber', 'eth_chainId',
             'eth_getLogs', 'eth_blockNumber'}, 'RPC closure')
    need(review['verified'](reader.root, shared) == reader.pins, 'final source')
    return dict(checks=results, methods=calls, blocks=16, logs=64, omitted=2, command=REVIEW,
                test=sha(Path(__file__)), fixture=FIXTURE, audit=shared['AUDIT'], base=review['BASE'],
                builder=review['BUILDER'], tree=review['TREE'], manifest=review['MANIFEST'],
                service=review['SERVICE'], headers_sha256=intact['block_headers_sha256'],
                logs_sha256=intact['local_logs_sha256'], submitted_transactions=0, production_approved=False,
                scope='Fresh joined-source SQLite index and synthetic loopback HTTP. No independent live provider, '
                      'TLS, checkpoint, catalogue, production approval or full historical coverage.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--release', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and out.parent == LAB/'work46'
         and out.resolve() == out and re.fullmatch('audit[a-z]', out.name), 'fresh private lab only')
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as name:
        result = check(Path(name), args.release)
    with (out/'result.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print('Unified RC1 history checks passed.')
