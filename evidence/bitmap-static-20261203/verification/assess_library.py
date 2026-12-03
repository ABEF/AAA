"""Record current source-specific reasoning for the ten bitmap detector contexts."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path(__file__).resolve().parent
QUEUE = PRIVATE / 'classification-001/FRESH_CONTEXTS.json'
LIBRARY = 'src/libraries/ExactRoyaltyAllocation.sol'
assert hashlib.sha256(QUEUE.read_bytes()).hexdigest() == '15e3a3d965a45ea9a1a914b83483848c9171564f8c43f7644c9f4bba5cc9e62c'
assert hashlib.sha256((ROOT / LIBRARY).read_bytes()).hexdigest() == '16011c45d213be23e8841013c626a3afbe7e0f99d0cd316d1dd2c2cf983a7644'
rows = [row for row in json.loads(QUEUE.read_bytes())['findings'] if LIBRARY in row['referenced_paths']]
assert len(rows) == 10
reasons = {
    76: ('false_positive',
         'The actual Yul is shl(and(end-1,255),1): its first argument is the shift distance and its second is the deliberate value1. This sets exactly bit(end-1)%256, not a swapped value/distance. Slither0.11.6 flags an IR constant shifted value with a variable distance; that heuristic also flags intentional bitmap construction. _enrollTo proves strictly increasing1<=end<=1000, so word index is0..3. The OR preserves earlier boundaries, with full256-bit roundsAt separate. end1/256/257/1000 select bit0/255/0/231 in the correct words. Swapping the arguments to silence the warning would corrupt the bitmap. Existing source-exact dense/sparse all1000-ordinal and actual999-to1000 controls support this domain proof; no tests are rerun.'),
    77: ('false_positive',
         'The actual Yul lower-bound mask is not(sub(shl(and(ordinal-1,255),1),1)). The deliberate constant shifted value1 creates 2^offset; subtract1 marks only lower bits, then NOT keeps bit(offset) and higher. It is not a reversed shift. offset0 retains the whole word; offset255 keeps the highest bit. The caller returns for ordinal0 or ordinal>eligibleCount, whose count is capped1000. At most four words are scanned; word==0 reverts before the pinned BitMath least-set-bit lookup. Current source then reconstructs the first stored end>=ordinal and reads its full256-bit coefficient. No input exceeds the word domain and no financial amount is shifted. Existing exact-source word-edge/dense/sparse/fault-gap controls are reused, not rerun.'),
    198: ('informational',
          'enroll uses a local uint256 rounds argument, distinct from the library rounds(Book) function. The body passes this coefficient to enrollValidated after its end/order checks; it never tries to call the shadowed name. Production uses the separately caller-validated entry. No selector, authority, monetary width or coefficient changes arise from this lexical name. Renaming for style would unnecessarily invalidate the accepted source/build/gas pins.'),
    203: ('informational',
          'birth names one return value rounds while the library also defines rounds(Book). Its body validates ordinal then returns birthActivated; it does not dispatch the function through that local return variable. Both returned values retain their exact uint256 types and the caller receives the same boundary/coefficient pair. The naming warning is real style information, not an entitlement change.'),
    204: ('informational',
          'enrollValidated has a uint256 coefficient argument named rounds; the assembly stores that argument to the exact roundsAt[end] mapping location. It does not invoke rounds(Book) by a shadowed identifier. The sole production caller obtains the value explicitly from allocationBooks[asset][unit].rounds() before entering this scope. No rounding, truncation or changed function resolution results.'),
    205: ('informational',
          'birthActivated names its uint256 coefficient output rounds and assigns cohort.roundsAt[end]. The library rounds(Book) helper is not called in this function; the return-variable name cannot replace an external selector or widen authority. Its value is full width and is subtracted as the same birth coordinate by _ticketShare.'),
    441: ('informational',
          'Current birthActivated assembly only reads the four direct end words at cohortBase+1..4. ordinal is positive and<=1000 at the production _ticketShare caller; index begins0..3 and only increments while below3. It first masks the current word, then scans whole later words, so the resulting nonzero bit is the exact lower_bound boundary. The explicit zero check precedes the nonzero-only BitMath leaf; end reconstruction is uint256 arithmetic. There are no storage writes, external calls, callbacks or added authority. No old uint16[] slots are reinterpreted; fresh payload7 and logical canonical rows remain required.'),
    445: ('informational',
          'Current _bookRound assembly reads the Book packed word shifted32, or exactly Book.slot+1 when its high-bit spill tag is set. The bitmap change leaves this Book encoding and full256-bit spill unchanged; no coefficient is narrowed to the bitmap presence width. The value is a modulo2^256 accounting coordinate, not cash or a monetary cap. No writes or external calls occur. The exact source-specific current body was re-inspected rather than accepting its moved line fingerprint automatically.'),
    447: ('informational',
          'Current enrollValidated stores a fulluint256 coefficient at keccak256(abi.encode(end,cohortBase)) and ORs the one boundary bit at cohortBase+1+floor((end-1)/256). Actual compiler layout has roundsAt at offset0 and uint256[4] at offset1; the parent is a per-asset mapping value, so other top-level fields do not shift. _enrollTo enforces strictly increasing positive counts, with activation/canonical provenance capped1000. Scratch memory writes are confined to0..63, preserving free-memory/zero-slot conventions. The function adds no external call and cannot be called by an arbitrary wallet. Historical array storage is incompatible; canonical export flattens rights and the target rebuilds cohorts instead of raw copying.'),
    466: ('informational',
          'Current credit assembly remains the unchanged Book algorithm: checked globalBefore+amount precedes coordinate writes, _validate enforces cursor<positiveweight<=3000, and _step supplies the bounded cursor/turn increment. It updates only Book.slot and the full-width spill at slot+1. Complete-round coefficients deliberately add modulo2^256 while real same-currency liabilities remain checked and funded in the ledger. Initial/current cursor fields and the spill tag retain their original encoding; no bitmap word aliases them. The current zero/full-width/wrap semantics were re-inspected and source-exact existing controls reused without rerun.')
}
assert {row['current_index'] for row in rows} == set(reasons)
for row in rows:
    row['disposition'], row['rationale'] = reasons[row['current_index']]
    row['review_scope'] = 'Fresh individual source/caller/layout assessment for this actual bitmap record; not independent audit, an automatic suppression or a whole-project proof.'
report = {
    'schema': 1, 'count': 10, 'findings': rows,
    'confirmed_new_defects': [], 'Solidity_or_safeguard_changes': False,
    'supporting_existing_evidence': 'evidence/activation-q03-20261202/component/BITMAP_COMPONENT_002.json',
    'primary_shift_semantics': [
        'https://docs.soliditylang.org/en/v0.8.26/yul.html#evm-dialect',
        'https://eips.ethereum.org/EIPS/eip-145'],
    'detector_heuristic': 'Pinned installed Slither0.11.6 shift_parameter_mixup.py flags a constant IR shifted value with a variable distance; it does not prove a semantic operand reversal.',
    'new_test_or_analyzer_executions': 0, 'independent_audit': False,
}
with (PRIVATE / 'LIBRARY_ASSESSMENTS.json').open('x', encoding='utf8', newline='\n') as stream:
    json.dump(report, stream, indent=2)
    stream.write('\n')
print({'individual_library_contexts': len(rows), 'two_high_shift_contexts': 'source-specific false positives', 'no_source_edits_or_test_execution': True})
