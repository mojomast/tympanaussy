from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from typing import Iterable, List

from .models import (
    AgeGroup, CueType, EarContext, EqualizationCue, OutcomeLog, PressureSegment,
    RiskClass, RouteAway, SegmentType, TympanaPacket,
)


def route_away_reasons(context: EarContext) -> List[RouteAway]:
    reasons: List[RouteAway] = []
    mapping = [
        (context.severe_pain, "severe_pain", "Severe ear pain is outside routine equalization planning; seek medical guidance."),
        (context.persistent_symptoms, "persistent_symptoms", "Symptoms that persist after the segment need clinician guidance rather than more maneuvers."),
        (context.hearing_loss, "hearing_loss", "Sudden or significant hearing loss is a route-away symptom."),
        (context.drainage_or_bleeding, "drainage_bleeding", "Drainage or bleeding from the ear needs medical assessment."),
        (context.vertigo, "vertigo", "Intense dizziness or vertigo is not an optimization target; seek care."),
        (context.fever_or_infection, "infection", "Fever or suspected ear infection changes travel risk and should be discussed with a clinician."),
        (context.recent_ear_surgery, "recent_surgery", "Recent ear surgery requires individualized clinician instructions."),
        (context.eardrum_or_tubes_history, "eardrum_tubes_history", "Eardrum perforation or tube history needs individualized advice."),
        (context.diving_context, "diving_context", "Scuba or freediving decisions belong to formal dive-medicine/diving instruction, not this travel packet."),
        (context.clinician_restricted_travel, "clinician_restriction", "Follow existing clinician restrictions instead of using a generic travel packet."),
    ]
    for flag, code, message in mapping:
        if flag:
            urgency = "urgent_medical" if code in {"hearing_loss", "drainage_bleeding", "vertigo", "severe_pain"} else "clinician"
            reasons.append(RouteAway(code, message, urgency))
    if context.medication_question:
        reasons.append(RouteAway("medication_question", "Medication/decongestant questions require a clinician or pharmacist, especially with pregnancy, blood-pressure, heart, thyroid, interaction, or uncertainty concerns.", "pharmacist_or_clinician"))
    if context.age_group == AgeGroup.MEDICALLY_FRAGILE:
        reasons.append(RouteAway("medically_fragile", "Medically fragile travelers need individualized guidance before relying on a generic packet.", "clinician"))
    return reasons


def classify_risk(segment: PressureSegment, context: EarContext) -> RiskClass:
    if route_away_reasons(context):
        return RiskClass.ROUTE_AWAY
    score = 0
    if segment.is_descent_like:
        score += 2
    if segment.segment_type == SegmentType.ELEVATOR:
        score += 1
    if context.prior_barotrauma:
        score += 2
    if context.current_congestion or context.allergy_state or context.cold_state:
        score += 2
    if context.sleep_planned and segment.is_descent_like:
        score += 2
    if context.age_group in {AgeGroup.CHILD, AgeGroup.INFANT}:
        score += 1
    if not context.hydration_available:
        score += 1
    if score >= 5:
        return RiskClass.HIGH
    if score >= 2:
        return RiskClass.MODERATE
    return RiskClass.ROUTINE


def _at(segment: PressureSegment, fraction: float) -> datetime:
    return segment.start_at + segment.duration * fraction


def schedule_cues(segment: PressureSegment, context: EarContext) -> List[EqualizationCue]:
    cues: List[EqualizationCue] = []
    gentle = "Gentle only: stop if painful, never use forceful blowing, and route away for severe symptoms."
    cues.append(EqualizationCue(CueType.AWARENESS, segment.start_at, f"Notice this {segment.title}: Eustachian tubes open with swallowing, yawning, sipping, or chewing to help the middle ear track outside pressure.", True, gentle))
    if segment.is_descent_like and context.sleep_planned:
        cues.append(EqualizationCue(CueType.STAY_AWAKE, max(segment.start_at, _at(segment, 0.15)), "Plan to stay awake through the pressure-increase window; sleeping through descent can miss equalization cues.", True, gentle))
    if context.age_group == AgeGroup.INFANT:
        cues.extend([
            EqualizationCue(CueType.CHILD_FEED, _at(segment, 0.2), "Offer bottle, nursing, pacifier, or tiny sips when age-appropriate so swallowing happens naturally.", True, gentle),
            EqualizationCue(CueType.CHILD_FEED, _at(segment, 0.65), "Repeat calm sip/feed/pacifier cues during the strongest pressure-change window; do not instruct adult maneuvers.", True, gentle),
        ])
    elif context.age_group == AgeGroup.CHILD:
        cues.extend([
            EqualizationCue(CueType.SIP, _at(segment, 0.2), "Use water sips or a snack to trigger swallowing; make it a game rather than a command.", True, gentle),
            EqualizationCue(CueType.YAWN, _at(segment, 0.55), "Try exaggerated gentle yawns or swallow prompts; avoid forceful nose blowing.", True, gentle),
        ])
        if context.gum_or_candy_allowed:
            cues.append(EqualizationCue(CueType.CHEW, _at(segment, 0.75), "Chew gum or age-safe candy only if normally allowed and safe for the child.", True, gentle))
    else:
        cues.extend([
            EqualizationCue(CueType.SWALLOW, _at(segment, 0.2), "Start repeated swallowing or sipping before pressure fullness builds.", True, gentle),
            EqualizationCue(CueType.YAWN, _at(segment, 0.45), "Use gentle yawning or jaw movement to encourage the Eustachian tube to open.", True, gentle),
        ])
        if context.gum_or_candy_allowed:
            cues.append(EqualizationCue(CueType.CHEW, _at(segment, 0.65), "Chew gum or suck hard candy if safe for you; the goal is repeated swallowing.", True, gentle))
        cues.append(EqualizationCue(CueType.GENTLE_MANEUVER, _at(segment, 0.8), "If you already know a clinician-approved gentle nose-pinched equalization technique, keep it gentle and stop immediately if painful.", True, gentle))
    cues.append(EqualizationCue(CueType.STOP_RULE, segment.end_at, "After the segment, do not keep trying to force equalization if pain, muffled hearing, vertigo, drainage, or symptoms persist.", True, gentle))
    return sorted(cues, key=lambda c: c.scheduled_at)


def caregiver_plan(segment: PressureSegment, context: EarContext) -> List[str]:
    if context.age_group == AgeGroup.INFANT:
        return [
            "Use bottle, nursing, pacifier, or small sips around takeoff/descent windows when safe and normal for the infant.",
            "Do not ask an infant to pop ears or perform adult maneuvers.",
            "Route away for fever, persistent distress, drainage, significant hearing concern, or clinician-specific restrictions.",
        ]
    if context.age_group == AgeGroup.CHILD:
        return [
            "Use playful swallow/yawn/sip prompts and avoid pressure or blame.",
            "Age-safe gum or candy can be a swallow cue only if normally allowed.",
            "Teach 'stop if it hurts' rather than 'try harder'.",
        ]
    return []


def clinician_questions(context: EarContext) -> List[str]:
    questions: List[str] = []
    if context.current_congestion or context.allergy_state or context.cold_state:
        questions.append("Given my congestion/allergy/cold symptoms, is travel timing or an evaluation recommended before pressure changes?")
    if context.medication_question:
        questions.append("Are any decongestant or other medication options safe for me considering my health conditions, pregnancy status, blood pressure/heart/thyroid history, and interacting medicines?")
    if context.prior_barotrauma:
        questions.append("Because I repeatedly get painful airplane ear, should I be evaluated for Eustachian-tube or middle-ear issues before future travel?")
    return questions


def build_packet(segment: PressureSegment, context: EarContext) -> TympanaPacket:
    route_aways = route_away_reasons(context)
    risk = classify_risk(segment, context)
    explanation = [
        "The Eustachian tube is the vent between the middle ear and the nose/throat; swallowing, yawning, sipping, or chewing can open it briefly.",
        "Descent-like segments get extra reminders because outside pressure increases and missed equalization can produce fullness or pain.",
        "This packet is educational planning, not diagnosis, medication advice, flight clearance, or diving guidance.",
    ]
    if context.current_congestion or context.allergy_state or context.cold_state:
        explanation.append("Congestion/allergy/cold context can make the vent harder to open; Tympana adds caution and clinician/pharmacist question language.")
    cues: List[EqualizationCue] = [] if route_aways and risk == RiskClass.ROUTE_AWAY else schedule_cues(segment, context)
    return TympanaPacket(segment, context, risk, route_aways, cues, caregiver_plan(segment, context), explanation, clinician_questions(context))


def analyze_patterns(outcomes: Iterable[OutcomeLog]) -> List[str]:
    logs = list(outcomes)
    insights: List[str] = []
    if not logs:
        return ["No outcome logs yet; record fullness, pain, sleep, congestion, and actions after each pressure segment."]
    painful = [o for o in logs if o.pain_score >= 5 or o.muffled_hearing or o.dizziness or o.drainage or o.persisted_hours >= 12]
    if len(painful) >= 2:
        insights.append(f"{len(painful)} logged segments had pain >=5, muffling, dizziness, drainage, or long persistence; ask a clinician about repeated pressure-change symptoms.")
    congested_pain = [o for o in painful if o.congestion_present]
    if len(congested_pain) >= 1:
        insights.append("At least one difficult segment overlapped congestion/allergy/cold context; prepare clinician/pharmacist questions before future travel.")
    slept = [o for o in logs if o.slept_through_descent and (o.fullness_score >= 4 or o.pain_score >= 4)]
    if slept:
        insights.append("Sleep-through-descent appears in a symptomatic log; schedule stay-awake prompts for future landings or descents.")
    actions = Counter(o.action_taken for o in logs)
    if actions.get("sought_advice", 0):
        insights.append("You logged seeking advice; keep future packets conservative and follow individualized guidance.")
    return insights or ["No repeating risk pattern is visible yet; continue logging mild/fullness outcomes after pressure-change travel."]
