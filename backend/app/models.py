"""Data model shared by the generator, rules and API.

Anything that can produce a `ClassData` (the synthetic generator today, a Canvas
gradebook adapter later) can feed the rules module unchanged.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Literal

AttendanceStatus = Literal["present", "absent", "tardy"]
Subject = Literal["math", "reading"]


@dataclass(frozen=True)
class ClassInfo:
    id: str
    name: str
    grade: int
    teacher_name: str
    subjects: list[str] = field(default_factory=lambda: ["math", "reading"])


@dataclass(frozen=True)
class Scholar:
    id: str
    class_id: str
    first_name: str
    last_initial: str

    @property
    def display_name(self) -> str:
        return f"{self.first_name} {self.last_initial}."


@dataclass(frozen=True)
class Standard:
    code: str
    subject: str
    description: str
    short_name: str


@dataclass(frozen=True)
class Assessment:
    id: str
    scholar_id: str
    standard_code: str
    date: date
    score_pct: int


@dataclass(frozen=True)
class Attendance:
    scholar_id: str
    date: date
    status: AttendanceStatus


@dataclass(frozen=True)
class Homework:
    scholar_id: str
    date: date
    subject: str
    completed: bool


@dataclass
class ClassData:
    klass: ClassInfo
    scholars: list[Scholar]
    standards: list[Standard]
    assessments: list[Assessment]
    attendance: list[Attendance]
    homework: list[Homework]
    as_of: date
    scenario: str = ""

    # ---- serialization -------------------------------------------------
    def to_json(self) -> dict:
        return {
            "scenario": self.scenario,
            "as_of": self.as_of.isoformat(),
            "class": asdict(self.klass),
            "scholars": [asdict(s) for s in self.scholars],
            "standards": [asdict(s) for s in self.standards],
            # Compact row form keeps the generated files small.
            "assessments": [
                [a.id, a.scholar_id, a.standard_code, a.date.isoformat(), a.score_pct]
                for a in self.assessments
            ],
            "attendance": [[r.scholar_id, r.date.isoformat(), r.status] for r in self.attendance],
            "homework": [
                [h.scholar_id, h.date.isoformat(), h.subject, int(h.completed)] for h in self.homework
            ],
        }

    @classmethod
    def from_json(cls, raw: dict) -> "ClassData":
        d = date.fromisoformat
        return cls(
            scenario=raw.get("scenario", ""),
            as_of=d(raw["as_of"]),
            klass=ClassInfo(**raw["class"]),
            scholars=[Scholar(**s) for s in raw["scholars"]],
            standards=[Standard(**s) for s in raw["standards"]],
            assessments=[Assessment(i, s, c, d(dt), int(p)) for i, s, c, dt, p in raw["assessments"]],
            attendance=[Attendance(s, d(dt), st) for s, dt, st in raw["attendance"]],
            homework=[Homework(s, d(dt), sub, bool(c)) for s, dt, sub, c in raw["homework"]],
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_json(), separators=(",", ":")))

    @classmethod
    def load(cls, path: Path) -> "ClassData":
        return cls.from_json(json.loads(path.read_text()))
