from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from .engine import build_packet
from .models import AgeGroup, EarContext, PressureSegment, SegmentType
from .render import render_json, render_markdown


def _parse_segment(value: str) -> SegmentType:
    try:
        return SegmentType(value)
    except ValueError as exc:
        choices = ", ".join(s.value for s in SegmentType)
        raise argparse.ArgumentTypeError(f"unknown segment type {value!r}; choose one of {choices}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create educational ear-pressure equalization trip cards.")
    parser.add_argument("--segment", type=_parse_segment, default=SegmentType.FLIGHT_DESCENT)
    parser.add_argument("--title", default="flight landing")
    parser.add_argument("--minutes", type=int, default=45)
    parser.add_argument("--age", choices=[a.value for a in AgeGroup], default=AgeGroup.ADULT.value)
    parser.add_argument("--congested", action="store_true")
    parser.add_argument("--allergy", action="store_true")
    parser.add_argument("--cold", action="store_true")
    parser.add_argument("--prior", action="store_true", help="prior painful airplane-ear/barotrauma episodes")
    parser.add_argument("--sleep-planned", action="store_true")
    parser.add_argument("--medication-question", action="store_true")
    parser.add_argument("--severe-pain", action="store_true")
    parser.add_argument("--hearing-loss", action="store_true")
    parser.add_argument("--vertigo", action="store_true")
    parser.add_argument("--drainage", action="store_true")
    parser.add_argument("--diving", action="store_true")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    return parser


def make_packet_from_args(args: argparse.Namespace):
    start = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    end = start + timedelta(minutes=max(args.minutes, 5))
    segment = PressureSegment(args.segment, start, end, title=args.title)
    context = EarContext(
        age_group=AgeGroup(args.age),
        prior_barotrauma=args.prior,
        current_congestion=args.congested,
        allergy_state=args.allergy,
        cold_state=args.cold,
        sleep_planned=args.sleep_planned,
        medication_question=args.medication_question,
        severe_pain=args.severe_pain,
        hearing_loss=args.hearing_loss,
        vertigo=args.vertigo,
        drainage_or_bleeding=args.drainage,
        diving_context=args.diving,
    )
    return build_packet(segment, context)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    packet = make_packet_from_args(args)
    print(render_json(packet) if args.format == "json" else render_markdown(packet), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
