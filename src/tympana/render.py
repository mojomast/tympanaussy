from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from typing import Any

from .models import TympanaPacket


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, datetime):
        return obj.isoformat()
    if is_dataclass(obj):
        return {k: _jsonable(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    return obj


def packet_to_dict(packet: TympanaPacket) -> dict[str, Any]:
    return _jsonable(packet)


def render_json(packet: TympanaPacket) -> str:
    return json.dumps(packet_to_dict(packet), indent=2, sort_keys=True)


def render_markdown(packet: TympanaPacket) -> str:
    lines = [
        f"# Tympana ear-pressure trip card: {packet.segment.title}",
        "",
        f"Risk class: **{packet.risk_class.value}**",
        f"Segment: {packet.segment.segment_type.value} ({packet.segment.direction.value})",
        "",
        "## Vent model",
    ]
    for item in packet.explanation:
        lines.append(f"- {item}")
    if packet.route_aways:
        lines += ["", "## Route-away boundaries"]
        for r in packet.route_aways:
            lines.append(f"- **{r.code}** ({r.urgency}): {r.message}")
    if packet.clinician_questions:
        lines += ["", "## Questions for clinician/pharmacist"]
        for q in packet.clinician_questions:
            lines.append(f"- {q}")
    if packet.cues:
        lines += ["", "## Equalization cue schedule"]
        for cue in packet.cues:
            when = cue.scheduled_at.strftime("%Y-%m-%d %H:%M")
            lines.append(f"- **{when}** — {cue.cue_type.value}: {cue.instruction_text}")
            lines.append(f"  - {cue.gentle_warning}")
    if packet.caregiver_plan:
        lines += ["", "## Caregiver plan"]
        for item in packet.caregiver_plan:
            lines.append(f"- {item}")
    lines += ["", "_Educational only: no diagnosis, drug recommendation, flight/diving clearance, or emergency triage._"]
    return "\n".join(lines) + "\n"
