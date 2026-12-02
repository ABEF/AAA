"""Loopback-only reads and opt-in unsigned transaction preparation."""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler
from frontend_api.http_runtime import BoundedHandler, BoundedHTTPServer, ServiceBusy
from frontend_api.admission import AdmissionRejected, ClientAdmission, add_arguments
import json
import re
from typing import Any

from frontend_api.service import Projection, UnknownNFT, token_id
from zzz_ops.abi import address
from zzz_ops.rpc import RpcError
from zzz_ops.state import read_json

MAX_PREPARATION_BODY = 16 * 1024
MAX_PREPARATION_DEPTH = 16


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError('Nonfinite JSON number')


def _bounded_depth(payload):
    pending = [(payload, 1)]
    while pending:
        item, depth = pending.pop()
        if depth > MAX_PREPARATION_DEPTH:
            raise ValueError('JSON nesting exceeds request bound')
        children = item.values() if isinstance(item, dict) else item if isinstance(item, list) else ()
        pending.extend((child, depth + 1) for child in children if isinstance(child, (dict, list)))


def handler(projection: Projection, preparer=None) -> type[BaseHTTPRequestHandler]:
    class Handler(BoundedHandler):
        protocol_version = 'HTTP/1.0'
        server_version = 'PoPLReadAPI/1'
        sys_version = ''

        def _json(self, status: int, value: dict[str, Any]) -> None:
            body = (json.dumps(value, separators=(',', ':'), ensure_ascii=True, allow_nan=False) + '\n').encode()
            self.close_connection = True
            try:
                self.send_response(status)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Connection', 'close')
                if value.get('error') == 'service_busy':
                    self.send_header('Retry-After', '1')
                elif getattr(self, '_retry_after', None) is not None:
                    self.send_header('Retry-After', str(self._retry_after))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                # Client disconnection is not an invitation to retry work or send
                # a second error response after headers have already been sent.
                pass

        def do_GET(self) -> None:
            port = self.server.server_address[1]
            hosts = self.headers.get_all('Host', [])
            if len(hosts) != 1 or hosts[0] not in (f'127.0.0.1:{port}', f'localhost:{port}'):
                self._json(400, {'error': 'invalid_host'})
                return
            lengths = self.headers.get_all('Content-Length', [])
            if lengths not in ([], ['0']) or self.headers.get_all('Transfer-Encoding') is not None or self.headers.get_all('Expect') is not None:
                self._json(400, {'error': 'request_body_not_allowed'})
                return
            match = re.fullmatch(r'/v1/nfts/(0|[1-9][0-9]{0,77})', self.path)
            wallet = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/nfts', self.path)
            wallet_page = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/nfts/(0|[1-9][0-9]{0,15})/(0|[1-9][0-9]{0,2})', self.path)
            summary = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/summary/(0|[1-9][0-9]{0,15})/(0|[1-9][0-9]{0,2})', self.path)
            summary_all = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/summary-all/(0|[1-9][0-9]{0,15})', self.path)
            wallet_earnings = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/earnings/(0|[1-9][0-9]{0,15})/(0|[1-9][0-9]{0,2})', self.path)
            wallet_view = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/view/(0|[1-9][0-9]{0,15})/(0|[1-9][0-9]{0,2})/(0|[1-9][0-9]{0,3})', self.path)
            aggregate = re.fullmatch(r'/v1/wallets/(0x[0-9a-fA-F]{40})/aggregate/(0|[1-9][0-9]{0,15})/(0|[1-9][0-9]{0,3})', self.path)
            protocol = self.path == '/v1/protocol'
            readiness = self.path == '/v1/mint-readiness'
            earned = re.fullmatch(r'/v1/nfts/(0|[1-9][0-9]{0,77})/earnings', self.path)
            fixed = re.fullmatch(r'/v1/nfts/(0|[1-9][0-9]{0,77})(/earnings)?/at/(0|[1-9][0-9]{0,18})/(0x[0-9a-f]{64})', self.path)
            collection_earnings = self.path == '/v1/earnings'
            collection = re.fullmatch(r'/v1/collection/(0|[1-9][0-9]{0,15})/(0|[1-9][0-9]{0,2})', self.path)
            if not match and not wallet and not wallet_page and not summary and not summary_all and not wallet_earnings and not wallet_view and not aggregate and not protocol and not readiness and not earned and not fixed and not collection_earnings and not collection:
                self._json(404, {'error': 'unknown_endpoint'})
                return
            try:
                identifier = token_id((match or earned or fixed)[1]) if match or earned or fixed else address((wallet or wallet_page or summary or summary_all or wallet_earnings or wallet_view or aggregate)[1]) if wallet or wallet_page or summary or summary_all or wallet_earnings or wallet_view or aggregate else None
                if fixed and (not 1 <= int(fixed[3]) < 1 << 63 or int(fixed[4], 16) == 0):
                    raise ValueError('Invalid fixed NFT snapshot')
                cursor = wallet_page or summary or wallet_earnings or wallet_view
                if cursor and int(cursor[3]) % 16:
                    raise ValueError('Invalid summary cursor')
                if wallet_view and (int(wallet_view[4]) % 4 or int(wallet_view[4]) >= 2048):
                    raise ValueError('Invalid wallet currency cursor')
                if aggregate and (int(aggregate[3]) % 4 or int(aggregate[3]) >= 2048):
                    raise ValueError('Invalid aggregate currency cursor')
                if collection and int(collection[2]) % 16:
                    raise ValueError('Invalid collection cursor')
            except ValueError:
                self._json(400, {'error': 'invalid_snapshot' if fixed else 'invalid_cursor' if collection or wallet_page or wallet_view or aggregate else 'invalid_token_id' if match or earned else 'invalid_wallet_address'})
                return
            try:
                self.begin_work()
                if fixed:
                    method = projection.earnings_at if fixed[2] else projection.nft_at
                    result = method(identifier, int(fixed[3]), fixed[4])
                elif summary_all:
                    result = projection.wallet_summary_all(identifier,int(summary_all[2]))
                elif aggregate:
                    result = projection.wallet_aggregate(identifier, int(aggregate[2]), int(aggregate[3]))
                elif collection:
                    result = projection.collection(int(collection[1]), int(collection[2]))
                elif wallet_view:
                    result = projection.wallet_view(identifier, int(wallet_view[2]), int(wallet_view[3]), int(wallet_view[4]))
                elif wallet_page:
                    result = projection.wallet_page(identifier, int(wallet_page[2]), int(wallet_page[3]))
                elif wallet_earnings:
                    result = projection.wallet_earnings(identifier, int(wallet_earnings[2]), int(wallet_earnings[3]))
                else:
                    result = projection.wallet_summary(identifier, int(summary[2]), int(summary[3])) if summary else projection.earnings(identifier) if earned or collection_earnings else projection.mint_readiness() if readiness else projection.protocol() if protocol else projection.nft(identifier) if match else projection.wallet(identifier)
            except UnknownNFT:
                self._json(404, {'error': 'nft_not_minted'})
            except AdmissionRejected as exc:
                self.admission_rejected(exc)
            except ServiceBusy:
                self._json(503, {'error': 'service_busy'})
            except Exception:
                # Never disclose upstream errors, configured endpoints or keys.
                self._json(503, {'error': 'confirmed_projection_unavailable'})
            else:
                self._json(200, result)

        def do_POST(self) -> None:
            # The default service remains GET-only. Enabling this adapter only
            # prepares unsigned calls; it never enables signing or broadcast.
            if preparer is None:
                self._method_not_allowed()
                return
            port = self.server.server_address[1]
            hosts = self.headers.get_all('Host', [])
            if len(hosts) != 1 or hosts[0] not in (f'127.0.0.1:{port}', f'localhost:{port}'):
                self._json(400, {'error': 'invalid_host'})
                return
            planning = self.path == '/v1/claims/plan'
            if self.path != '/v1/transactions/prepare' and not planning:
                self._json(404, {'error': 'unknown_endpoint'})
                return
            if planning and not callable(getattr(preparer, 'plan_claims', None)):
                self._json(404, {'error': 'unknown_endpoint'})
                return
            if self.headers.get_all('Transfer-Encoding') is not None or self.headers.get_all('Expect') is not None:
                self._json(400, {'error': 'unsupported_request_framing'})
                return
            lengths = self.headers.get_all('Content-Length', [])
            if len(lengths) != 1 or re.fullmatch(r'0|[1-9][0-9]{0,4}', lengths[0]) is None:
                self._json(400, {'error': 'invalid_content_length'})
                return
            length = int(lengths[0])
            if length > MAX_PREPARATION_BODY:
                self._json(413, {'error': 'request_body_too_large'})
                return
            types = self.headers.get_all('Content-Type', [])
            if len(types) != 1 or types[0].lower() not in ('application/json', 'application/json; charset=utf-8'):
                self._json(415, {'error': 'application_json_required'})
                return
            try:
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError('Incomplete request body')
                payload = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_object,
                                     parse_constant=_reject_constant)
                if not isinstance(payload, dict):
                    raise ValueError('Expected a JSON object')
                _bounded_depth(payload)
            except (OSError, ValueError, RecursionError):
                self._json(400, {'error': 'invalid_json_body'})
                return
            from frontend_api.transactions import TransactionInputError
            try:
                self.begin_work()
                result = preparer.plan_claims(payload) if planning else preparer.prepare(payload)
            except AdmissionRejected as exc:
                self.admission_rejected(exc)
            except ServiceBusy:
                self._json(503, {'error': 'service_busy'})
            except TransactionInputError:
                self._json(400, {'error': 'invalid_transaction_request'})
            except UnknownNFT:
                self._json(404, {'error': 'nft_not_minted'})
            except Exception:
                # Include unexpected service failures in the same fail-closed
                # boundary. Never echo bodies, RPC errors or exception text.
                self._json(503, {'error': 'claim_planning_unavailable' if planning else 'transaction_preparation_unavailable'})
            else:
                self._json(200, result)

        def _method_not_allowed(self) -> None:
            self._json(405, {'error': 'read_only_get_required'})

        do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_HEAD = _method_not_allowed

        def log_message(self, format: str, *args: Any) -> None:
            # Paths and query text are untrusted and are not logged. Operators
            # can use the reverse proxy's bounded structured status/access log.
            pass

    return Handler


class ReadServer(BoundedHTTPServer):
    """Bounded connections; production entry points supply isolated worker pools."""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    parser.add_argument('--port', type=int, default=8787)
    parser.add_argument('--workers', type=int, default=4, choices=range(1, 9), help='Isolated request workers (1-8)')
    parser.add_argument('--max-connections', type=int, default=8, choices=range(1, 33), help='Bounded HTTP connections (1-32)')
    parser.add_argument('--transaction-config',
                        help='Reviewed fee policy for opt-in unsigned mint/claim preparation; no signing')
    parser.add_argument('--reuse-checkpoint-admission', action='store_true',
                        help='Read-only exact7/read1: eagerly validate one immutable checkpoint per pool')
    add_arguments(parser)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('port must be between 1024 and 65535')
    try:
        config = read_json(args.config, encoding='utf-8')
        transaction_config = read_json(args.transaction_config, encoding='utf-8') if args.transaction_config else None
        if not isinstance(config, dict) or args.transaction_config and not isinstance(transaction_config, dict):
            raise ValueError('Reviewed configuration must be a JSON object')
        from frontend_api.worker import WorkerPool
        projection = WorkerPool(config, transaction_config=transaction_config, workers=args.workers,
            **({'reuse_checkpoint_admission':True} if args.reuse_checkpoint_admission else {}))
    except Exception:
        parser.exit(1, 'Invalid reviewed deployment/transaction configuration.\n')
    preparer = None
    if transaction_config is not None:
        preparer = projection
    with ReadServer(('127.0.0.1', args.port), handler(projection, preparer), max_connections=args.max_connections,
                    admission=ClientAdmission(max_active=args.per_client_active), proxy_origin=args.proxy_origin) as server:
        print(json.dumps({'event': 'frontend_read_api_started', 'port': args.port,
                          'chain_id': projection.chain, 'workers': args.workers, 'max_connections': args.max_connections,
                          'per_client_active': args.per_client_active, 'proxy_identity': args.proxy_origin is not None,
                          'transaction_preparation_enabled': preparer is not None}), flush=True)
        try:
            server.serve_forever(poll_interval=.5)
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
