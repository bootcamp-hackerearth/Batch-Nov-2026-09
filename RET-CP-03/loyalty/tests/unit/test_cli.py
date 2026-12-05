import pytest
from datetime import date
import loyalty.main as cli
from loyalty.domain.redeem import redeem_points, Rule2Exception

@pytest.fixture
def setup_cli():
    cli.members = []
    cli.points_ledger = []
    cli.ledger_count = 100
    return cli

@pytest.mark.parametrize("choice", ["1", "2", "3", "4"])
def test_invalid_member(setup_cli, monkeypatch, capsys, choice):
    inputs = iter([choice, "M999", "5"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    setup_cli.main()
    assert "Member not found." in capsys.readouterr().out

def test_minimum_redemption_exception():
    with pytest.raises(Rule2Exception):
        redeem_points([], [], 100, date.today())
