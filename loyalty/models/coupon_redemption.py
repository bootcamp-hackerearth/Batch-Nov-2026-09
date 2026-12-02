from datetime import datetime
import uuid


class CouponRedemption:

    def __init__(
        self,
        id=None,
        code=None,
        member_id=None,
        txn_id=None,
        value_applied=0,
        redeemed_at=None
    ):
        self.id = id or uuid.uuid4()
        self.code = code
        self.member_id = member_id
        self.txn_id = txn_id
        self.value_applied = value_applied
        self.redeemed_at = redeemed_at or datetime.now()