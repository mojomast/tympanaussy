from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import List, Optional


class SegmentType(str, Enum):
    FLIGHT_ASCENT = "flight_ascent"
    FLIGHT_DESCENT = "flight_descent"
    MOUNTAIN_CLIMB = "mountain_climb"
    MOUNTAIN_DESCENT = "mountain_descent"
    ELEVATOR = "elevator"
    CUSTOM = "custom"


class Direction(str, Enum):
    PRESSURE_DECREASING = "outside_pressure_decreasing"
    PRESSURE_INCREASING = "outside_pressure_increasing"
    MIXED_OR_UNKNOWN = "mixed_or_unknown"


class AgeGroup(str, Enum):
    ADULT = "adult"
    CHILD = "child"
    INFANT = "infant"
    MEDICALLY_FRAGILE = "medically_fragile"


class RiskClass(str, Enum):
    ROUTE_AWAY = "route_away"
    HIGH = "high"
    MODERATE = "moderate"
    ROUTINE = "routine"


class CueType(str, Enum):
    AWARENESS = "awareness"
    SWALLOW = "swallow"
    YAWN = "yawn"
    SIP = "sip"
    CHEW = "chew"
    GENTLE_MANEUVER = "gentle_maneuver"
    CHILD_FEED = "child_feed"
    STAY_AWAKE = "stay_awake"
    STOP_RULE = "stop_rule"


@dataclass(frozen=True)
class PressureSegment:
    segment_type: SegmentType
    start_at: datetime
    end_at: datetime
    peak_change_at: Optional[datetime] = None
    title: str = "pressure-change segment"
    altitude_or_depth_note: str = ""

    def __post_init__(self) -> None:
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        if self.peak_change_at is not None and not (self.start_at <= self.peak_change_at <= self.end_at):
            raise ValueError("peak_change_at must fall inside segment")

    @property
    def duration(self) -> timedelta:
        return self.end_at - self.start_at

    @property
    def direction(self) -> Direction:
        if self.segment_type in {SegmentType.FLIGHT_DESCENT, SegmentType.MOUNTAIN_DESCENT}:
            return Direction.PRESSURE_INCREASING
        if self.segment_type in {SegmentType.FLIGHT_ASCENT, SegmentType.MOUNTAIN_CLIMB}:
            return Direction.PRESSURE_DECREASING
        return Direction.MIXED_OR_UNKNOWN

    @property
    def is_descent_like(self) -> bool:
        return self.direction == Direction.PRESSURE_INCREASING


@dataclass(frozen=True)
class EarContext:
    age_group: AgeGroup = AgeGroup.ADULT
    prior_barotrauma: bool = False
    current_congestion: bool = False
    allergy_state: bool = False
    cold_state: bool = False
    sleep_planned: bool = False
    hydration_available: bool = True
    gum_or_candy_allowed: bool = True
    medication_question: bool = False
    severe_pain: bool = False
    persistent_symptoms: bool = False
    hearing_loss: bool = False
    drainage_or_bleeding: bool = False
    vertigo: bool = False
    fever_or_infection: bool = False
    recent_ear_surgery: bool = False
    eardrum_or_tubes_history: bool = False
    diving_context: bool = False
    clinician_restricted_travel: bool = False


@dataclass(frozen=True)
class RouteAway:
    code: str
    message: str
    urgency: str = "clinician_or_pharmacist"


@dataclass(frozen=True)
class EqualizationCue:
    cue_type: CueType
    scheduled_at: datetime
    instruction_text: str
    age_appropriate: bool = True
    gentle_warning: str = "Stop if painful; do not force pressure through severe pain."


@dataclass(frozen=True)
class TympanaPacket:
    segment: PressureSegment
    context: EarContext
    risk_class: RiskClass
    route_aways: List[RouteAway] = field(default_factory=list)
    cues: List[EqualizationCue] = field(default_factory=list)
    caregiver_plan: List[str] = field(default_factory=list)
    explanation: List[str] = field(default_factory=list)
    clinician_questions: List[str] = field(default_factory=list)

    @property
    def requires_route_away(self) -> bool:
        return self.risk_class == RiskClass.ROUTE_AWAY


@dataclass(frozen=True)
class OutcomeLog:
    segment_title: str
    fullness_score: int = 0
    pain_score: int = 0
    muffled_hearing: bool = False
    dizziness: bool = False
    drainage: bool = False
    persisted_hours: float = 0.0
    action_taken: str = "observed"
    congestion_present: bool = False
    slept_through_descent: bool = False

    def __post_init__(self) -> None:
        if not (0 <= self.fullness_score <= 10 and 0 <= self.pain_score <= 10):
            raise ValueError("fullness_score and pain_score must be 0..10")
        if self.persisted_hours < 0:
            raise ValueError("persisted_hours cannot be negative")
