from dataclasses import dataclass


@dataclass
class AdapterResult:
    source: str
    data: dict
    reason: str | None = None
