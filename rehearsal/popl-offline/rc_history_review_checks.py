"""Exercise the pinned audit command against a disposable SQLite and loopback RPC."""
import argparse
from collections import Counter
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'cache-popl-release-pub16/vault-rc1'
COMMAND = HERE/'rc_history_review.py'
FIXTURE = 'beb8b406e651ec3e1bd00ec5bb1f74b5a4bb23324fb09f6929e77f35ecb02777'
CANARY = 'synthetic-private-marker'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder):
    helper = HERE/'rc_history_boundary.py'
    raw = helper.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == FIXTURE, 'Fixture source')
    f = dict(__file__=str(helper), __name__='fixture')
    exec(compile(raw, str(helper), 'exec'), f)
    f['verify']()
    sys.path.insert(0, str(f['SERVICE']))
    from indexer.monitor import Indexer
    data = (LAB/'wrestore41b/input.json').read_bytes()
    need(hashlib.sha256(data).hexdigest() == f['TEMPLATE'], 'Fixture identity')
    profile = json.loads(data)
    profile.pop('runtime_catalogue')
    profile['earnings_history'].pop('checkpoint')
    profile['rpc_urls'] = ['http://localhost:1/'+CANARY]
    profile['deployment_block_hash'] = f['block'](10)
    db = folder/'history.sqlite'
    profile['history'].update(database=str(db), start_parent_hash=f['block'](9))
    extra, = profile['earnings_history']['deployments']
    roles = {key: profile['contracts'][key]['address']
             for key in ('nft', 'vault', 'rewards', 'royalties', 'handoff')}
    roles.update({key: extra[key]['address'] for key in ('fees', 'membership')})
    source = f['Fixture'](roles)
    source.safe = 25
    ix = Indexer(dict(profile['history'], chain_id=f['CHAIN'], confirmations=12), source)
    try:
        need(ix.step() == 16, 'Fixture ingestion')
    finally:
        ix.close()
    db_sha = sha(db)
    counts = Counter()
    cases = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            size = int(self.headers['Content-Length'])
            need(0 < size < 32768 and self.path == '/'+CANARY, 'Synthetic transport')
            request = json.loads(self.rfile.read(size))
            method, params = request['method'], request['params']
            counts[method] += 1
            result = source.call(method, params)
            if self.server.scenario == 'clock' and method == 'eth_getBlockByNumber' and params[0] == hex(18):
                result['timestamp'] = hex(f['T']+1)
            if self.server.scenario == 'omission' and method == 'eth_getLogs':
                result = [e for e in result if e['blockNumber'] != hex(20) or int(e['logIndex'], 16) > 1]
            body = json.dumps(dict(jsonrpc='2.0', id=request['id'], result=result)).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        secondary = dict(schema=1, provider_id='synthetic_private_lab', independence_review_sha256=FIXTURE,
                         rpc_urls=[f'http://127.0.0.1:{server.server_port}/'+CANARY])
        config, other = folder/'private.json', folder/'second.json'
        config.write_bytes(json.dumps(profile).encode())
        other.write_bytes(json.dumps(secondary).encode())
        original = dict(reader=f['PACKAGE'], config=config, config_sha256=sha(config),
                        audit_rpc_config=other, audit_rpc_config_sha256=sha(other),
                        controller=extra['controller'], from_block=10, to_block=25)
        env = {k:v for k,v in os.environ.items() if not k.lower().endswith('_proxy')}
        env['NO_PROXY'] = '*'

        def invoke(name, status='unavailable', *, expected_error=None, **options):
            path = options.pop('output', folder/(name+'.json'))
            server.scenario = name
            inputs = dict(original, **options, output=path)
            args = [sys.executable, '-I', '-B', str(COMMAND)]
            for k, v in inputs.items():
                args.extend(['--'+k.replace('_', '-'), str(v)])
            before = counts.copy()
            result = subprocess.run(args, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=60)
            need(result.returncode == (0 if status == 'matched' else 2) and not result.stderr,
                 'CLI exit at '+name)
            summary = json.loads(result.stdout)
            need(summary['status'] == status, 'CLI status at '+name)
            text = result.stdout
            if expected_error == 'review_refused':
                need(summary['error'] == expected_error and counts == before and
                     (name == 'existing' or not path.exists()), 'Refusal side effects at '+name)
                report = summary
            else:
                report = json.loads(path.read_bytes())
                need(sha(path) == summary['receipt_sha256'] and report['status'] == status
                     and report['reader_manifest_sha256'] == f['READER']
                     and report['audit_source_sha256'] == f['AUDIT']
                     and report.get('error') == expected_error, 'Receipt at '+name)
                text += path.read_bytes()
            need(all(term.encode() not in text for term in (CANARY, 'http://', str(folder), 'private.json')),
                 'Disclosure at '+name)
            need(sha(db) == db_sha and sha(config) == original['config_sha256']
                 and sha(other) == original['audit_rpc_config_sha256'], 'Inputs changed')
            cases[name] = dict(status=status, error=expected_error, posts=sum((counts-before).values()))
            return report

        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            intact = invoke('intact', 'matched')
            need(intact['local_logs'] == intact['rpc_logs'] == 64 and
                 intact['local_logs_sha256'] == intact['rpc_logs_sha256'], 'Intact window')
            old = sha(folder/'intact.json')
            omitted = invoke('omission', 'mismatch')
            need(omitted['discrepancies']['absent_from_rpc'] == dict(count=2, examples=[
                dict(block_number=20, log_index=i) for i in (0, 1)]), 'Missing confirmations')
            invoke('clock', expected_error='header_disagreement')
            invoke('oversize', expected_error='block_window_limit', to_block=138)
            bad = folder/'reader-copy'
            shutil.copytree(f['PACKAGE'], bad)
            refusal = 'review_refused'
            invoke('reader_output', expected_error=refusal, reader=bad, output=bad/'receipt.json')
            (bad/'service/frontend_api/history.py').write_bytes(b'raise SystemExit(99)\n')
            invoke('altered_reader', expected_error=refusal, reader=bad)
            invoke('profile_pin', expected_error=refusal, config_sha256='0'*64)
            invoke('provider_pin', expected_error=refusal, audit_rpc_config_sha256='0'*64)
            invoke('existing', expected_error=refusal, output=folder/'intact.json')
            invoke('sidecar', expected_error=refusal, output=Path(str(db)+'-journal'))
            same = folder/'shared.json'
            same.write_bytes(json.dumps(dict(secondary, rpc_urls=profile['rpc_urls'])).encode())
            invoke('same_host', expected_error=refusal, audit_rpc_config=same, audit_rpc_config_sha256=sha(same))
            need(sha(folder/'intact.json') == old, 'Prior receipt changed')
        finally:
            server.shutdown()
            thread.join(5)
        need(not thread.is_alive() and set(counts) == {'eth_getBlockByNumber', 'eth_chainId',
             'eth_getLogs', 'eth_blockNumber'}, 'RPC closure')
    f['verify']()
    return dict(checks=cases, methods=counts, command=sha(COMMAND), test=sha(Path(__file__)),
                audit=f['AUDIT'], reader=f['READER'], fixture=FIXTURE, blocks=16, logs=64,
                headers_sha256=intact['block_headers_sha256'], logs_sha256=intact['local_logs_sha256'],
                submitted_transactions=0, production_approved=False,
                scope='New synthetic SQLite fixture and process-level CLI with ephemeral local HTTP. '
                      'No public endpoint, independent archive, TLS, checkpoint or live service proof.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and out.parent == LAB
         and out.resolve() == out and re.fullmatch('histcli44[a-z]', out.name), 'Fresh private lab only')
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as name:
        result = check(Path(name))
    with (out/'result.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print('RC1 history audit CLI verified with synthetic loopback traffic.')
