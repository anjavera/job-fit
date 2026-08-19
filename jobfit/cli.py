"""jobfit fetch | gate | render"""
import argparse
import json
import sys
from pathlib import Path

from .boards.ashby import Ashby
from .boards.base import BoardError
from .boards.greenhouse import Greenhouse
from .boards.lever import Lever
from .families import normalize_title
from .gates import evaluate
from .normalize import to_rows, write_csv
from .render.artifact import render_artifact
from .render.report import DISCLAIMER, MIN_BAND_CHOICES, render_report
from .scoring import ScoreError

ADAPTERS = {"greenhouse": Greenhouse, "lever": Lever, "ashby": Ashby}


def _fetch(args) -> int:
    adapter_cls = ADAPTERS.get(args.provider)
    if adapter_cls is None:
        print(f"unknown provider '{args.provider}'; "
              f"choose one of {', '.join(ADAPTERS)}. See docs/boards.md.",
              file=sys.stderr)
        return 2
    adapter = adapter_cls()
    jobs = adapter.fetch(args.slug)
    regions = [r.strip() for r in args.regions.split(",") if r.strip()]
    out = Path(args.out)
    rows = to_rows(jobs, regions)
    write_csv(rows, out / "jobs.csv", expected=len(jobs))
    (out / "raw.json").write_text(
        json.dumps([j.__dict__ for j in jobs], default=list), encoding="utf-8")
    print(f"fetched {len(jobs)} requisitions from {args.provider}:{args.slug}")
    return 0


def _gate(args) -> int:
    import csv
    rows = list(csv.DictReader(Path(args.csv).open(encoding="utf-8")))
    survivors, gated = [], []
    families: dict[str, list[dict]] = {}
    for row in rows:
        families.setdefault(normalize_title(row["title"]), []).append(row)
    for title, group in families.items():
        first = group[0]
        result = evaluate(title, first["description"],
                          any(r["region_eligible"] == "yes" for r in group))
        record = {"family": title, "department": first["department"],
                  "reqs": len(group), "url": first["url"],
                  "description": first["description"], "reasons": result.reasons}
        (survivors if result.passed else gated).append(record)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "survivors.json").write_text(json.dumps(survivors, indent=1), encoding="utf-8")
    (out / "gated.json").write_text(json.dumps(gated, indent=1), encoding="utf-8")
    print(f"{len(families)} families: {len(survivors)} survived, {len(gated)} gated")
    print("survivors are 'not obviously closed', not 'a fit' - score them next")
    return 0


def _render(args) -> int:
    doc = json.loads(Path(args.scores).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    gated_path = Path(args.scores).parent / "gated.json"
    gated = (json.loads(gated_path.read_text(encoding="utf-8"))
             if gated_path.exists() else None)
    (out / "report.md").write_text(
        render_report(doc, args.min_band, gated), encoding="utf-8")
    (out / "artifact.html").write_text(
        render_artifact(doc, args.min_band, gated), encoding="utf-8")
    print(f"wrote {out / 'report.md'} and {out / 'artifact.html'}")
    print("")
    print(DISCLAIMER)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jobfit")
    sub = parser.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="pull a board")
    f.add_argument("--provider", required=True, choices=list(ADAPTERS) + ["monster"])
    f.add_argument("--slug", required=True)
    f.add_argument("--regions", default="US")
    f.add_argument("--out", default="runs")
    f.set_defaults(fn=_fetch)

    g = sub.add_parser("gate", help="apply mechanical screening")
    g.add_argument("--csv", required=True)
    g.add_argument("--out", default="runs")
    g.set_defaults(fn=_gate)

    r = sub.add_parser("render", help="render report and artifact")
    r.add_argument("--scores", required=True)
    r.add_argument("--out", default="runs")
    r.add_argument("--min-band", default="none", choices=MIN_BAND_CHOICES)
    r.set_defaults(fn=_render)

    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 1

    try:
        return args.fn(args)
    except (BoardError, ScoreError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
