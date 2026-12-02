"""Bounded OS-owned listener readiness; no HTTP/RPC warm-up or data reads.

Assembled only into the closed, new isolated controller. Its globals supply the
authenticated LAB, node check and immutable control-artifact reader.
"""


def wait_owned_listener(name, mode):
    need(name in ('api', 'proxy') and mode in ('micro', 'full'), 'closed_listener_phase')
    began = time.monotonic()
    deadline = began + 15
    unit = unit_name(name + '-' + mode)
    port = 19728 if name == 'api' else 19729
    root = LAB/'root'
    record = LAB/'control'/('SERVICE_' + name + '_' + mode + '.json')
    raw = read(record, 65536)
    saved = json.loads(raw)
    need(saved.get('Id') == unit and saved.get('RootDirectory') == str(root) and
         saved.get('User') == 'nobody' and saved.get('ActiveState') == 'active' and
         re.fullmatch('[a-f0-9]{32}', saved.get('InvocationID', '')) is not None and
         re.fullmatch('[1-9][0-9]{0,9}', saved.get('MainPID', '')) is not None,
         'saved_owned_listener_unit')
    pid = saved['MainPID']
    process = Path('/proc')/pid
    expected_api = b'\0'.join(x.encode() for x in (
        '/usr/bin/python3', '-B', '-m', 'frontend_api.server', '--config',
        '/work/binding-001/CONFIGURATION_CANDIDATE.json', '--port', '19728',
        '--workers', '4', '--max-connections', '8', '--per-client-active', '2',
        '--proxy-origin', 'https://popl.example.test', '--reuse-checkpoint-admission')) + b'\0'
    nginx_args = ('/usr/sbin/nginx', '-p', '/work/nginx-' + mode + '/',
                  '-c', '/work/nginx-' + mode + '/nginx.conf')
    expected_proxy = b'\0'.join(x.encode() for x in nginx_args) + b'\0'
    expected_title = ('nginx: master process ' + ' '.join(nginx_args)).encode()

    def bounded_proc(path, maximum):
        with path.open('rb') as handle:
            value = handle.read(maximum + 1)
        need(len(value) <= maximum, 'bounded_listener_process_metadata')
        return value

    def identity():
        need(time.monotonic() < deadline, 'owned_listener_startup_deadline')
        remaining = deadline - time.monotonic()
        value = subprocess.run(
            ['/usr/bin/systemctl', 'show', unit, '--no-pager',
             '--property=Id,MainPID,InvocationID,RootDirectory,User,ActiveState'],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=min(1, remaining),
            env={'PATH':'/usr/bin:/usr/sbin:/bin:/sbin', 'LANG':'C.UTF-8'})
        need(value.returncode == 0 and len(value.stdout) + len(value.stderr) <= 16384,
             'bounded_listener_unit_status')
        current = dict(line.split('=', 1) for line in value.stdout.decode().splitlines() if '=' in line)
        need(all(current.get(key) == saved.get(key) for key in (
            'Id', 'MainPID', 'InvocationID', 'RootDirectory', 'User', 'ActiveState')),
             'owned_listener_unit_changed')
        need(os.path.samefile(process/'root', root), 'owned_listener_process_root')
        state = bounded_proc(process/'stat', 4096).rsplit(b')', 1)[1].split()
        need(len(state) > 19 and state[0] not in (b'Z', b'X'), 'owned_listener_process_alive')
        status = bounded_proc(process/'status', 65536)
        uid = [line.split()[1:] for line in status.splitlines() if line.startswith(b'Uid:')]
        need(uid == [[b'65534']*4], 'owned_listener_process_uid')
        command = bounded_proc(process/'cmdline', 16384)
        need(command == expected_api if name == 'api' else
             command == expected_proxy or command.rstrip(b'\0') == expected_title,
             'owned_listener_process_command')
        cgroup = bounded_proc(process/'cgroup', 16384).splitlines()
        need(any(row.split(b':', 2)[-1].endswith(('/' + unit).encode()) for row in cgroup),
             'owned_listener_process_cgroup')
        return {'pid':int(pid), 'start_ticks':state[19].decode(), 'cmdline_sha256':sha(command)}

    def listener():
        descriptors = list((process/'fd').iterdir())
        need(len(descriptors) <= 256, 'bounded_listener_descriptor_count')
        inodes = set()
        for descriptor in descriptors:
            try:
                target = os.readlink(descriptor)
            except FileNotFoundError:
                continue
            if target.startswith('socket:[') and target.endswith(']'):
                inodes.add(target[8:-1])
        # Query only this fixed listener in the kernel; TIME_WAIT entries on
        # unrelated ports never enter the bounded readiness result.
        import selectors
        command = ['/usr/bin/ss', '-H', '-ltnpe', 'sport = :' + str(port)]
        remaining = deadline - time.monotonic()
        need(remaining > 0, 'owned_listener_startup_deadline')
        query_deadline = time.monotonic() + min(1, remaining)
        child = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 env={'PATH':'/usr/bin:/usr/sbin:/bin:/sbin', 'LANG':'C.UTF-8'},
                                 bufsize=0)
        output = [bytearray(), bytearray()]
        total = 0
        selector = selectors.DefaultSelector()
        try:
            selector.register(child.stdout, selectors.EVENT_READ, 0)
            selector.register(child.stderr, selectors.EVENT_READ, 1)
            while selector.get_map():
                remaining = query_deadline - time.monotonic()
                need(remaining > 0, 'bounded_filtered_listener_query_deadline')
                for key, _ in selector.select(remaining):
                    chunk = os.read(key.fileobj.fileno(), min(4096, 16385 - total))
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    total += len(chunk)
                    need(total <= 16384, 'bounded_filtered_listener_query_output')
                    output[key.data].extend(chunk)
            remaining = query_deadline - time.monotonic()
            need(remaining > 0, 'bounded_filtered_listener_query_deadline')
            child.wait(timeout=remaining)
            need(child.returncode == 0 and not output[1], 'filtered_listener_query_failed')
        finally:
            selector.close()
            if child.poll() is None:
                child.kill()
            child.wait(timeout=1)
            child.stdout.close()
            child.stderr.close()
        rows = [row.split() for row in bytes(output[0]).decode('ascii').splitlines() if row.strip()]
        if not rows:
            return None
        need(len(rows) == 1 and len(rows[0]) >= 5 and rows[0][0] == 'LISTEN' and
             rows[0][3] == '127.0.0.1:' + str(port), 'listener_must_be_exact_loopback')
        line = bytes(output[0]).decode('ascii')
        uid = re.findall(r'(?<![A-Za-z0-9_])uid:([0-9]+)(?![0-9])', line)
        inode_values = re.findall(r'(?<![A-Za-z0-9_])ino:([1-9][0-9]*)(?![0-9])', line)
        need(uid == ['65534'] and len(inode_values) == 1,
             'well_formed_filtered_listener_identity')
        inode = inode_values[0]
        need(inode in inodes, 'listener_not_owned_by_exact_main_process')
        return inode

    checknode()
    first = identity()
    attempts = 0
    while True:
        attempts += 1
        before = identity()
        need(before['start_ticks'] == first['start_ticks'], 'listener_process_restarted')
        inode = listener()
        if inode is not None:
            after = identity()
            need(after == before and listener() == inode and read(record, 65536) == raw,
                 'owned_listener_changed_during_readiness')
            checknode()
            elapsed = time.monotonic() - began
            need(elapsed < 15, 'owned_listener_startup_deadline')
            return {'schema':1, 'complete':True, 'kind':name, 'phase':mode,
                    'unit':unit, 'invocation_id':saved['InvocationID'], **after,
                    'loopback_port':port, 'socket_inode':inode,
                    'elapsed_seconds':elapsed, 'attempts':attempts,
                    'HTTP_calls':0, 'RPC_calls':0, 'financial_data_read':False,
                    'limits_changed':False, 'production_adoption':False,
                    'listener_query':'kernel_filtered_ss', 'listener_query_output_limit_bytes':16384}
        need(attempts < 61 and time.monotonic() < deadline, 'owned_listener_startup_deadline')
        time.sleep(min(0.25, max(0, deadline - time.monotonic())))
