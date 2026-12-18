"""Synthetic data generator with planted, known patterns.

    python data/generate_data.py --seed 7 --scenario fractions_slide
    python data/generate_data.py --all            # every scenario in scenarios.yaml

All names are fake (Faker). No real student data is ever used.
"""

from __future__ import annotations

import argparse
import random
import sys
import zlib
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from typing import Any

import yaml
from faker import Faker

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.models import (  # noqa: E402
    Assessment,
    Attendance,
    ClassData,
    ClassInfo,
    Homework,
    Scholar,
    Standard,
)

SCENARIOS_FILE = BACKEND / "data" / "scenarios.yaml"
OUT_DIR = BACKEND / "data" / "generated"

N_SCHOLARS = 28
N_WEEKS = 10
LAST_FRIDAY = date(2026, 12, 11)  # "today" for the demo: the end of week 9
DEFAULT_SEED = 7

BASE_MASTERY = 86.0
BASE_ATTENDANCE = 0.98
BASE_HOMEWORK = 0.92
TARDY_RATE = 0.03

# Common Core-style placeholder codes. Swap in Success Academy's codes if known.
STANDARDS: list[Standard] = [
    Standard("4.NF.B.3", "math", "Add and subtract fractions with like denominators", "Fractions"),
    Standard("4.NBT.B.5", "math", "Multiply multi-digit whole numbers", "Multiplication"),
    Standard("4.OA.A.3", "math", "Solve multistep word problems", "Word problems"),
    Standard("4.MD.A.2", "math", "Solve measurement word problems", "Measurement"),
    Standard("RL.4.1", "reading", "Draw inferences from literary text", "Inference (stories)"),
    Standard("RI.4.1", "reading", "Draw inferences from informational text", "Inference (nonfiction)"),
    Standard("RL.4.2", "reading", "Determine the theme of a story", "Theme"),
    Standard("RI.4.4", "reading", "Determine the meaning of academic words", "Vocabulary"),
]


def load_scenarios(path: Path = SCENARIOS_FILE) -> dict[str, Any]:
    return yaml.safe_load(path.read_text())["scenarios"]


def week_days(week: int) -> list[date]:
    """School days (Mon-Fri) of week `week` (0..9, 9 = most recent)."""
    friday = LAST_FRIDAY - timedelta(weeks=N_WEEKS - 1 - week)
    monday = friday - timedelta(days=4)
    return [monday + timedelta(days=i) for i in range(5)]


def make_scholars(fake: Faker) -> list[Scholar]:
    seen: set[str] = set()
    scholars: list[Scholar] = []
    while len(scholars) < N_SCHOLARS:
        first, last = fake.first_name(), fake.last_name()
        name = f"{first} {last[0]}"
        if name in seen:
            continue
        seen.add(name)
        scholars.append(Scholar(f"S{len(scholars) + 1:02d}", "4B", first, last[0]))
    return scholars


def target_mean(spec: dict | None, week: int, rng: random.Random) -> float:
    if spec is None:
        return BASE_MASTERY + rng.gauss(0, 1.2)
    if "level" in spec:
        return float(spec["level"]) + rng.gauss(0, 0.8)
    weeks = {int(k): v for k, v in spec["weeks"].items()}
    if week in weeks:
        return float(weeks[week])
    return BASE_MASTERY + rng.gauss(0, 1.2)


def recenter(raw: list[float], goal: float) -> list[int]:
    """Shift scores so the class mean lands on `goal`, respecting the 0-100 range."""
    scores = raw
    for _ in range(4):
        shift = goal - mean(scores)
        scores = [min(100.0, max(0.0, s + shift)) for s in scores]
    return [round(s) for s in scores]


def pick_cluster(effects: dict, scholars: list[Scholar], rng: random.Random) -> dict[str, list[date]]:
    """Scholars in an absence cluster -> the days they miss."""
    spec = effects.get("absence_cluster")
    if not spec:
        return {}
    chosen = rng.sample(scholars, spec["scholars"])
    days = [d for w in spec["weeks"] for d in week_days(w)]
    return {
        s.id: sorted(rng.sample(days, rng.randint(spec["days_min"], spec["days_max"])))
        for s in chosen
    }


def gen_assessments(
    effects: dict, scholars: list[Scholar], cluster: dict[str, list[date]], rng: random.Random
) -> list[Assessment]:
    ability = {s.id: rng.gauss(0, 7) for s in scholars}
    skill = {(s.id, st.code): rng.gauss(0, 3) for s in scholars for st in STANDARDS}
    overrides = effects.get("standards", {})
    drop_spec = effects.get("absence_cluster") or {}
    drop_weeks = set(drop_spec.get("weeks", []))
    rows: list[Assessment] = []
    for st in STANDARDS:
        for week in range(N_WEEKS):
            goal = target_mean(overrides.get(st.code), week, rng)
            raw = []
            for s in scholars:
                score = goal + ability[s.id] + skill[(s.id, st.code)] + rng.gauss(0, 5)
                if s.id in cluster and week in drop_weeks:
                    score -= drop_spec.get("score_drop", 0)
                raw.append(score)
            quiz_day = week_days(week)[4]
            for s, pct in zip(scholars, recenter(raw, goal)):
                rows.append(Assessment(f"A{len(rows) + 1:05d}", s.id, st.code, quiz_day, pct))
    return rows


def attendance_rate(effects: dict, week: int) -> float:
    spec = effects.get("attendance")
    if spec and week >= spec["from_week"]:
        return float(spec["rate"])
    return BASE_ATTENDANCE


def gen_attendance(
    effects: dict, scholars: list[Scholar], cluster: dict[str, list[date]], rng: random.Random
) -> list[Attendance]:
    max_per_block = 2  # baseline absences never create a chronic-absence flag on their own
    rows: list[Attendance] = []
    for block_start in range(0, N_WEEKS, 2):
        block_counts = {s.id: 0 for s in scholars}
        for week in (block_start, block_start + 1):
            days = week_days(week)
            total = round((1 - attendance_rate(effects, week)) * N_SCHOLARS * len(days))
            per_day = [0] * len(days)
            for _ in range(total):
                per_day[rng.randrange(len(days))] += 1
            for day, n_absent in zip(days, per_day):
                eligible = [
                    s.id for s in scholars
                    if s.id not in cluster and block_counts[s.id] < max_per_block
                ]
                absent = set(rng.sample(eligible, min(n_absent, len(eligible))))
                absent |= {sid for sid, missed in cluster.items() if day in missed}
                for s in scholars:
                    if s.id in absent:
                        status = "absent"
                        block_counts[s.id] += 1
                    elif rng.random() < TARDY_RATE:
                        status = "tardy"
                    else:
                        status = "present"
                    rows.append(Attendance(s.id, day, status))
    return rows


def homework_rate(effects: dict, week: int, weekday: int) -> float:
    rate = BASE_HOMEWORK
    spec = effects.get("homework")
    if spec and week >= spec["from_week"]:
        rate = float(spec["rate"])
    wd = effects.get("homework_weekday")
    if wd and week >= wd["from_week"] and weekday == wd["weekday"]:
        rate = float(wd["rate"])
    return rate


def gen_homework(
    effects: dict, scholars: list[Scholar], attendance: list[Attendance], rng: random.Random
) -> list[Homework]:
    absent = {(a.scholar_id, a.date) for a in attendance if a.status == "absent"}
    rows: list[Homework] = []
    for week in range(N_WEEKS):
        for weekday, day in enumerate(week_days(week)):
            n_done = round(homework_rate(effects, week, weekday) * N_SCHOLARS)
            for subject in ("math", "reading"):
                order = [s.id for s in scholars]
                rng.shuffle(order)
                # Absent scholars are the first to miss homework that day.
                order.sort(key=lambda sid: (sid, day) in absent)
                done = set(order[:n_done])
                rows.extend(Homework(s.id, day, subject, s.id in done) for s in scholars)
    return rows


def generate(scenario: str, seed: int = DEFAULT_SEED, scenarios: dict | None = None) -> ClassData:
    scenarios = scenarios or load_scenarios()
    if scenario not in scenarios:
        raise KeyError(f"Unknown scenario {scenario!r}. Known: {', '.join(scenarios)}")
    effects = scenarios[scenario].get("effects") or {}
    rng = random.Random(seed * 1_000_003 + zlib.crc32(scenario.encode()))
    fake = Faker("en_US")
    fake.seed_instance(seed)  # same fake roster in every scenario
    scholars = make_scholars(fake)
    cluster = pick_cluster(effects, scholars, rng)
    assessments = gen_assessments(effects, scholars, cluster, rng)
    attendance = gen_attendance(effects, scholars, cluster, rng)
    homework = gen_homework(effects, scholars, attendance, rng)
    return ClassData(
        klass=ClassInfo("4B", "Class 4B", 4, f"Ms. {fake.last_name()}"),
        scholars=scholars,
        standards=list(STANDARDS),
        assessments=assessments,
        attendance=attendance,
        homework=homework,
        as_of=LAST_FRIDAY,
        scenario=scenario,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--scenario", help="scenario name from scenarios.yaml")
    parser.add_argument("--all", action="store_true", help="generate every scenario")
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    scenarios = load_scenarios()
    names = list(scenarios) if args.all or not args.scenario else [args.scenario]
    for name in names:
        data = generate(name, args.seed, scenarios)
        path = args.out / f"{name}.json"
        data.save(path)
        print(f"wrote {path.relative_to(BACKEND)}  ({len(data.assessments)} quiz scores)")


if __name__ == "__main__":
    main()
