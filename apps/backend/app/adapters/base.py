from dataclasses import dataclass


@dataclass
class AdapterResult:
    service: str
    source: str
    data: dict
    reason: str | None = None
    upstream_url: str | None = None
    upstream_status_code: int | None = None
