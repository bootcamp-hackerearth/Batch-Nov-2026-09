class Coupon_redemption:
    __existing_redemptions={}
    def __init__(self,id,code,member_id,txn_id,value_applied,redeemed_at):
        if code not in Coupon_redemption.__existing_redemptions or txn_id not in Coupon_redemption.__existing_redemptions[code]:
            self.id=id
            self.code=code
            self.member_id=member_id
            self.txn_id=txn_id
            self.value_applied=value_applied
            self.redeemed_at=redeemed_at
            if code not in Coupon_redemption.__existing_redemptions:
                Coupon_redemption.__existing_redemptions[code]=[txn_id]
            else:
                Coupon_redemption.__existing_redemptions[code].append(txn_id)
        else:
            raise ValueError(f"({code},{txn_id}) transaction exists")