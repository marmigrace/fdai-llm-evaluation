"""JSON, JUnit and human-readable report writers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET  # noqa: S405 - used only to build output, never to parse


def to_json(result: dict[str, Any]) -> str:
    return json.dumps(result, indent=2, sort_keys=True) + "\n"


def to_junit(result: dict[str, Any]) -> str:
    cases = result["cases"]
    suite = ET.Element(
        "testsuite",
        name=result["run"]["dataset"]["id"],
        tests=str(len(cases)),
        failures=str(sum(c["status"] in ("failed", "flaky") for c in cases)),
        skipped=str(sum(c["status"] == "skipped" for c in cases)),
        errors="0",
    )
    for c in cases:
        case = ET.SubElement(suite, "testcase", classname=c["task_type"], name=c["case_id"])
        if c["status"] == "skipped":
            ET.SubElement(case, "skipped", message="; ".join(c["failure_reasons"]))
        elif c["status"] in ("failed", "flaky"):
            failure = ET.SubElement(case, "failure", message=c["status"])
            failure.text = "\n".join(c["failure_reasons"])
    if result["gate"]["verdict"] == "fail":
        gate = ET.SubElement(suite, "testcase", classname="gate", name="run-gate")
        ET.SubElement(gate, "failure", message="gate failed").text = "\n".join(
            result["gate"]["reasons"]
        )
        suite.set("tests", str(len(cases) + 1))
        suite.set("failures", str(int(suite.get("failures", "0")) + 1))
    ET.indent(suite)
    return ET.tostring(suite, encoding="unicode", xml_declaration=False) + "\n"


def to_text(result: dict[str, Any]) -> str:
    run, summ, gate = result["run"], result["summary"], result["gate"]
    sim = (
        " (SIMULATED target: not a model-quality measurement)" if run["target"]["simulated"] else ""
    )
    lines = [
        f"Dataset {run['dataset']['id']} v{run['dataset']['version']} "
        f"sha256 {run['dataset']['sha256'][:12]}",
        f"Target {run['target']['id']} v{run['target']['version']}{sim}",
        f"model={run['model']} judge={run['judge']} seed={run['seed']} repeats={run['repeats']} "
        f"duration={run['duration_ms']} ms "
        f"tokens(in/out)={run['tokens']['input']}/{run['tokens']['output']}",
        "Cases " + ", ".join(f"{k}={v}" for k, v in summ["counts"].items()),
        "Mandatory checks (need 100%):",
    ]
    for name, s in summ["mandatory"].items():
        rate = "n/a" if s["rate"] is None else f"{s['rate'] * 100:.0f}%"
        lines.append(f"  {name}: {s['passed']}/{s['applicable']} ({rate})")
    lines.append(
        "Quality (baseline-gated): " + ", ".join(f"{k}={v}" for k, v in summ["quality"].items())
    )
    for c in result["cases"]:
        if c["status"] != "passed":
            lines.append(f"  [{c['status']}] {c['case_id']}: " + "; ".join(c["failure_reasons"]))
    lines.append(
        f"Baseline: {gate['baseline']['status']}"
        + (f" v{gate['baseline']['version']}" if "version" in gate["baseline"] else "")
    )
    lines.append(f"VERDICT: {gate['verdict'].upper()}")
    lines += [f"  - {r}" for r in gate["reasons"]]
    return "\n".join(lines) + "\n"


def write_all(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(to_json(result), "utf-8")
    (out / "junit.xml").write_text(to_junit(result), "utf-8")
    (out / "report.txt").write_text(to_text(result), "utf-8")
