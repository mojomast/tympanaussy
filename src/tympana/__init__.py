"""Tympana: educational ear-pressure travel equalization planning.

This package is not medical advice. It creates conservative, deterministic
travel-planning packets and route-away messages for pressure-change segments.
"""
from .models import (
    AgeGroup, CueType, Direction, EarContext, EqualizationCue, OutcomeLog,
    PressureSegment, RouteAway, SegmentType, TympanaPacket, RiskClass,
)
from .engine import build_packet, classify_risk, route_away_reasons, schedule_cues, analyze_patterns

__all__ = [
    "AgeGroup", "CueType", "Direction", "EarContext", "EqualizationCue",
    "OutcomeLog", "PressureSegment", "RouteAway", "SegmentType",
    "TympanaPacket", "RiskClass", "build_packet", "classify_risk",
    "route_away_reasons", "schedule_cues", "analyze_patterns",
]
