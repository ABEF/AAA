"""One actual four-worker read-only rehearsal; no HTTP/capacity benchmark."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import traceback

I, W, S = Path('/inputs'), Path('/work'), Path('/source-next')
GEN = 'e6b16f592bbd3a22d16e1a19217f559b36ee0278c10eb1a8e3b4a988fcd5922b'
CHECKER = 'a06cfb5ae515cfb2c85d59024afced58d352e33e6261033210f2ebafe5e65717'
sha = lambda value: hashlib.sha256(value).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def raw(path, maximum=1048576):
    with Path(path).open('rb') as handle:
        value = handle.read(maximum+1)
    need(len(value) <= maximum, 'bounded private rehearsal input')
    return value


def file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for value in iter(lambda: handle.read(1048576), b''):
            digest.update(value)
    return digest.hexdigest()


def save(path, value):
    value = (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()
    need(len(value) <= 65536, 'bounded rehearsal metadata')
    with path.open('xb') as handle:
        handle.write(value)
        handle.flush()
        os.fsync(handle.fileno())


class Processes:
    """All parent-thread child lists; RSS is explicitly not cgroup memory."""
    def __init__(self):
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.sample, name='popl-concurrency-observer', daemon=True)
        self.page = os.sysconf('SC_PAGE_SIZE')
        self.seen = {}
        self.live = set()
        self.maximum_overlap = 0
        self.maximum_rss_sum = 0
        self.samples = 0
        self.error = None
        self.started = time.monotonic()

    def snapshot(self):
        parent = os.getpid()
        tasks = list((Path('/proc')/str(parent)/'task').iterdir())
        need(len(tasks) <= 64, 'bounded parent thread inventory')
        children = set()
        for task in tasks:
            try:
                children.update(int(value) for value in raw(task/'children', 4096).split())
            except FileNotFoundError:
                pass
        need(len(children) <= 16, 'bounded actual pool child inventory')
        found, spawned = {}, set()
        for pid in (parent, *sorted(children)):
            path = Path('/proc')/str(pid)
            try:
                state = raw(path/'stat', 4096).rsplit(b')', 1)[1].split()
                if pid != parent and int(state[1]) != parent:
                    continue
                need(os.path.samefile(path/'root', '/'), 'owned rehearsal process root')
                status = raw(path/'status', 65536)
                need([line.split()[1:] for line in status.splitlines() if line.startswith(b'Uid:')] ==
                     [[b'65534']*4], 'owned rehearsal process uid')
                command = raw(path/'cmdline', 16384)
                after = raw(path/'stat', 4096).rsplit(b')', 1)[1].split()
                if after[19] != state[19] or after[1] != state[1] or after[0] in (b'Z', b'X'):
                    continue
                need(os.path.samefile(path/'root', '/'), 'owned rehearsal process root remained stable')
                row = {'pid': pid, 'start_ticks': state[19].decode(), 'cmdline_sha256': sha(command),
                       'sampled_RSS_bytes': int(state[21])*self.page}
                found[pid] = row
                if pid != parent and b'spawn_main' in command and b'--multiprocessing-fork' in command:
                    spawned.add((pid, row['start_ticks']))
            except FileNotFoundError:
                pass
        return found, spawned

    def sample(self):
        try:
            while not self.stop.is_set():
                rows, live = self.snapshot()
                now = time.monotonic()-self.started
                with self.lock:
                    self.samples += 1
                    for key in live:
                        if key not in self.seen:
                            self.seen[key] = dict(rows[key[0]], first_observed_seconds=now)
                        self.seen[key]['last_observed_seconds'] = now
                    self.live = live
                    self.maximum_overlap = max(self.maximum_overlap, len(live))
                    self.maximum_rss_sum = max(self.maximum_rss_sum, sum(r['sampled_RSS_bytes'] for r in rows.values()))
                self.stop.wait(.01)
        except BaseException as error:
            self.error = type(error).__name__

    def state(self):
        with self.lock:
            return set(self.live), set(self.seen)

    def finish(self):
        self.stop.set()
        self.thread.join(1)
        need(not self.thread.is_alive() and self.error is None and self.samples > 0,
             'complete bounded actual process observation')
        return {'samples': self.samples, 'sample_interval_seconds': .01,
                'maximum_overlapped_fresh_spawn_children': self.maximum_overlap,
                'observed_fresh_spawn_children': list(self.seen.values()),
                'maximum_sum_sampled_RSS_bytes': self.maximum_rss_sum,
                'RSS_may_double_count_shared_pages': True, 'RSS_is_not_cgroup_charged_memory': True,
                'actual_cgroup_limits_peak_and_events_required_from_controller': True}


def import_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def request_directories():
    entries = list(Path(tempfile.gettempdir()).iterdir())
    need(len(entries) <= 1024, 'bounded own temporary directory inventory')
    return {entry.name for entry in entries if entry.name.startswith('popl-read-')}


def run(a):
    need(os.geteuid() == 65534 and file_sha(__file__) == a.worker_sha256 and a.mode == 'normal',
         'reviewed unprivileged normal rehearsal only')
    plan_raw = raw(I/'READ_PLAN.json')
    config_raw = raw(W/'binding-001/CONFIGURATION_CANDIDATE.json')
    reference_raw = raw(I/'C859_REFERENCE.json')
    context_raw = raw(I/'CONCURRENCY_CONTEXT.json')
    need(sha(plan_raw) == a.plan_sha256 and sha(config_raw) == a.configuration_sha256 and
         sha(reference_raw) == a.reference_sha256 and sha(context_raw) == a.context_sha256,
         'externally pinned actual rehearsal inputs')
    plan, config = json.loads(plan_raw), json.loads(config_raw)
    reference, context = json.loads(reference_raw), json.loads(context_raw)
    del reference_raw, context_raw
    generation_raw = raw(I/'SOURCE_GENERATION_R11.json')
    need(sha(generation_raw) == plan['generation_sha256'] == GEN, 'actual R11 source generation')
    generation = json.loads(generation_raw)
    sources = {**generation['source_files'], **generation['runtime_additional_files']}
    need(len(sources) == 129 and generation['reader_generation'] == 'R11' and generation['production_adoption'] is False,
         'complete unadopted129-file source required')
    for name, digest in sources.items():
        need(sha(raw(S/name)) == digest, 'actual R11 source changed')
    checker_path = I/'concurrency_assertions_r10.py'
    need(file_sha(checker_path) == a.checker_sha256 == CHECKER, 'exact reviewed pure output checker')
    checker = import_module('isolated_concurrency_output_checker', checker_path)
    guard_path = Path('/reader-tools/read_inputs_r11.py')
    need(file_sha(guard_path) == plan['read_inputs_tool_sha256'], 'exact owned-node guard')
    guard = import_module('isolated_concurrency_node_guard', guard_path)
    identity_raw = raw(I/'NODE_READER_ID.json')
    identity = json.loads(identity_raw)
    need(sha(identity_raw) == plan['node_reader_identity_sha256'], 'actual own node identity')
    guard.guard(identity)
    need(config['chain_id'] == 4663 and config['accounting_version'] == 7 and
         type(config['wallet_summary_batch']) is int and config['wallet_summary_batch'] == 1 and
         config['wallet_read_batch'] == 1 and config['max_block_age_seconds'] == 120 and
         config['rpc_urls'] == ['http://127.0.0.1:19727'] and 'predecessors' not in config,
         'unchanged exact original read-only configuration')
    binding = json.loads(raw(W/'binding-001/RESULT.json'))
    need(binding['complete'] is True and binding['configuration_sha256'] == sha(config_raw),
         'actual reviewed R11 checkpoint binding')
    checkpoint = config['earnings_history']['checkpoint']
    checkpoint_path = Path(checkpoint['path'])
    database = Path(config['history']['database'])
    need(checkpoint_path.is_relative_to(W) and checkpoint_path.stat().st_size <= 32*1048576 and
         file_sha(checkpoint_path) == checkpoint['sha256'] and database == W/'history.sqlite',
         'actual bounded source-matching checkpoint and database')
    database_sha = file_sha(database)
    wal = Path(str(database)+'-wal')
    need(not wal.exists() or wal.stat().st_size == 0, 'committed actual complete history')
    need(type(context) is dict and context['schema'] == 1 and context['source_generation_sha256'] == GEN and
         type(context['contexts']) is list and len(context['contexts']) == 2,
         'exact two-anchor rehearsal context required')
    contexts = context['contexts']
    projection_identity = sha(json.dumps({key: value for key, value in config.items() if key != 'rpc_urls'},
                                        sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
    need(contexts[1]['block_number'] == contexts[0]['block_number']+1 and
         contexts[1]['block_hash'] != contexts[0]['block_hash'] and
         contexts[1]['block_timestamp'] > contexts[0]['block_timestamp'] and
         all(c['source_generation_sha256'] == GEN and c['owner'] == contexts[0]['owner'] and
             c['configuration_sha256'] == projection_identity for c in contexts),
         'two genuine current anchors and one actual reviewed configuration')
    window_proofs = [checker.check_window_membership(context['reference_anchor_timestamp'],
                    c['block_timestamp'], context['retained_event_timestamps']) for c in contexts]
    need(context['reference_anchor_timestamp'] == reference['anchor']['block_timestamp'],
         'original C859 reference timestamp differs')
    del context['retained_event_timestamps']
    output = W/'concurrency-normal-001'
    output.mkdir(mode=0o700)
    labels = {node.args[1].value for node in ast.walk(ast.parse(raw(Path(__file__), 65536)))
              if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'need' and
              len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and type(node.args[1].value) is str}
    result = {'schema': 1, 'complete': False, 'mode': 'normal', 'source_generation_sha256': GEN,
              'worker_sha256': a.worker_sha256, 'checker_sha256': a.checker_sha256,
              'plan_sha256': a.plan_sha256, 'configuration_file_sha256': a.configuration_sha256,
              'reference_sha256': a.reference_sha256, 'context_sha256': a.context_sha256,
              'HTTP_calls': 0, 'public_transactions': 0, 'limits_overridden': False,
              'production_approved': False, 'window_membership_proofs': window_proofs,
              'scope': 'Actual four-worker same-owner/two-anchor/currency isolation and owned-process cleanup; not HTTP admission, distinct-owner, provider or user-capacity qualification'}
    sys.path.insert(0, str(S))
    from frontend_api.worker import WorkerPool, HARD_SECONDS, MAX_RESULT
    from frontend_api.http_runtime import ServiceBusy
    from zzz_ops.work_budget import Budget
    budget = Budget()
    need(HARD_SECONDS == 30 and MAX_RESULT == 1048576 and budget.calls == 1024 and budget.posts == 2048 and
         24.9 < budget.deadline-budget.clock() <= 25, 'unchanged production request envelopes')
    started = time.monotonic()
    sampler = Processes()
    sampler.thread.start()
    pool, executor = None, None
    stage = 'eager_parent_pool'
    try:
        save(output/'STAGE_parent.json', {'stage': stage, 'captured_real_UTC': time.time()})
        began = time.monotonic()
        pool = WorkerPool(config, workers=4, reuse_checkpoint_admission=True)
        result['eager_pool_construction_ms'] = 1000*(time.monotonic()-began)
        clients = pool._clients
        need(type(clients) is tuple and len(clients) == 4 and len({id(v) for v in clients}) == 4 and
             {id(v) for v in pool._available.queue} == {id(v) for v in clients} and
             len({id(v._checkpoint_admission) for v in clients}) == 1,
             'four retained supervisors and one immutable parent admission')
        assignments = (('summary', None, contexts[0]), ('aggregate', 0, contexts[1]),
                       ('aggregate', 4, contexts[0]), ('aggregate', 8, contexts[1]))
        temporary_before = request_directories()
        barrier = threading.Barrier(5)
        def request(kind, offset, c):
            barrier.wait(timeout=5)
            began = time.monotonic()
            value = (pool.wallet_summary_all(c['owner'], c['block_number']) if kind == 'summary' else
                     pool.wallet_aggregate(c['owner'], c['block_number'], offset))
            checked = checker.check_reply(value, kind=kind, asset_offset=offset, context=c, reference=reference)
            need(0 <= time.time()-c['block_timestamp'] < 120, 'actual request result snapshot expired')
            return {'complete': True, 'kind': kind, 'asset_offset': offset, 'block_number': c['block_number'],
                    'block_hash': c['block_hash'], 'elapsed_ms': 1000*(time.monotonic()-began),
                    'checked': checked, 'response_sha256': sha(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())}
        stage = 'four_actual_requests'
        save(output/'STAGE_concurrent.json', {'stage': stage, 'captured_real_UTC': time.time()})
        executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix='popl-owned-concurrent-request')
        futures = [executor.submit(request, *assignment) for assignment in assignments]
        barrier.wait(timeout=5)
        overlap_deadline = time.monotonic()+10
        while True:
            live, seen = sampler.state()
            if (len(live) == 4 and pool._available.qsize() == 0 and all(not f.done() for f in futures) and
                    all(c._lock.locked() for c in clients)):
                break
            need(sampler.error is None and time.monotonic() < overlap_deadline and all(not f.done() for f in futures),
                 'four genuine overlapping owned request children not observed')
            time.sleep(.005)
        result['four_children_and_four_distinct_locked_supervisors_observed'] = True
        before_overload = set(seen)
        try:
            pool.protocol()
        except ServiceBusy:
            result['fifth_overload'] = {'ServiceBusy': True, 'four_leases_held_before_attempt': True,
                                        'HTTP_status_claimed': False}
        else:
            raise ValueError('fifth request did not refuse while all four leases were held')
        rows = [future.result(timeout=35) for future in futures]
        executor.shutdown(wait=True)
        executor = None
        _, current_spawn = sampler.snapshot()
        _, seen = sampler.state()
        need(not current_spawn and len(seen) == 4 and before_overload == seen and pool._available.qsize() == 4 and
             all(c._unreaped is None and not c._lock.locked() for c in clients) and
             request_directories() == temporary_before and
             not any(t.name == 'popl-checkpoint-admission-send' for t in threading.enumerate()),
             'all four children senders and leases must be cleaned before reuse')
        stage = 'healthy_recovery_request'
        save(output/'STAGE_recovery.json', {'stage': stage, 'captured_real_UTC': time.time()})
        recovered = pool.protocol()
        need(type(recovered) is dict and recovered.get('schema') == 2 and recovered.get('chain_id') == 4663 and
             recovered.get('complete_wallet_summary_profile') == 1 and
             recovered.get('provenance', {}).get('configuration_sha256') == projection_identity and
             pool._available.qsize() == 4 and all(c._unreaped is None and not c._lock.locked() for c in clients) and
             request_directories() == temporary_before and
             not any(t.name == 'popl-checkpoint-admission-send' for t in threading.enumerate()) and
             not sampler.snapshot()[1], 'actual healthy recovery and fresh-child cleanup')
        result.update(complete=True, workers=4, observed_concurrent_requests=4, results=rows,
                      overload_fifth_fresh_child_spawned=False, all_original_slots_recovered=True,
                      temporary_request_directory_set_restored=True,
                      distinct_owner_qualification=False, current_context_isolation_verified=True)
    except Exception as error:
        result.update(complete=False, stage=stage, error_kind=type(error).__name__,
                      known_source_reason=str(error) if str(error) in labels else None,
                      reason_sha256=sha(str(error).encode()),
                      safe_trace=[{'source': Path(f.filename).name, 'function': f.name, 'line': f.lineno}
                                  for f in traceback.extract_tb(error.__traceback__)[-10:]])
    finally:
        if executor is not None:
            executor.shutdown(wait=True, cancel_futures=True)
        try:
            result['process_observation'] = sampler.finish()
        except Exception as error:
            result.update(complete=False, stage='process_observation', error_kind=type(error).__name__)
    guard.guard(identity)
    need(raw(I/'READ_PLAN.json') == plan_raw and raw(W/'binding-001/CONFIGURATION_CANDIDATE.json') == config_raw and
         file_sha(database) == database_sha and (not wal.exists() or wal.stat().st_size == 0) and
         file_sha(checkpoint_path) == checkpoint['sha256'], 'configuration history and checkpoint unchanged')
    for name, digest in sources.items():
        need(sha(raw(S/name)) == digest, 'actual R11 source changed after rehearsal')
    result['total_elapsed_ms'] = 1000*(time.monotonic()-started)
    result['final_oldest_snapshot_age_ms'] = 1000*(time.time()-contexts[0]['block_timestamp'])
    if result['complete']:
        need(result['total_elapsed_ms'] < 60000 and 0 <= result['final_oldest_snapshot_age_ms'] < 120000,
             'actual rehearsal and final freshness remain bounded')
    save(output/'RESULT.json', result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['complete'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', required=True, choices=('normal',))
    for name in ('worker-sha256', 'checker-sha256', 'plan-sha256', 'configuration-sha256',
                 'reference-sha256', 'context-sha256'):
        parser.add_argument('--'+name, required=True)
    raise SystemExit(run(parser.parse_args()))
