from loyalty.models import PointsLedger

def redeem_points(earn_entries, redemption_entries, points, today):
    
    #Sort earn entries by creation date (oldest first)
    earn_entries=sorted(earn_entries,
        key=lambda entry: entry.created_at )

    #Calculate remaining points in each earn entry
    remaining_balances={}
    for entry in earn_entries:
        if entry.expires_at is not None and entry.expires_at < today:
            remaining_balances[entry.entry_id]= 0
        else:
            remaining_balances[entry.entry_id]= entry.points
    
    #Account for previous redemptions using FIFO
    redemption_entries = sorted(redemption_entries,
        key=lambda entry: entry.created_at)
    for redemption in redemption_entries:
        remaining_to_consume = abs(redemption.points)
        for entry in earn_entries:

            if remaining_to_consume <= 0:
                break
            entry_id = entry.entry_id
            available = remaining_balances[entry_id]
            if available > 0:
                take = min(available, remaining_to_consume)
                remaining_balances[entry_id] -= take
                remaining_to_consume -= take

    #Calculate total available points
    available_points = sum(remaining_balances.values())
    #Check whether requested points are available
    if points>available_points:
        return {"success": False,"reason": "insufficient points"}

    #Allocate requested points using FIFO
    remaining= points
    allocations= []
    for entry in earn_entries:

        entry_id = entry.entry_id
        entry_available = remaining_balances[entry_id]
        if entry_available>0 and remaining>0:
            take = min(entry_available, remaining)

            allocations.append({"entry_id": entry_id,"points_used": take})
            remaining -= take

    #Return the redemption result
    redeemed_inr_value = points * 0.25
    return {
        "success": True,
        "allocations": allocations,
        "redeem_points": -points,
        "inr_value": redeemed_inr_value
    }