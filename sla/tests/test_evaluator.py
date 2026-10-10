from datetime import UTC, datetime, timedelta

from sla.evaluator import evaluate_hop


def test_booking_to_settlement_breach() -> None:
    start = datetime(2026, 10, 12, 14, 0, tzinfo=UTC)
    result = evaluate_hop("BOOKING", "SETTLEMENT", start, start + timedelta(seconds=31))
    assert result.breached is True
