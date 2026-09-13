"""Extracts structured numerical observations (blood pressure, glucose, etc.)
out of the free-text clinical notes and report summaries already on file.

This is regex-based, not an LLM call - deliberately. A trend chart is only as
trustworthy as the numbers behind it, and a fixed set of known clinical
patterns is far more reliable here than asking a model to "find the numbers,"
which could misread or invent one. If a note doesn't match a known pattern,
that reading simply isn't extracted - it is never guessed.

Per the project's AI-safety rules: this module only reports what a metric's
readings *are* and how they moved. It never diagnoses a condition from a
trend (e.g. never says "this indicates diabetes") - the wording is always in
terms of the numbers themselves.
"""

import re
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.services.timeline import raw_events


@dataclass
class Observation:
    value: float
    value2: float | None  # for blood pressure's diastolic reading
    date: str
    hospital: str
    source: str  # "hospital" | "report"
    timelineEventId: str | None


@dataclass
class MetricSeries:
    metric: str
    label: str
    unit: str
    points: list[Observation]
    trendNote: str | None  # e.g. "3 available readings show an upward trend." Never a diagnosis.


# Each pattern captures one (or two, for blood pressure) numeric groups from
# free text. Patterns are intentionally narrow and literal - a metric is only
# ever reported if the text unambiguously names it.
_METRIC_DEFINITIONS: list[tuple[str, str, str, re.Pattern]] = [
    (
        "blood_pressure",
        "Blood Pressure",
        "mmHg",
        re.compile(r"blood pressure[:\s]*?(\d{2,3})\s*/\s*(\d{2,3})", re.IGNORECASE),
    ),
    (
        "glucose",
        "Blood Glucose",
        "mg/dL",
        re.compile(r"(?:fasting|postprandial|random)?\s*(?:blood )?glucose[:\s]*?(\d{2,3}(?:\.\d+)?)", re.IGNORECASE),
    ),
    ("hba1c", "HbA1c", "%", re.compile(r"hba1c[:\s]*?(\d{1,2}(?:\.\d+)?)\s*%", re.IGNORECASE)),
    (
        "cholesterol",
        "Total Cholesterol",
        "mg/dL",
        re.compile(r"total cholesterol[:\s]*?(\d{2,3}(?:\.\d+)?)", re.IGNORECASE),
    ),
    ("weight", "Weight", "kg", re.compile(r"weight[:\s]*?(\d{2,3}(?:\.\d+)?)\s*kg", re.IGNORECASE)),
    ("heart_rate", "Heart Rate", "bpm", re.compile(r"heart rate[:\s]*?(\d{2,3})\s*(?:bpm)?", re.IGNORECASE)),
]


def _trend_note(metric_key: str, points: list[Observation]) -> str | None:
    """Purely descriptive, never diagnostic - reports the direction of the
    numbers, not what it might mean clinically."""
    if len(points) < 2:
        return None
    first, last = points[0].value, points[-1].value
    if last > first:
        direction = "an upward trend"
    elif last < first:
        direction = "a downward trend"
    else:
        return f"{len(points)} available readings show no change."
    return f"{len(points)} available readings show {direction}."


# Maps a structured lab value's exact `name` (see extraction.py's
# EXTRACTION_PROMPT) to the metric key it belongs to. Several lab names can
# feed the same "glucose" series - the chart shows a value over time, not
# which glucose test produced it.
_LAB_NAME_TO_METRIC_KEY = {
    "Blood Pressure": "blood_pressure",
    "Fasting Glucose": "glucose",
    "Postprandial Glucose": "glucose",
    "Random Glucose": "glucose",
    "HbA1c": "hba1c",
    "Total Cholesterol": "cholesterol",
    "Weight": "weight",
    "Heart Rate": "heart_rate",
}


def extract_trend_series(patient_id: int, db: Session, requesting_hospital_id: int | None = None) -> list[MetricSeries]:
    events = raw_events(patient_id, db, requesting_hospital_id)
    return extract_trend_series_from_events(events)


def extract_trend_series_from_events(events: list) -> list[MetricSeries]:
    series_map: dict[str, list[Observation]] = {key: [] for key, _, _, _ in _METRIC_DEFINITIONS}

    for e in events:
        if e.lab_values:
            # AI-extracted reports carry structured values - use them directly
            # rather than regex-scanning the narrative summary text, which
            # rarely restates a number in the exact "Label: 123" form the
            # patterns below expect.
            for lab in e.lab_values:
                key = _LAB_NAME_TO_METRIC_KEY.get(lab.get("name"))
                if key is None:
                    continue
                series_map[key].append(
                    Observation(
                        value=lab["value"],
                        value2=lab.get("value2"),
                        date=e.visit_date.isoformat(),
                        hospital=e.hospital,
                        source=e.source,
                        timelineEventId=e.id,
                    )
                )
            continue

        text = " ".join(filter(None, [e.details])) or ""
        if not text:
            continue
        for key, _, _, pattern in _METRIC_DEFINITIONS:
            match = pattern.search(text)
            if not match:
                continue
            groups = match.groups()
            try:
                value = float(groups[0])
                value2 = float(groups[1]) if len(groups) > 1 and groups[1] is not None else None
            except (ValueError, IndexError):
                continue
            series_map[key].append(
                Observation(
                    value=value,
                    value2=value2,
                    date=e.visit_date.isoformat(),
                    hospital=e.hospital,
                    source=e.source,
                    timelineEventId=e.id,
                )
            )

    result = []
    for key, label, unit, _ in _METRIC_DEFINITIONS:
        points = sorted(series_map[key], key=lambda o: o.date)
        if not points:
            continue
        result.append(MetricSeries(metric=key, label=label, unit=unit, points=points, trendNote=_trend_note(key, points)))
    return result


def serialize_trend_series(series: list[MetricSeries]):
    from app.schemas import MetricSeriesOut, TrendPointOut

    return [
        MetricSeriesOut(
            metric=s.metric,
            label=s.label,
            unit=s.unit,
            trendNote=s.trendNote,
            points=[
                TrendPointOut(
                    value=p.value, value2=p.value2, date=p.date, hospital=p.hospital, source=p.source, timelineEventId=p.timelineEventId
                )
                for p in s.points
            ],
        )
        for s in series
    ]
