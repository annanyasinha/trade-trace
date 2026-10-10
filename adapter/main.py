import argparse

from adapter.csv_parser import read_events


def main() -> None:
    parser = argparse.ArgumentParser(description="Import a Trade Trace CSV file")
    parser.add_argument("path")
    args = parser.parse_args()
    events = list(read_events(args.path))
    print(f"Rows read: {len(events)}")


if __name__ == "__main__":
    main()
