from adapter.csv_parser import read_events


def test_reads_booking_rows() -> None:
    rows = list(read_events("data/events/booking.csv"))
    assert len(rows) == 1000
    assert rows[0]["sourceSystem"] == "BOOKING"
