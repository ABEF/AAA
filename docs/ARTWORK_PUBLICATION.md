# Artwork upload bundle and immutable publication

Publication cardinality is **1,000 mint inventory entries**, **542 distinct
selected base looks**, and **2,784 supported SVG renderer states**. The1,000
entries can reuse base looks;58palettes×4patterns×3rarities×4evolutions defines
the full supported publication. Verify all2,784 paths, not1,000×4unique designs.
This clarification changes no artwork, assignments or publication state.

The 2026-10-15 preparation tool packages the approved existing artwork without
regenerating its texture. It verifies all 2,784 renderer filenames against the
contract's packed palette/pattern catalogue, source image SHA-256 hashes,
self-contained SVG resources and reference JSON image paths. It rejects processing instructions/DTDs, XML base, active/style/escaped resource
channels and duplicate/nonfinite JSON before packaging, then streams the resulting
archive back and verifies every member. This validates the approved static format;
it is not a general-purpose browser sanitizer. [Audit evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-execution-20261029/REVIEW.md). Existing output directories
are never overwritten.

## Verify the V12 assignment and content

Use the [V12 wrapper](../rehearsal/v12-sale-content/content.py) for the fresh
candidate. The original catalogue describes VRF. Its historical bytes remain
unchanged. The wrapper keeps the palettes, patterns, packed codes and images,
replaces the obsolete description in the private bundle and embeds the public
one-based order in `ordinalBaseNames`. Check the
[assignment table](../evidence/v12-sale-content-20261213/ORDER.csv) and
`artworkOrderHash()` before publishing. The next ordinal is predictable across
all stages. Repeated looks are intentional. The displayed weight is intrinsic,
while entitlement requires activation.

From the contract repository root with Python 3.11+, supply the reviewed
website Git checkout and an unused private directory outside the site.

```sh
python -I -B rehearsal/v12-sale-content/content.py --website ../../aaa-website --output path/to/new-private-bundle
```

The [source and archive receipt](../evidence/v12-sale-content-20261213/CONTENT.json)
pins the website revision and artwork tree. Compare the 5,569 individual Git
blobs, traits, image hashes, mapping and the resulting catalogue digest.
On any mismatch stop and investigate the source change. Do not repin an edited
manifest or reuse failed output. This procedure grants no publication authority.

The output's `content-bundle/` contains `popl-artwork-ipfs.tar.gz`, `SHA256-manifest.json` and
`bundle.json`. The archive's `content/` directory contains 2,784 SVGs, 2,784
reference metadata JSONs, the source manifest, packed contract catalogue and
checksum manifest: **5,571 files**. The contract generates live token metadata
on chain; these reference JSONs are not fixed per-token balances or fee history.

The [renderer check](../evidence/v12-sale-content-20261213/RENDER.json) read
all 1,000 ordinal getters and 1,000 actual tokenURIs on the synthetic guarded
graph at one block. There were 999 Activated and one Dormant. Separate pure
renderer previews checked the four evolutions for every ordinal, plus 1,000
unavailable valuations and 1,000 LP exits. Both latter previews reuse Activated
art with distinct labels. The 4,000 scheduled lookups use 2,168 distinct
files. These checks cover path and metadata agreement. They do not measure
served bytes or marketplace rendering. See the [rehearsal inputs](OPENSEA_MINT.md#rehearse-guarded-v12-sale-accounting).

For Vault RC1, [compare delivery and both setup inputs](OPERATOR_MANUAL.md#match-rc1-artwork-to-the-setup-plan)
before accepting a constructor root or planned one-time write. Preserve
the original CAR and metadata evidence. A valid local directory does
not establish gateway availability or marketplace indexing.

## Reproduce the offline V12 content root

The local candidate for the original V12 order is

`ipfs://bafybeih6opdesrpb6hvle5ccui6ojfyaxgwawgfwi6mft4t2hopji6cxwy/`

Keep the trailing slash. This is the flat directory containing the SVGs, with
no extra `content/` in image URLs. Do not configure this candidate for launch
until an independent content review and retrieval checks pass. No upload,
pin, marketplace request, contract write or base URI approval occurred.

1. Match the private archive against the [bundle proof](../evidence/v12-sale-content-20261213/CONTENT.json).
   Use [Kubo 0.39.0](https://github.com/ipfs/kubo/releases/tag/v0.39.0) on
   Windows amd64. Verify the release archive and executable before use.
   The script checks the exact executable digest in the
   [offline receipt](../evidence/v12-delivery-20261216/CAR.json).
2. In a private scratch area supply an unused output path, the reviewed
   archive and executable, and the matching [website tree](https://github.com/ABEF/AAA-website/tree/1cf2e3e52e286cedc4ae0ce52509b353e275f2cf).
   From the contract repository root use Python 3.11+ and Node 24.
   Install the locked reader dependencies separately before offline verification.

~~~powershell
npm ci --prefix rehearsal/v12-delivery --ignore-scripts --no-audit --no-fund
if ($LASTEXITCODE) { throw "Dependency installation failed" }
python -I -B rehearsal/v12-delivery/package_car.py --archive "$archive" --kubo "$kubo" --output "$newFolder"
if ($LASTEXITCODE) { throw "Import refused" }
node rehearsal/v12-delivery/verify.mjs "$newFolder" "$newReceipt"
if ($LASTEXITCODE) { throw "CAR refused" }
python -I -B rehearsal/v12-delivery/catalog.py "$newFolder/content" "$website"
if ($LASTEXITCODE) { throw "Website catalogue differs" }
~~~

3. Compare root, order, manifest and path digests with the receipt. The
   [importer](../rehearsal/v12-delivery/package_car.py) creates a disposable
   offline repository with CIDv1, SHA-256, 262,144-byte chunks, balanced
   UnixFS and raw leaves. The [independent reader](../rehearsal/v12-delivery/verify.mjs)
   verifies every referenced block, all 5,571 file bodies and the 4,000
   ordinal paths. [Catalogue verification](../rehearsal/v12-delivery/catalog.py)
   checks 2,168 distinct referenced SVGs and the generated website table.
   The private CAR is `artwork.car` inside the new folder. Keep the node
   directory private. Never ship it with the CAR.
4. Any difference stops release. Preserve the failed output, investigate
   and use a new directory. A deliberate artwork change requires a new
   order and root review, updated pins and new evidence. Never overwrite
   earlier receipts. Under separate authorization complete the
   [publication procedure](#publication-procedure).

## Verify artwork recovery

In an isolated [V12 review copy](FRONTEND_API.md#v12-browser-profile),
leave `artworkCid` unset for primary files only. To test the backup, set it
to the exact directory CID above without `ipfs://` or a trailing slash.
The server must expose those verified bytes at `/ipfs/<cid>/<name>.svg`
on the same origin. The normal route is `/assets/nfts/<name>.svg`.
Both require HTTP 200, SVG content type, at most 1 MiB decoded, no
redirect and the catalogue SHA-256. With the backup enabled, allow
15 seconds for the primary within a shared 30-second limit. A wrong
root stops image review. Neither route can change the confirmed stage.

If both fail, correct delivery and choose **Retry image**. A refresh
clears the session's verified image cache. LP exited retains Activated
art with separate exit metadata. Never substitute Dormant. Remove the
optional CID in the private review copy to restore primary-only operation.

Use the [private lab prerequisites](CLAIM_PLANNING.md#reproduce-the-isolated-v12-checks),
the verified extracted `content` directory and fresh output paths.

~~~powershell
python -I -B rehearsal/v12-claims-delivery/rendered.py --anvil "$anvil" --population "$population" --cache "$cache" --output "$newRenderer"
if ($LASTEXITCODE) { throw "Renderer refused" }
node rehearsal/v12-claims-delivery/gateway.mjs "$website" "$verifiedContent" "$newRenderer" "$newReceipt"
if ($LASTEXITCODE) { throw "Gateway rehearsal refused" }
~~~

The [renderer](../evidence/v12-claims-delivery-20261218/RENDERED.json) uses the
candidate root as an argument. The [browser rehearsal](../evidence/v12-claims-delivery-20261218/GATEWAY.json)
uses a loopback server and reference JSON examples. Neither sets a live
base URI, uploads content or establishes marketplace cache refresh.

<a id="remaining-publication-steps"></a>

## Current artwork revision

The 2026-10-20 Twin circuit routes revision replaces Vertical ribs in stable slot
`ribs` (index 3), preserving inventory and image paths. Any bundle prepared before
this revision contains the older artwork and must not be selected for the new
release. Prepare/verify the full bundle from the matching website commit, obtain
a new content root when publishing, and bind that root before sealing. Existing
historical bundles remain evidence for their original bytes, not this revision.
See [current artwork verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/twin-circuits/VERIFICATION.md).

Reference metadata now keeps intrinsic rarity weight1/2/3 distinct from activation
eligibility. The local website correction changes no SVGs, catalogue inventory or
manifest effective example-ledger fields.72historical references remain historical.
Do not select old reference JSON merely because the image hashes match; prepare
the bundle from the reviewed source revision. This source correction is not an
upload, CID, pin, immutable-base-URI decision or marketplace refresh verification.

## Lifecycle rendering acceptance

Use the [80-case lifecycle matrix](METADATA_LIFECYCLE.md), not just the four
evolution filenames. Verify unrevealed, unavailable, parked, LP-exited,
unpaid/paid principal and predecessor/successor presentation against the exact
profile and marketplace. Current metadata2 LP-exited metadata reuses Activated art with a separate terminal/settlement label; no
new terminal image has been approved or added; a distinct image needs a compatible
renderer mapping as well as reviewed content before immutable binding/seal.
Existing preflight rejects empty/structurally invalid roots and missing/unreviewed
path manifests; actual CID/DAG/content validation requires independent review. Access sealing alone
is not that review. An emitted ERC-4906 event is not confirmed media retrieval.

The [isolated watcher rehearsal](../evidence/popl-complete-20261230/INDEX.json)
checked refresh events for all 1,000 actual IDs on each of two states.
Separate lifecycle checks covered activation, growth, price changes, parking,
resumption and an exit payment during RPC failures. Use the
[operator recovery procedure](OPERATOR_MANUAL.md#metadata-lifecycle-and-marketplace-recovery)
to verify the saved cursor, resolve pending notifications and check real
marketplace delivery separately. No production watcher was enabled.

### Verify a range refresh after interruption

Follow [receipt recovery](OPERATOR_MANUAL.md#recover-a-direct-metadata-refresh)
before checkpointing the watcher. The [50-event check](../evidence/popl-integrity-20261230/WATCHER.json)
used mint ordinals 385–434, including a principal payment during the read gap.
The receipt attests the IDs refreshed. Recompute the corresponding fingerprints
at the canonical block and check each changed token URI and image independently.
An event alone cannot establish that a marketplace indexed or cached that image.

### Save and reconcile a direct refresh

For a direct wallet transaction with a known hash, preserve the original
watcher state. Using the matching trusted checkout and assembly, export just
the pending `metadata_observation` object as private JSON. Check its lifecycle2
renderer address and runtime hash, inclusive ordinal range, observation block
and maximum age against the original reviewed settings. Never supply a journal,
wallet file or signer. Use a private directory with new paths on a filesystem
supporting hard links and the original V12 read configuration.

~~~powershell
$tool = 'rehearsal/popl-integrity/watcher_restart.py'
$digest = python -I -B $tool save --capsule $capsule --read-config $readConfig --observation $metadataObservation --sender $originalSender --tx $savedHash --output $newArchive
if ($LASTEXITCODE -ne 0) { throw 'Stop and retain original request' }
~~~

Save the returned SHA-256 separately. This first step records a request offline.
After interruption retrieve that digest from the separate record and run only
the second command with the original archive. Use a fresh review path.

~~~powershell
python -I -B $tool recover --capsule $capsule --read-config $readConfig --saved $newArchive --saved-sha256 $digest --output $newReview
~~~

On failure preserve all files. Investigate the original transaction, deployment,
history and canonical anchors before retrying the read. Never resubmit or edit
the journal. On success, compare `changed_by_event` (differences between the
observation and the event block) with `changed_after_event` (later differences).
Review `rescan_ordinals` at a fresh confirmed anchor. Expired observations
require the full saved range. These are instructions for further reads only.
The tool cannot advance a watcher checkpoint, authorize a send or verify OpenSea.

The [process interruption check](../evidence/popl-integrity-20261230/WATCHER_RESTART.json)
used release `bc1a9b27…`. A payment changed ordinal 435 before the refresh
and another changed 484 during interruption. Only 484 needed a fresh scan.
The separate offline controls used `31cc730d…`. Always recover under the
original release. The [local harness](../rehearsal/popl-integrity/watcher_restart_lab.py)
uses the original synthetic 384-paid cut and a fresh PID-checked loopback child.

[Verify indexed display fields](OPERATOR_MANUAL.md#check-indexed-artwork-against-confirmed-metadata)
after a refresh. Preserve both ordinal lookups and compare the description,
lifecycle and every trait even when the image stays the same. A local
filename match cannot qualify a different published root.

## Publication procedure

Track completion in the [metadata task](../TODO.md#task-metadata-ops). These are procedural instructions, not a second task-status list.

- Select a pinning provider and review its import/CAR support, retention and
  payment terms. No account, purchase, public upload or pin is supplied by this tool.
- Extract the verified archive, import the **contents of `content/`** as the
  root directory with a pinned Kubo/importer version and explicit UnixFS import
  settings. Record those settings and the resulting directory CID. Do not use a
  mutable IPNS name or assume the archive's SHA-256 is an IPFS directory CID.
- Independently verify every `ipfs://<CID>/<artwork-id>.svg` path and its
  bytes against the manifest. Use an independent importer or CAR verification,
  plus retrieval through the selected provider and another gateway.
- Pin the complete DAG redundantly and monitor retrieval. Content addressing
  prevents unnoticed replacement; it does not ensure someone keeps serving it.
- Configure and independently review `NFT_BASE_URI=ipfs://<CID>/` before
  freezing/sealing the collection, retaining its trailing slash and flat SVG paths.
  Budget actual constructor bytes as well as compiled NFT initcode size.
- Rehearse Dormant/Activated/Enhanced/Singularity rendering, stale/outbound/parked
  valuation fallback and ERC-4906 refresh on the target marketplace/test deployment.

The prepared bundle deliberately reports `root_cid=null`, `uploaded=false` and
`pinned=false` until the publication steps actually happen. Provider selection
was deferred by the user. See the [IPFS importer guidance](https://docs.ipfs.tech/how-to/command-line-quick-start/)
and the [release approval record](RELEASE_CHECKLIST.md).
