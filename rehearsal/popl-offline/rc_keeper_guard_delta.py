"""Follow-up to the pinned reset-read correction, applied to source bytes only."""
from hashlib import sha256


BASE = '96dce384e1f9b5e52e5c10e5bfa6af97fa8f6e1bce18fd38341d1e058ae7a8ac'
CHECK = b'''    def _guard_after_clear(self,bucket: int,status: dict[str,Any]) -> None:
        """Authenticate each recovery read, even across a mid-cycle RPC failover."""
        clear=self.state.get(CONFIRMATION_CLEARS,{}).get(str(bucket))
        if not self._v12 or clear is None:return
        number,stamp,digest=status['block_number'],status['block_timestamp'],status['block_hash']
        anchor=self.state.get('receipt_anchor')
        if anchor is None:
            raise RpcError('Missing confirmed checkpoint after reset')
        if anchor['number']<clear['number'] or anchor['timestamp']<clear['timestamp']:
            raise RpcError('Confirmed checkpoint precedes reset')
        expected={}
        def remember(height,identity,timestamp):
            if (height>number or timestamp>stamp or
                    (height==number and (identity,timestamp)!=(digest,stamp)) or
                    expected.setdefault(height,(identity,timestamp))!=(identity,timestamp)):
                raise RpcError('Confirmation read conflicts with an earlier anchor')
        for record in (clear,anchor):
            if number-record['number']+1<self.confirmations:
                raise RpcError('Confirmation read lost receipt depth')
            remember(record['number'],record['hash'],record['timestamp'])
        prior=self._recovery_reads.get(bucket)
        if prior is not None:remember(*prior)
        def verify(height,identity,timestamp):
            header=self.rpc.call('eth_getBlockByNumber',[hex(height),False])
            if (not isinstance(header,dict) or
                    rpc_quantity(header.get('number'),'confirmation height')!=height or
                    rpc_hash(header.get('hash'),'confirmation hash')!=identity or
                    rpc_quantity(header.get('timestamp'),'confirmation time',minimum=1)!=timestamp):
                raise RpcError('Confirmation anchor changed')
        for height,pair in expected.items():verify(height,*pair)
        tip,_=self._head(observation=status)
        if tip>number:verify(number,digest,stamp)
        self._recovery_reads[bucket]=(number,digest,stamp)

    def _checked_confirmation_read(self,bucket: int,*,quoting: bool=False) -> dict[str,Any]:
        status=self.rebalance_confirmation.status(bucket)
        self._guard_after_clear(bucket,status)
        if quoting and self._v12 and str(bucket) in self.state.get(CONFIRMATION_CLEARS,{}):
            # Our own observation intent removes the clear atomically. A new
            # foreign record after eligibility must never inherit our estimate.
            if status['observation_identity']!='0x'+'0'*64:
                self._mark_confirmation_reset(bucket,force=True)
                self._rebalance_reset_due=bucket
                raise RpcError('Observation appeared after reset')
            if self.state[CONFIRMATION_CLEARS][str(bucket)]['awaiting_healthy_read']:
                raise RpcError('Reset requires a fresh eligibility read')
        return status

'''


def candidate(previous_monitor_bytes):
    if sha256(previous_monitor_bytes).hexdigest()!=BASE:
        raise ValueError('Expected the verified reset-read candidate')
    start=previous_monitor_bytes.index(b'    def _checked_confirmation_read(')
    stop=previous_monitor_bytes.index(b'    def _confirmation_status(',start)
    raw=previous_monitor_bytes[:start]+CHECK+previous_monitor_bytes[stop:]
    # Preserve the reviewed bytes outside these explicit edits.
    for old,new in (
        (b'self._confirmation_scans = {}',b'self._confirmation_scans = {}\n        self._recovery_reads = {}'),
        (b'self._confirmation_scans.clear()',b'self._confirmation_scans.clear()\n        self._recovery_reads.clear()'),
        (b"return {'nonempty':identity!=0,'side':side}",
         b"self._guard_after_clear(bucket,proof)\n            return {'nonempty':identity!=0,'side':side}"),
        (b'current=self._checked_confirmation_read(bucket)',b'current=self._checked_confirmation_read(bucket,quoting=True)'),
        (b'def _confirmation_status(self,bucket: int)',b'def _confirmation_status(self,bucket: int,*,quoting: bool=False)'),
        (b'try:return self._checked_confirmation_read(bucket)',b'try:return self._checked_confirmation_read(bucket,quoting=quoting)'),
        (b'quote=self._confirmation_status(bucket)',b'quote=self._confirmation_status(bucket,quoting=True)'),
        (b'review_head,timestamp = self._head(observation=quote) if quote is not None else self._head()',
         b'''try:
            review_head,timestamp = self._head(observation=quote) if quote is not None else self._head()
        except (ValueError,RpcError):
            if quote is not None and self._v12:self._mark_confirmation_reset(bucket)
            raise'''),
    ):
        if raw.count(old)!=1:
            raise ValueError('Unexpected keeper source context')
        raw=raw.replace(old,new)
    compile(raw,'keeper/monitor.py','exec')
    return raw
