"""Command results shared by the daemon client and the PyStata engine."""

import json
from dataclasses import asdict, dataclass, field


@dataclass
class Result:
    """Outcome of a Stata command execution."""
    success: bool
    output: str
    error: str
    execution_time: float
    return_code: int = 0
    extra: dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)
