# API client admission and proxy operation

The read/unsigned-preparation services enforce bounded per-client work admission.
This is implemented locally; public API hosting, real provider quotas and Linux
operating qualification remain under [host services](../TODO.md#task-host-services).
No transaction signer, wallet session or RPC credential is exposed by this feature.
The manifests must identify the exact deployment/profile explicitly. The current
candidate uses accounting7, custody5, Policy2, mint3 and canonical V12. Earlier
listeners include Policy1 and mint2/V10 profiles. Accounting6/V6 retains its original decoding. Served poplint
current3 and historical Anvil installations are not upgraded by source support. Admission does not qualify contracts,
prices or routes, and preparation never broadcasts a transaction.

## Full-wallet freshness and read admission

The historical [separate-route wallet qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/wallet-view-20261121/REVIEW.md)
needed190 reads for1,000 holdings before cards: at one read/second with burst12,
the earliest last read was178seconds, beyond the website's120-second snapshot
age. Profile1 compact pages reduced the three-currency shape, but1,000 NFTs and
66 descriptors still require63x17=1,071 two-axis data pages.

Explicit reviewed `wallet_read_batch: 1`/wallet_view_profile2 separates63
ownership/summary pages from17 four-currency aggregate earnings pages:80 data
pages, plus protocol/final proof/card reads. The new exact GET route is
`/v1/wallets/<address>/aggregate/<confirmed-block>/<asset-offset>` and is included
in the reviewed Nginx allowlist; an existing proxy is not updated automatically.
The backend and isolated worker enforce the same fixed-block and bounded cursor
validation. Never use a broader path proxy to bypass the exact route policy.

This page count is not elapsed-time, provider, maximum-lineage, full F6/V10 or
public-host acceptance. Preserve read1/s/burst12, all work/freshness/response
limits and final canonical checks. The consumer paces requests; parallelism does
not replenish tokens faster. Missing currencies or incomplete/mixed snapshots
remain unavailable rather than partial totals. Do not split identities, multiply
services or raise rate/age limits to claim a pass. See [the read profile](FRONTEND_API.md#opt-in-whole-wallet-earnings-profile2).

## Capacity and identity

| Control | Default, per API process |
| --- | --- |
| Concurrent work per client IP | 2, configurable with `--per-client-active 1..4`. Keep below `--workers` to leave capacity for another client. |
| Read admission | One token/second, maximum burst of 12; all accepted read routes share it. |
| Unsigned preparation admission | Six tokens/minute, maximum burst of 2; independent of reads. |
| Client table | Maximum 4,096 entries. No queue or per-client timer. Only idle entries whose budgets can fully replenish are evicted. A full table returns 503. |
| Existing server bounds | Four worker slots/eight HTTP connections by default; request, child-process and ingress deadlines remain. |

Concurrent requests share one locked budget. Invalid transaction inputs discovered
by the preparer and failed upstream reads still consume admission; retrying must
not provide free expensive work. A disconnected client retains its lease until
the already-started bounded work and HTTP cleanup finish. No resubmission occurs.

Without `--proxy-origin`, identity is the TCP peer address. `X-Forwarded-For` and
`Forwarded` never select a budget. A supplied `X-PoPL-Client-IP` is rejected to
catch accidental proxy misconfiguration. Existing loopback clients continue to
work, sharing the loopback IP's budget; the separate disposable launcher is not
changed. The embedding `ReadServer` constructor requires an explicit admission
object; both production command-line entry points always install one.

With `--proxy-origin https://EXACT-HOST`, the service requires one valid
`X-PoPL-Client-IP` from a proxy connecting over **127.0.0.1**. The public proxy must
overwrite that header from the actual TCP client; no forwarded identity chain is
trusted. Duplicate/malformed/zone-scoped addresses fail closed. Equivalent IPv6
spellings and IPv4-mapped IPv6 share a key. This trusts the local machine/proxy:
untrusted local processes must not have access to these listeners.

Proxy-mode POST requests require the exact configured HTTPS Origin. An Origin on
GET must also match; absent Origin on a public read is allowed. Cross-site Fetch
Metadata is rejected. Origin checks prevent accidental cross-site browser use;
they are **not authentication** (non-browser callers can set Origin themselves).
No CORS wildcard, cookies or authorization header is needed for these endpoints.

IP capacity is not a unique-user identity: shared NAT clients share a budget,
IPv6/multi-address clients can have several budgets, and this is not DDoS protection.
Do not introduce wallet-address-based quotas: anyone can submit arbitrary wallets.

## Configure and start

Authority: infrastructure operator, no contract governance call. Use reviewed
deployment/history/pricing and optional transaction manifests; never add a key.
Substitute the actual reviewed same-origin website host and filesystem paths:

Startup reads every supplied configuration file as a strict UTF-8 JSON object
before constructing workers or listeners. Nested/escaped duplicate keys,
nonfinite/overflowing floating-point values and nonobject roots are rejected through the existing
fixed error messages. No file is rewritten and a rejected startup performs no
RPC work. Repair the reviewed private file; do not normalize ambiguous input or
change a deployment/profile merely to make startup succeed. This does not change
the separate bounded HTTP-body parser or its limits.

### Split the paired reader and previews

Use three private loopback listeners for the paired V12 site. Grouped wallet
RPC requires checkpoint admission. A listener using this admission rejects
both preparation policies at startup. The read-only listener would answer a
forwarded POST with 405. Both preparation listeners use the same private
preview projection and verify live contracts directly. Claims stay scalar.
Port 8788 supports [grouped contribution checks](OPERATOR_MANUAL.md#group-activation-and-growth-reads)
by separate activation policy. It defaults to scalar. Keep the two policies
separate. [Grouped Entry measurements](../TODO.md#grouped-entry-checks)
reduce POST demand while keeping all RPC methods. Check burst capacity
and billing for both. [Entry TLS reuse](OPERATOR_MANUAL.md#reuse-one-connection-per-entry-preview)
is an additional opt-in on 8788 only. It affects the connection from
worker to RPC, independently of inbound HTTPS and wallet reads.
The [previous Ubuntu checks](../TODO.md#ubuntu-entry-capacity) used
isolated HTTPS workers. Use [the capacity procedure](OPERATOR_MANUAL.md#size-grouped-entry-requests-separately)
to count whole waves once. Live controls remain separate from full
preview qualification. The newer optional [binding reader](../TODO.md#entry-binding-reads)
requires grouping and TLS reuse on 8788 plus `entry_binding_batch: 1`.
Use `--ubuntu-binding-entry` for the [isolated Ubuntu measurements](../TODO.md#ubuntu-entry-binding-checks).
The public [reader controls](OPERATOR_MANUAL.md#check-the-entry-readers-on-robinhood)
use synthetic targets. [Check team quotas and billing](OPERATOR_MANUAL.md#check-pinax-quotas-and-billing)
for complete minutes, including preflights, approval follow-up and retries.
Verify live PoPL execution, actual metering and sustained traffic separately.
Use `--binding-entry` for Windows only.
The following startup example is for an authorized lab only.

~~~sh
python3 -I -B rehearsal/popl-ingress/listeners.py --pair /etc/popl/read.json /etc/popl/preview.json
python3 -I -B rehearsal/popl-ingress/listeners.py --routes prefixed
python3 -m frontend_api.server --config /etc/popl/read.json --reuse-checkpoint-admission --port 8787 --workers 4 --max-connections 8 --per-client-active 2 --proxy-origin https://popl.example.test
python3 -m frontend_api.server --config /etc/popl/preview.json --transaction-config /etc/popl/transactions.json --port 8789 --workers 4 --max-connections 8 --per-client-active 2 --proxy-origin https://popl.example.test
python3 -m frontend_api.activation_server --config /etc/popl/preview.json --activation-config /etc/popl/activation.json --port 8788 --workers 4 --max-connections 8 --per-client-active 2 --proxy-origin https://popl.example.test
~~~

Compare [both projections and review pins](OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews)
offline before starting anything. Each service needs its own worker, memory and
RPC budget. The measured 512 MiB envelope covers the reader only. Size and
test concurrent GETs and reviews before hosting. Keep the common proxy limits
across all services. Client admission inside each process is independent.

For the split topology use the **rendered** locations include in the next
steps. `--routes prefixed` emits the complete `/api` include on stdout.
`--routes root` emits the root version. Review the output against the pinned
original. Only the Host and upstream for the two claim paths change to 8789.
Store the result separately from the original template. The original two-port
templates still serve compatible ungrouped listeners. They cannot route
claims to the grouped reader. For read-only operation omit the unused
listeners and remove their entire POST locations. A failed preview must never
be retried on another backend. Keep the proxy origin set for every exposed
listener. Changing policy requires restart.

Candidate Nginx includes are under [config/nginx](../config/nginx):

1. Copy the reviewed `popl-api-http.conf`, `popl-api-common.conf` and ONE selected
   locations include to `/etc/nginx/popl/`, owned by the administrator and not
   writable by API users. Include `popl-api-http.conf` once in `http {}`.
2. For browser manifest `api_prefix:"/api"`, include
   `popl-api-prefixed-locations.conf` inside exactly one reviewed TLS website
   `server {}`. It accepts only the enumerated `/api/v1` GET paths and three exact
   preparation POST paths, strips only the fixed `/api` prefix and forwards to
   the selected fixed loopback ports. Common limits/headers remain unchanged.
   Preserve website routing. The original `popl-api-locations.conf` exposes root
   `/v1` for independently reviewed root clients or an already-stripped topology;
   it does not directly serve the browser's required nonempty prefix. Another
   manifest prefix needs an explicitly reviewed literal adaptation, never a
   catch-all proxy, dynamic upstream or automatic retry.
3. Verify certificate renewal, exact host/default-host rejection, same-origin
   frontend configuration, firewall and localhost-only services. Keep header
   timeout at 5 seconds, header buffers bounded, keepalive/worker-connection limits
   finite, and all backend ports unreachable remotely. The snippets do not
   install certificates, alter a running website or authorize public hosting.
4. This profile assumes **direct TLS termination**. Do not enable inherited
   `real_ip_header`/`set_real_ip_from`, CDN/proxy-chain forwarding or PROXY protocol
   without separately reviewing the new identity boundary. Otherwise clients can
   be collapsed into one budget or an unsafe edge policy can permit spoofing.
5. Run `nginx -t` against the complete selected configuration before a controlled
   reload. Confirm startup JSON includes the intended worker/connection/client
   counts and `proxy_identity: true`. Verify protocol chain/configuration, exact
   unsigned drafts, expiry and no-store headers through the proxy.

Verify the URL the actual consumer constructs, including its prefix, before a
financial workload. A listening API/proxy does not prove correct path routing.
Queries/trailing/unknown paths must not acquire another backend route; only the
enumerated paths are proxied and the backend still validates the complete path.
Remove unconfigured POST locations from the selected include as described above.
The new source include adopts no running website or service.

The edge permits two concurrent requests per IP, six total, and eight requests
per second with an eight-request immediate burst; it does not queue excess work.
These shared Nginx limits cover all selected listeners. They are example ceilings, **not a
qualified RPC throughput budget**: each admitted request can make many RPC calls.
Backend limits remain per process; several hosts/restarts do not share persistent
quotas. Coordinate provider budgets, distributed ingress and actual peak load
before hosting. Nginx connection limits count complete headers; header/body
timeouts are inactivity limits, not the backend's absolute ingress deadline.
Keep edge connections bounded and qualify slow-client/network attacks separately.

## Combined V12 cards

Match the root or prefixed [read allowlist](../config/nginx/popl-api-locations.conf)
to the reviewed listener. Both examples allow `nfts/{id}/card/at/{block}/{hash}`
only with the fixed suffix. Keep the same proxy identity, method, no-store
and rate controls. With a separate authorization validate the intended Nginx
configuration and the selected prefix in isolation before rollout. Test an
actual edge refusal and an upstream refusal, checking that the browser sees
one `Retry-After: 10`. Only a rate-limited GET can retry under the
bounded read policy. Never automatically replay a POST. A 503 stops the view.
The [Ubuntu TLS checks](../TODO.md#https-wallet-qualification) exercised both
prefixes, rejected origins, admission limits and the full paired read load.
[Split preview routing](../evidence/popl-ingress-20261230/PREVIEWS.json)
passed both rendered layouts with real Nginx and HTTP handlers. Controlled
callbacks confirmed exact forwarding. Invalid origins and malformed JSON
never reached them. A separate POST burst reached the edge limit with
no upstream for the 429. Read the status before parsing any error body.
See the [isolated procedure](OPERATOR_MANUAL.md#verify-https-preview-routing-in-isolation).
The [combined browser run](../evidence/popl-ingress-20261230/BROWSER.json)
then exercised root `/v1` through private Ubuntu Nginx with real unsigned
builders, two concurrent read clients and synthetic RPC. Follow the
[combined procedure](OPERATOR_MANUAL.md#rehearse-unsigned-previews-with-concurrent-reads).
The [supervised run](../evidence/popl-ingress-20261230/SUPERVISED.json)
then verified three four-slot pools under one parent with two Chrome
contexts sharing an IP and two separate read clients. Check
[worker recovery](OPERATOR_MANUAL.md#check-concurrent-wallets-and-worker-recovery)
and [combined provider demand](OPERATOR_MANUAL.md#size-wallet-reads-and-unsigned-previews).
Independent service processes, production proxy identity, provider latency
and sustained maximum traffic remain separate checks.

## Responses, logs and recovery

- 429 `client_busy` / `client_rate_limited`: no worker/RPC work started for that
  request. Respect `Retry-After`; use finite jittered retries for reads. Never
  automatically replay wallet submissions. Preparation retries require a fresh
  snapshot/draft and explicit wallet confirmation.
- 503 `admission_capacity_unavailable`: the finite client table is full. Existing
  clients may continue; newly seen IPs wait until idle entries replenish. Do not
  turn this into a zero balance or bypass the limiter. Existing `service_busy`,
  unavailable projection and preparation failures retain their meanings.
- 400 proxy identity / 403 origin failures: inspect exact proxy overwrite, Host,
  service origin and browser Origin. No financial result or draft was returned.
- Application logs contain fixed `api_admission_rejected` reason/status fields,
  no IP/wallet/body. The example edge access log has status/timing/limit outcomes,
  no raw paths, queries, addresses or credentials. Apply log rotation, disk limits
  and independent alerts. Review inherited/default-server/error logs too; arbitrary
  Nginx debug/error logging can expose raw requests. Edge-generated 4xx/5xx may be
  Nginx error bodies: clients must check status before decoding a success schema.

On sustained rejection, distinguish one busy NAT, distributed load, client retry
storms, worker quarantine and upstream slowness. Inspect sanitized counters and
provider usage. Stop public ingress first for an incident; drain bounded requests,
then stop the exact reviewed service/process group. Never change contract slippage
or return cached financial results to resolve an HTTP capacity problem.

Restart the same reviewed configuration and verify cleanup and fresh protocol
responses before reopening ingress. Client budgets reset on restart; contracts,
index history and already-broadcast transactions do not. A rollback must preserve
the identity/header policy on both sides; disable affected public locations before
running older code. Do not remove proxy mode while retaining public forwarding.

## Scoped rehearsal

The reproducible tool starts only new loopback listeners and its own Nginx process,
with fake projection/preparation data, no RPC/signature/deployment:

```sh
python3 scripts/rehearse-api-ingress.py --nginx /path/to/nginx --output /external/new-api-ingress-rehearsal
```

The new output directory must be outside the repository. The tool adapts only
ports and filesystem locations, validates the real includes, tests the actual HTTP
boundary, preserves hashes/results, and shuts down its own services. See
[scoped evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/api-admission/VERIFICATION.md). This HTTP/Windows run
does not qualify production TLS, Linux hosting, RPC load or external alerts.

Directive semantics were checked against the official Nginx
[rate-limit](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html),
[connection-limit](https://nginx.org/en/docs/http/ngx_http_limit_conn_module.html)
and [proxy](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) references.
