from datetime import datetime, timedelta, timezone
import json

import pytest

from tympana import (
    AgeGroup, CueType, EarContext, OutcomeLog, PressureSegment, RiskClass,
    SegmentType, analyze_patterns, build_packet, classify_risk, route_away_reasons, schedule_cues,
)
from tympana.cli import main, make_packet_from_args, build_parser
from tympana.render import render_json, render_markdown


def segment(kind=SegmentType.FLIGHT_DESCENT, minutes=45):
    start = datetime(2026, 5, 4, 12, 0, tzinfo=timezone.utc)
    return PressureSegment(kind, start, start + timedelta(minutes=minutes), title="landing")


def test_segment_direction_descent_pressure_increasing():
    assert segment().is_descent_like is True


def test_segment_direction_ascent_lower_priority():
    assert PressureSegment(SegmentType.FLIGHT_ASCENT, segment().start_at, segment().end_at).is_descent_like is False


def test_invalid_segment_times_raise():
    s = datetime.now(timezone.utc)
    with pytest.raises(ValueError):
        PressureSegment(SegmentType.CUSTOM, s, s)


def test_route_away_for_severe_pain():
    reasons = route_away_reasons(EarContext(severe_pain=True))
    assert reasons and reasons[0].code == "severe_pain"


def test_route_away_for_medication_question():
    assert any(r.code == "medication_question" for r in route_away_reasons(EarContext(medication_question=True)))


def test_route_away_for_diving_context():
    assert any(r.code == "diving_context" for r in route_away_reasons(EarContext(diving_context=True)))


def test_classify_route_away_overrides_scoring():
    assert classify_risk(segment(), EarContext(hearing_loss=True)) == RiskClass.ROUTE_AWAY


def test_classify_high_for_congested_prior_sleeping_descent():
    ctx = EarContext(current_congestion=True, prior_barotrauma=True, sleep_planned=True)
    assert classify_risk(segment(), ctx) == RiskClass.HIGH


def test_classify_routine_for_uncomplicated_ascent():
    assert classify_risk(segment(SegmentType.FLIGHT_ASCENT), EarContext()) == RiskClass.ROUTINE


def test_schedule_descent_sleep_adds_stay_awake():
    cues = schedule_cues(segment(), EarContext(sleep_planned=True))
    assert any(c.cue_type == CueType.STAY_AWAKE for c in cues)


def test_adult_cues_include_gentle_maneuver_warning():
    cues = schedule_cues(segment(), EarContext())
    maneuver = [c for c in cues if c.cue_type == CueType.GENTLE_MANEUVER][0]
    assert "stop" in maneuver.gentle_warning.lower() and "force" in maneuver.gentle_warning.lower()


def test_infant_cues_never_include_adult_maneuver():
    cues = schedule_cues(segment(), EarContext(age_group=AgeGroup.INFANT))
    assert any(c.cue_type == CueType.CHILD_FEED for c in cues)
    assert all(c.cue_type != CueType.GENTLE_MANEUVER for c in cues)


def test_child_cues_include_playful_sips():
    packet = build_packet(segment(), EarContext(age_group=AgeGroup.CHILD))
    assert any("playful" in item.lower() or "game" in item.lower() for item in packet.caregiver_plan)


def test_build_packet_route_away_has_no_cue_schedule():
    packet = build_packet(segment(), EarContext(drainage_or_bleeding=True))
    assert packet.requires_route_away is True
    assert packet.cues == []


def test_build_packet_congestion_adds_questions():
    packet = build_packet(segment(), EarContext(current_congestion=True))
    assert packet.clinician_questions
    assert "congestion" in packet.clinician_questions[0].lower()


def test_render_markdown_contains_educational_boundary():
    md = render_markdown(build_packet(segment(), EarContext()))
    assert "Educational only" in md
    assert "no diagnosis" in md


def test_render_json_valid_and_enum_values():
    data = json.loads(render_json(build_packet(segment(), EarContext())))
    assert data["risk_class"] in {"routine", "moderate", "high", "route_away"}
    assert data["segment"]["segment_type"] == "flight_descent"


def test_analyze_patterns_empty():
    assert "No outcome" in analyze_patterns([])[0]


def test_analyze_patterns_repeated_pain():
    logs = [OutcomeLog("a", pain_score=6), OutcomeLog("b", muffled_hearing=True, congestion_present=True)]
    insights = analyze_patterns(logs)
    assert any("2 logged" in i for i in insights)
    assert any("congestion" in i.lower() for i in insights)


def test_analyze_patterns_sleep_through_descent():
    insights = analyze_patterns([OutcomeLog("landing", fullness_score=5, slept_through_descent=True)])
    assert any("Sleep-through-descent" in i for i in insights)


def test_outcome_scores_must_be_bounded():
    with pytest.raises(ValueError):
        OutcomeLog("bad", pain_score=11)


def test_cli_parser_builds_packet_for_congested_child():
    args = build_parser().parse_args(["--age", "child", "--congested", "--prior"])
    packet = make_packet_from_args(args)
    assert packet.context.age_group == AgeGroup.CHILD
    assert packet.risk_class in {RiskClass.MODERATE, RiskClass.HIGH}


def test_cli_main_markdown_outputs_trip_card(capsys):
    assert main(["--title", "mountain pass", "--segment", "mountain_descent", "--minutes", "30"]) == 0
    out = capsys.readouterr().out
    assert "Tympana ear-pressure trip card" in out
    assert "mountain_descent" in out


def test_cli_main_json_route_away(capsys):
    assert main(["--severe-pain", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["risk_class"] == "route_away"
    assert data["route_aways"][0]["code"] == "severe_pain"


def test_all_cues_sorted_by_time():
    cues = schedule_cues(segment(), EarContext(age_group=AgeGroup.CHILD, sleep_planned=True))
    assert cues == sorted(cues, key=lambda c: c.scheduled_at)


def test_no_output_says_forcefully():
    packet = build_packet(segment(), EarContext())
    combined = render_markdown(packet).lower()
    assert "blow forcefully" not in combined
    assert "never use forceful blowing" in combined or "do not force" in combined
