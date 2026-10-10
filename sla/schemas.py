from dataclasses import dataclass


@dataclass(frozen=True)
class SlaResult:
    from_system: str
    to_system: str
    elapsed_seconds: int
    sla_seconds: int
    breached: bool
