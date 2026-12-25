"""fdai-eval command line. Exit codes: 0 pass, 1 gate failed, 2 invalid input or usage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from fdai_eval import baseline, dataset, report, runner, schemas
from fdai_eval.targets import ReplayTarget


def _run(args: argparse.Namespace) -> dict[str, Any]:
    ds = dataset.load(Path(args.manifest))
    target = ReplayTarget(Path(args.responses), target_id=args.target_id)
    if ds.schema_version != "1.0" and not ds.responses_sha256:
        raise dataset.DatasetError(
            f"manifest schema {ds.schema_version} must pin responses_sha256 for a replay target"
        )
    if ds.responses_sha256 and ds.responses_sha256 != target.responses_sha256:
        raise dataset.DatasetError(
            f"responses sha256 mismatch: manifest {ds.responses_sha256}, "
            f"file {target.responses_sha256}"
        )
    result = runner.run(ds, target, seed=args.seed, repeats=args.repeats)
    result["gate"] = baseline.gate(result, None if args.mandatory_only else Path(args.baseline))
    return result


def _cmd_validate(args: argparse.Namespace) -> int:
    ds = dataset.load(Path(args.manifest))
    print(f"OK {ds.dataset_id} v{ds.version}: {len(ds.cases)} cases, sha256 {ds.sha256}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    result = _run(args)
    report.write_all(result, Path(args.out))
    print(report.to_text(result), end="")
    return 0 if result["gate"]["verdict"] == "pass" else 1


def _cmd_propose(args: argparse.Namespace) -> int:
    args.mandatory_only = True
    result = _run(args)
    if result["gate"]["verdict"] != "pass":
        print(
            "refusing to propose a baseline from a run that fails mandatory checks", file=sys.stderr
        )
        print(report.to_text(result), end="", file=sys.stderr)
        return 1
    proposal = baseline.propose(result, args.version)
    Path(args.output).write_text(json.dumps(proposal, indent=2, sort_keys=True) + "\n", "utf-8")
    print(f"wrote UNAPPROVED baseline {args.output}; the owner must approve it first")
    return 0


def _cmd_read(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.path).read_text("utf-8"))
    schemas.validate("result", data)
    print(report.to_text(data), end="")
    problems = baseline.verify_stored(data)
    for problem in problems:
        print(f"UNVERIFIED: {report.plain(problem)}", file=sys.stderr)
    return 1 if problems else 0


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="fdai-eval")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--manifest", required=True)
        sp.add_argument("--responses", required=True, help="JSONL of recorded target responses")
        sp.add_argument("--target-id", default="replay")
        sp.add_argument("--seed", type=int, default=0)
        sp.add_argument("--repeats", type=int, default=1)

    v = sub.add_parser("validate-dataset", help="verify manifest, sha256 and every case")
    v.add_argument("manifest")
    v.set_defaults(func=_cmd_validate)
    r = sub.add_parser("run", help="run, gate and write results.json, junit.xml, report.txt")
    common(r)
    r.add_argument("--baseline", default=None)
    r.add_argument(
        "--mandatory-only",
        action="store_true",
        help="gate mandatory checks only; baseline NOT checked (labelled in the report)",
    )
    r.add_argument("--out", default="out")
    r.set_defaults(func=_cmd_run)
    b = sub.add_parser("baseline-propose", help="write an UNAPPROVED baseline from a passing run")
    common(b)
    b.add_argument("--version", required=True)
    b.add_argument("--output", required=True)
    b.set_defaults(func=_cmd_propose)
    x = sub.add_parser("read-result", help="read a stored result by its pinned schema version")
    x.add_argument("path")
    x.set_defaults(func=_cmd_read)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "run" and not args.mandatory_only and not args.baseline:
        print("error: --baseline is required unless --mandatory-only is given", file=sys.stderr)
        return 2
    try:
        return int(args.func(args))
    except (
        dataset.DatasetError,
        baseline.BaselineError,
        schemas.SchemaError,
        OSError,
        json.JSONDecodeError,
        KeyError,
        ValueError,
    ) as exc:
        print(f"error: {report.plain(exc)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
