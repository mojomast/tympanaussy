# Tympana

Tympana is an educational Python library for creating conservative ear-pressure travel packets. It translates Eustachian-tube pressure-equalization basics into deterministic trip cards for flights, mountain drives, elevators, and other everyday pressure-change segments.

**Tympana is not medical advice, diagnosis, medication guidance, flight clearance, diving guidance, or emergency triage.** It routes away for severe or persistent symptoms, drainage/bleeding, significant hearing loss, vertigo, infection concerns, recent ear surgery, eardrum/tubes history, medication questions, clinician restrictions, and diving contexts.

## Install

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

## Library usage

```python
from datetime import datetime, timedelta, timezone
from tympana import PressureSegment, SegmentType, EarContext, build_packet
from tympana.render import render_markdown

start = datetime.now(timezone.utc)
segment = PressureSegment(SegmentType.FLIGHT_DESCENT, start, start + timedelta(minutes=45), title="flight landing")
context = EarContext(current_congestion=True, prior_barotrauma=True, sleep_planned=True)
packet = build_packet(segment, context)
print(render_markdown(packet))
```

## CLI smoke usage

```bash
tympana --segment flight_descent --title "flight landing" --congested --prior --sleep-planned
tympana --severe-pain --format json
python -m tympana --age child --segment mountain_descent
```

## What the packet includes

- Segment risk class: routine, moderate, high, or route-away
- Vent-model explanation for the Eustachian tube and tympanic membrane pressure gradient
- Equalization cue schedule: swallow, yawn, sip, chew, gentle maneuver warning, stay-awake reminders
- Child/infant caregiver plan using sips, bottle/nursing/pacifier prompts instead of adult maneuvers
- Congestion/allergy/cold caution and clinician/pharmacist question language
- Symptom stop rules and post-trip pattern insights

## Design principles

1. Deterministic rules only — no LLM, cloud, airline API, wearable, microphone, or camera.
2. Conservative language — never push through severe pain, never recommend drugs, never clear flights/dives.
3. Child mode is separate — caregivers get swallow/feed cues, not adult pressure techniques.
4. Route-away first — severe symptoms and medical contexts stop optimization.

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -e . pytest
.venv/bin/pytest tests/ -q
PYTHONPATH=src python3 -m tympana --help
```

## Repository

Built via the automated spec tournament from `~/specs/207-tympana-eustachian-tube-ear-pressure-travel-equalization.md`.
