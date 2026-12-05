#Task5
class Coupon:
    def __init__(self, code, type, value, valid_from, valid_to,
                 max_total_uses, per_customer_limit=1,
                 stackable=False, campaign_id=None):
        #Task 11 implementation added value can be int or tuple(buy_x_get_y)
        if type=="percent_off" and (value>50 or value<1):
            raise ValueError("Percent_off type value should in in range(1,50)")
        elif type=="fixed_off" and (value<1):
            raise ValueError("Fixed_off type must have value in INR")
        elif type=="buy_x_get_y" and (value[0]<1 or value[1]<1):
            raise ValueError("buy_x_get_y should have x,y>0")        
        elif type not in ["percent_off","fixed_off","buy_x_get_y"]:
            raise ValueError("Wrong coupon type")
        self.code = code
        self.type = type
        self.valid_from = valid_from
        self.valid_to = valid_to
        self.max_total_uses = max_total_uses
        self.per_customer_limit = per_customer_limit
        self.stackable = stackable
        self.campaign_id = campaign_id
        if type in ["percent_off","fixed_off"]:
            self.value=value
        else:
            self.value={'x':value[0],'y':value[1]}
