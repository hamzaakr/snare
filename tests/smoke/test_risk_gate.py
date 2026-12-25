# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Risk gate scoring (scripts/risk_gate.py): DARC formula, mapping, fail-closed and modes."""

import argparse
import json
from pathlib import Path

import pytest

from scripts import risk_gate as rg

ROOT = Path(__file__).resolve().parents[2]
CONTEXT = ROOT / ".github" / "risk-context.yml"

WEIGHTS = {"data": 3, "exposure": 3, "maintenance": 1, "c": 3, "i": 3, "a": 3, "incidents": 1}
LEVELS = {"low": 0, "isolated": 30, "medium": 60, "high": 100}


def finding(
    sev: str, cvss: float, comp: str = "api", rule: str = "R", loc: str = "x"
) -> rg.Finding:
    return rg.Finding(tool="t", component=comp, severity=sev, cvss=cvss, rule=rule, location=loc)


def test_article_worked_example() -> None:
    """The published DARC example: RFC 70.6, RFV 83.7, score 77.15, above the block threshold."""
    factors = {
        "data": "high",
        "exposure": "isolated",
        "maintenance": "low",
        "c": "high",
        "i": "high",
        "a": "medium",
        "incidents": "isolated",
    }
    c = rg.rfc(factors, WEIGHTS, LEVELS)
    v = rg.rfv(
        [finding("HIGH", 8.2), finding("HIGH", 7.9), finding("MEDIUM", 6.5), finding("MEDIUM", 5.3)]
    )
    score = rg.weighted_mean([(3, c), (3, v)])
    assert round(c, 1) == 70.6
    assert round(v, 1) == 83.7
    # The article rounds RFC to 70.6 before averaging (77.15); unrounded it is 77.14.
    assert round(rg.weighted_mean([(3, 70.6), (3, 83.7)]), 2) == 77.15
    assert round(score, 2) == 77.14
    assert rg.decide(score, False, {"warn": 50, "block": 75}) == "block"


def test_rfv_rules() -> None:
    assert rg.rfv([]) == 0
    assert rg.rfv([finding("LOW", 2.0)]) == 2.0  # x1 when only lows
    assert rg.rfv([finding("MEDIUM", 5.0), finding("LOW", 2.0)]) == 14.0  # x2
    assert rg.rfv([finding("HIGH", 8.0)]) == 24.0  # x3
    assert rg.rfv([finding("HIGH", 9.0)] * 5) == 100.0  # capped
    assert rg.rfv([finding("CRITICAL", 9.1), finding("LOW", 1.0)]) == 100.0


def test_decide_thresholds() -> None:
    t = {"warn": 50, "block": 75}
    assert rg.decide(49.9, False, t) == "pass"
    assert rg.decide(50, False, t) == "warn"
    assert rg.decide(75, False, t) == "block"
    assert rg.decide(10, True, t) == "block"  # hard block whatever the score


def test_unknown_factor_level_fails_closed() -> None:
    with pytest.raises(rg.GateError):
        rg.rfc({"data": "extreme"}, WEIGHTS, LEVELS)
    with pytest.raises(rg.GateError):
        rg.rfc({"nope": "low"}, WEIGHTS, LEVELS)


def test_repo_context_loads_and_maps_paths() -> None:
    ctx = rg.Context.load(CONTEXT)
    assert ctx.component_for("sensors/internal/trap/http.go") == "sensors"
    assert ctx.component_for("frontend/pnpm-lock.yaml") == "frontend"
    assert ctx.component_for("deployments/helm/snare/templates/api.yaml") == "deploy"
    assert ctx.component_for("./snare/api/app.py") == "api"
    assert ctx.component_for("uv.lock") == "api"  # default component
    assert ctx.images["trap"] == "sensors" and ctx.images["ui"] == "frontend"
    # A clean tree passes: no component's context alone reaches the warn threshold.
    assert all(r.decision == "pass" for r in rg.evaluate([], ctx))


def write_reports(d: Path, ctx: rg.Context, extra: dict[str, dict] | None = None) -> None:
    d.mkdir(parents=True, exist_ok=True)
    for name in ctx.expected_reports():
        (d / name).write_text(json.dumps({}))
    for name, data in (extra or {}).items():
        (d / name).write_text(json.dumps(data))


def trivy_vuln(vid: str, sev: str, score: float | None = None, pkg: str = "openssl") -> dict:
    v: dict[str, object] = {
        "VulnerabilityID": vid,
        "Severity": sev,
        "PkgName": pkg,
        "InstalledVersion": "1.0",
    }
    if score:
        v["CVSS"] = {"nvd": {"V3Score": score}}
    return v


def test_parsers_map_and_dedupe(tmp_path: Path) -> None:
    ctx = rg.Context.load(CONTEXT)
    shared = {"Results": [{"Target": "img", "Vulnerabilities": [trivy_vuln("CVE-1", "HIGH", 7.5)]}]}
    write_reports(
        tmp_path,
        ctx,
        {
            # the same base-layer CVE in two sensor images counts once
            "trivy-image-trap.json": shared,
            "trivy-image-ssh.json": shared,
            "trivy-fs.json": {
                "Results": [
                    {
                        "Target": "frontend/pnpm-lock.yaml",
                        "Vulnerabilities": [trivy_vuln("CVE-2", "MEDIUM")],
                    },
                    {
                        "Target": "Dockerfile",
                        "Misconfigurations": [{"ID": "DS-1", "Severity": "HIGH", "Status": "FAIL"}],
                    },
                ]
            },
            "gosec.json": {
                "Issues": [
                    {
                        "severity": "MEDIUM",
                        "rule_id": "G104",
                        "file": "/w/sensors/x.go",
                        "line": "3",
                    }
                ]
            },
        },
    )
    fs = rg.load_findings(tmp_path, ctx, Path("/w"))
    by = {(f.component, f.rule): f for f in fs}
    assert len([f for f in fs if f.rule == "CVE-1"]) == 1
    assert by[("sensors", "CVE-1")].cvss == 7.5  # real CVSS when trivy has one
    assert by[("frontend", "CVE-2")].cvss == 5.5  # severity proxy otherwise
    assert ("api", "DS-1") in by  # root Dockerfile -> default component
    assert by[("sensors", "G104")].location == "sensors/x.go:3"


def test_missing_report_fails_closed(tmp_path: Path) -> None:
    ctx = rg.Context.load(CONTEXT)
    write_reports(tmp_path, ctx)
    (tmp_path / "trivy-image-dns.json").unlink()
    with pytest.raises(rg.GateError, match=r"trivy-image-dns\.json"):
        rg.load_findings(tmp_path, ctx, ROOT)


def test_failed_scanner_job_fails_closed() -> None:
    assert rg.failed_jobs(json.dumps({"gosec": {"result": "success"}})) == []
    assert rg.failed_jobs(
        json.dumps({"gosec": {"result": "success"}, "trivy-images": {"result": "failure"}})
    ) == ["trivy-images"]


def run_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str, reports: dict
) -> tuple[int, dict]:
    ctx = rg.Context.load(CONTEXT)
    write_reports(tmp_path / "f", ctx, reports)
    for var in ("GITHUB_TOKEN", "GITHUB_EVENT_PATH", "GITHUB_STEP_SUMMARY", "NEEDS_JSON"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("RISK_GATE_MODE", mode)
    out = tmp_path / "gate.json"
    args = argparse.Namespace(context=str(CONTEXT), findings=str(tmp_path / "f"), out=str(out))
    code = rg.run(args)
    return code, json.loads(out.read_text())


def sensors_highs(n: int) -> dict:
    vulns = [trivy_vuln(f"CVE-{i}", "HIGH", 8.0, pkg=f"p{i}") for i in range(n)]
    return {"trivy-image-trap.json": {"Results": [{"Target": "img", "Vulnerabilities": vulns}]}}


def test_warn_mode_reports_without_blocking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, rep = run_gate(tmp_path, monkeypatch, "warn", sensors_highs(4))
    sensors = next(c for c in rep["components"] if c["name"] == "sensors")
    assert sensors["decision"] == "block" and rep["decision"] == "block"
    assert code == 0
    assert any("Warn mode" in n for n in rep["notes"])


def test_block_mode_blocks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, _ = run_gate(tmp_path, monkeypatch, "block", sensors_highs(4))
    assert code == 1
    code, rep = run_gate(tmp_path / "clean", monkeypatch, "block", {})
    assert code == 0 and rep["decision"] == "pass"


def test_critical_blocks_even_in_warn_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    crit = {
        "trivy-fs.json": {
            "Results": [
                {"Target": "lab/x", "Vulnerabilities": [trivy_vuln("CVE-9", "CRITICAL", 9.8)]}
            ]
        }
    }
    code, rep = run_gate(tmp_path, monkeypatch, "warn", crit)
    lab = next(c for c in rep["components"] if c["name"] == "lab")
    assert lab["hard_block"] and lab["rfv"] == 100.0
    assert code == 1


def test_derogation_by_approver_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ev = tmp_path / "event.json"
    ev.write_text(
        json.dumps({"pull_request": {"number": 7, "head": {"repo": {"full_name": "fork/snare"}}}})
    )
    monkeypatch.setattr(rg.GitHub, "upsert_comment", lambda *a: None)

    def gate_with_label_by(login: str | None) -> tuple[int, dict]:
        monkeypatch.setattr(rg.GitHub, "label_adder", lambda self, n, label: login)
        monkeypatch.setenv("GITHUB_TOKEN", "t")
        monkeypatch.setenv("GITHUB_REPOSITORY", "hamzaakr/snare")
        monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
        monkeypatch.setenv("GITHUB_EVENT_PATH", str(ev))
        ctx = rg.Context.load(CONTEXT)
        write_reports(tmp_path / login_dir(login), ctx, sensors_highs(4))
        monkeypatch.setenv("RISK_GATE_MODE", "block")
        out = tmp_path / f"{login_dir(login)}.json"
        args = argparse.Namespace(
            context=str(CONTEXT), findings=str(tmp_path / login_dir(login)), out=str(out)
        )
        return rg.run(args), json.loads(out.read_text())

    code, rep = gate_with_label_by("hamzaakr")
    assert code == 0 and rep["decision"] == "derogated" and rep["derogation"]["by"] == "hamzaakr"

    code, rep = gate_with_label_by("someone-else")
    assert code == 1 and rep["derogation"] is None
    assert any("not a derogation approver" in n for n in rep["notes"])


def login_dir(login: str | None) -> str:
    return f"f-{login or 'none'}"


def test_render_has_marker_and_table() -> None:
    ctx = rg.Context.load(CONTEXT)
    rep = {
        "mode": "warn",
        "thresholds": ctx.thresholds,
        "decision": "pass",
        "derogation": None,
        "notes": [],
        "components": [vars(r) for r in rg.evaluate([], ctx)],
    }
    md = rg.render(rep)
    assert md.startswith(rg.MARKER)
    assert "| `sensors` |" in md and "✅ pass" in md
