from datetime import date, datetime, timedelta
from loyalty.models import PointsLedger
from loyalty.domain.expiry import calculate_expired_entries

def test_expire_day_366():
    today = date.today()
    day_0 =today-timedelta(days=366)
    earn_entries = [PointsLedger(entry_id="E001",member_id="M001",entry_type="earn",
            points=100,source_ref="T001",
            created_at=datetime.combine(day_0, datetime.min.time()),
            expires_at=day_0 + timedelta(days=365))
    ]

    result=calculate_expired_entries(earn_entries=earn_entries,redemption_entries=[])
    assert len(result) == 1
    assert result[0].entry_type == "expire"
    assert result[0].points == -100
    assert result[0].member_id == "M001"