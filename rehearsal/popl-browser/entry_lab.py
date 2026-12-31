"""One-shot Ubuntu entry checks. The public control has no wallet or ledger files."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile
import traceback
import zipfile


def run():
    mode, digest, size, unit = sys.argv[1:]
    ubuntu = platform.freedesktop_os_release()
    private = mode in ('concurrent','delayed','tls','timed')
    if (not sys.flags.isolated or sys.flags.optimize or not sys.dont_write_bytecode or
            os.geteuid() == 0 or ubuntu['ID'] != 'ubuntu' or
            mode not in ('concurrent','delayed','tls','timed','pinax','robinhood','pinax-session','pinax-entry','pinax-bindings') or
            private != (set(os.listdir('/sys/class/net')) == {'lo'}) or
            not re.fullmatch('poplv12-[a-f0-9]{10}',unit) or not 1 <= int(size) <= 4194304):
        raise ValueError('Refused context')
    root = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip().split('::')[1].lstrip('/')
    if (root.name != unit+'.service' or int((root/'memory.swap.max').read_text()) or
            int((root/'memory.max').read_text()) != (2**30 if private else 2**29)):
        raise ValueError('Unexpected scope')
    raw = sys.stdin.buffer.read(int(size))
    if len(raw) != int(size) or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Unexpected payload')
    channel = sys.stdout
    sys.stdout = io.StringIO()

    def emit(stage, **fields):
        record = json.dumps(dict(stage=stage, **fields), allow_nan=False, separators=(',',':'))
        if len(record) > 32768:
            raise ValueError('Receipt size')
        print(record, file=channel, flush=True)

    phase = 'start'
    def mark(name):
        nonlocal phase
        if name not in ('load', 'fixture', 'summary', 'card', 'probe'):
            raise ValueError('Stage label')
        emit(name)
        phase = name

    emit('start', mode=mode, payload=digest, os=ubuntu['VERSION_ID'], py=platform.python_version(),
         loopback_only=private, unit=unit)
    try:
        with tempfile.TemporaryDirectory(prefix='popl-entry-') as name:
            folder = Path(name)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if len(z.infolist()) > 320 or sum(row.file_size for row in z.infolist()) > 16777216:
                    raise ValueError('Archive size')
                for row in z.infolist():
                    if (not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*[.](?:py|json|sol)',row.filename)
                            or row.file_size > 2097152):
                        raise ValueError('Archive member')
                    out = folder/row.filename
                    out.parent.mkdir(parents=True, exist_ok=True)
                    with out.open('xb') as f:
                        f.write(z.read(row))
                    out.chmod(0o400)
            os.chdir(folder)
            modules = folder/'lab' if private else folder/'rehearsal/v12-provider'
            sys.path[:0] = [str(modules), str(folder)]
            mark('load')
            if private:
                os.environ['LAB_UNIT'] = unit
                import run as controls
                group = controls.admit()
                (group/'cgroup.procs').write_text(str(os.getpid()))
                if os.getpid() not in map(int,(group/'cgroup.procs').read_text().split()):
                    raise ValueError('Admission')
                import entry_concurrent
                if mode in ('delayed','tls','timed'):
                    result = {key: entry_concurrent.run(folder, mark, delayed=key,
                                                        tls=mode!='delayed', timed=mode=='timed')
                              for key in ('direct', 'approval')}
                else:
                    result = entry_concurrent.run(folder, mark)
                result['memory'] = controls.memory(group)
                if any(result['memory']['events'].values()):
                    raise ValueError('Memory pressure')
            else:
                import entry_screen
                mark('probe')
                if mode in ('pinax-entry','pinax-bindings'):
                    import entry_live
                    result = entry_live.run(bindings=mode=='pinax-bindings')
                elif mode == 'pinax-session':
                    import entry_connection
                    result = entry_connection.run()
                else:
                    result = entry_screen.run(mode)
            os.chdir('/')
        emit('complete', result=result)
    except Exception as exc:
        frames = [(Path(r.filename).name, r.lineno) for r in traceback.extract_tb(exc.__traceback__)[-8:]]
        emit('failed', phase=phase, error=type(exc).__name__, frames=frames)
        raise SystemExit(2) from None


if __name__ == '__main__':
    run()
