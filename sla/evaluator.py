from datetime import datetime

from sla.rules import SLA_SECONDS
from sla.schemas import SlaResult


def evaluate_hop(
    from_system: str,
    to_system: str,
    started_at: datetime,
    completed_at: datetime,
) -> SlaResult:
    limit = SLA_SECONDS[(from_system, to_system)]
    elapsed = int((completed_at - started_at).total_seconds())
    return SlaResult(
        from_system=from_system,
        to_system=to_system,
        elapsed_seconds=elapsed,
        sla_seconds=limit,
        breached=elapsed > limit,
    )
