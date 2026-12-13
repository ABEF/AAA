"""Request-local HTTP/1.1 connections for the private V12 wallet reader.

The caller charges each POST, verifies the RPC envelope and repeats the
chain check on retry. This layer never redirects, retries or pools across
requests. The two lanes each own one direct connection to one exact URL.
"""
import http.client
import json
import re
import ssl
import threading
import time
from urllib.parse import urlsplit

from zzz_ops.work_budget import checkpoint, timeout


_LIMIT = 8 * 1024 * 1024


class TransportRefused(RuntimeError):
    """Terminal transport fault. Never a signal to try another endpoint."""


def _target(url):
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        raise TransportRefused('Invalid wallet endpoint') from None
    if (not host or parts.username is not None or '#' in url or '\\' in url or
            not re.fullmatch(r'[!-~]+', url) or port == 0 or
            parts.scheme != 'https' and not (parts.scheme == 'http' and
                                              host in ('localhost', '127.0.0.1', '::1'))):
        raise TransportRefused('Invalid wallet endpoint')
    authority = f'[{host}]' if ':' in host else host
    if parts.netloc.lower() != authority + (f':{port}' if port else ''):
        raise TransportRefused('Invalid wallet authority')
    path = (parts.path or '/') + ('?' + parts.query if parts.query else '')
    return parts.scheme == 'https', host, port, path


def _remaining(deadline):
    remaining = timeout(deadline - time.monotonic())
    if remaining <= 0:
        raise TransportRefused('Wallet transport deadline exceeded')
    return remaining


def _body(reply, sock, deadline):
    lengths = reply.headers.get_all('Content-Length', [])
    transfers = reply.headers.get_all('Transfer-Encoding', [])
    if (reply.status != 200 or reply.headers.defects or
            reply.headers.get_all('Content-Encoding', ['identity']) != ['identity'] or
            reply.headers.get_all('Trailer')):
        raise TransportRefused('Unsupported wallet HTTP response')
    if reply.chunked:
        if lengths or len(transfers) != 1 or transfers[0].lower() != 'chunked':
            raise TransportRefused('Ambiguous wallet response framing')
    elif (transfers or len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,10}', lengths[0])
          or reply.length is None or not 1 <= reply.length <= _LIMIT):
        raise TransportRefused('Invalid wallet response length')

    body = bytearray()

    def exact(size):
        if len(body) + size > _LIMIT:
            raise TransportRefused('Oversized wallet response')
        while size:
            sock.settimeout(_remaining(deadline))
            data = reply.fp.read1(min(65536, size))
            if not data:
                raise OSError('Incomplete wallet response')
            body.extend(data)
            size -= len(data)

    def line():
        sock.settimeout(_remaining(deadline))
        return reply.fp.readline(32)

    if reply.chunked:
        # Restrict the wire format before reading any declared size. Native
        # HTTPResponse accepts signed chunk sizes and EOF in place of trailers.
        while True:
            header = line()
            if not re.fullmatch(rb'[0-9a-fA-F]{1,16}\r\n', header):
                raise TransportRefused('Invalid wallet response chunk size')
            size = int(header, 16)
            exact(size)
            if line() != b'\r\n':
                raise TransportRefused('Invalid wallet response chunk end')
            if not size:
                break
    else:
        exact(reply.length)
    _remaining(deadline)
    return bytes(body)


def _chain_only(raw):
    """Inspect our own serialized request only when opening a worker socket."""
    try:
        message = json.loads(raw)
    except (ValueError, RecursionError):
        raise TransportRefused('Invalid wallet transport payload') from None
    rows = message if type(message) is list else [message]
    return bool(rows) and all(type(row) is dict and row.get('method') == 'eth_chainId'
                              and row.get('params') == [] for row in rows)


class WalletHTTP:
    def __init__(self, rpc, *, require_chain_on_open=False):
        self._targets = {url: _target(url) for url in rpc.urls}
        self._timeout = rpc.timeout
        self._require_chain_on_open = require_chain_on_open
        self._lanes = {}
        self._lock = threading.Lock()
        self._closed = False
        self._context = None
        if any(secure for secure, *_ in self._targets.values()):
            # Verify server certificates and hostnames without enabling
            # SSLKEYLOGFILE or changing any process-global TLS policy.
            self._context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            self._context.load_default_certs()
            self._context.set_alpn_protocols(['http/1.1'])

    def read(self, url, raw):
        if (checkpoint() is None or type(url) is not str or url not in self._targets
                or type(raw) is not bytes or not raw):
            raise TransportRefused('Invalid wallet transport request')
        secure, host, port, path = self._targets[url]
        deadline = time.monotonic() + timeout(self._timeout)
        owner = threading.current_thread()
        with self._lock:
            if self._closed or owner not in self._lanes and len(self._lanes) >= 2:
                raise TransportRefused('Wallet connection unavailable')
            previous, conn = self._lanes.get(owner, (None, None))
            self._lanes[owner] = (None, None)
        keep = False
        try:
            if conn is None or previous != url or conn.sock is None:
                if conn is not None:
                    conn.close()
                # HTTP can finish a valid chain response with Connection: close.
                # Never silently reconnect to send data. The caller owns the
                # bounded retry, including fresh chain checks and work charges.
                if self._require_chain_on_open and not _chain_only(raw):
                    raise OSError('Wallet connection interrupted')
                options = {'timeout': _remaining(deadline)}
                if secure:
                    conn = http.client.HTTPSConnection(host, port, context=self._context, **options)
                else:
                    conn = http.client.HTTPConnection(host, port, **options)
                conn.auto_open = 0
                conn.connect()
                if not secure and conn.sock.getpeername()[0] not in ('127.0.0.1', '::1'):
                    raise TransportRefused('Invalid wallet loopback peer')
            sock = conn.sock
            sock.settimeout(_remaining(deadline))
            conn.request('POST', path, body=raw, headers={'Content-Type': 'application/json'})
            sock.settimeout(_remaining(deadline))
            with conn.getresponse() as reply:
                data = _body(reply, sock, deadline)
                keep = not reply.will_close and conn.sock is sock
            return data
        except ssl.SSLEOFError:
            raise OSError('Wallet connection interrupted') from None
        except ssl.SSLError:
            raise TransportRefused('Wallet TLS validation failed') from None
        except (OSError, http.client.IncompleteRead):
            raise OSError('Wallet connection interrupted') from None
        except (http.client.HTTPException, ValueError, OverflowError):
            raise TransportRefused('Invalid wallet transport response') from None
        finally:
            if conn is not None:
                with self._lock:
                    if keep and not self._closed:
                        self._lanes[owner] = (url, conn)
                    else:
                        conn.close()

    def close(self):
        with self._lock:
            self._closed = True
            for _, conn in self._lanes.values():
                if conn is not None:
                    conn.close()
            self._lanes.clear()
