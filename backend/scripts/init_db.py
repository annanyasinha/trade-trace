from backend.app import models  # noqa: F401
from backend.app.database import Base, engine


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Initialized backend/trade_trace.db")


if __name__ == "__main__":
    main()
