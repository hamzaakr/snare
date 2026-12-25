# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Risk gate: one merge decision from the AppSec scanners, weighted by component context.

    python scripts/risk_gate.py --context .github/risk-context.yml --findings findings/ \
        [--out risk-gate.json]

The model follows Revolut's DARC (Dynamic Application Risk Calculator):

- RFC, the context risk of a component, is the weighted mean of its context factors
  (data handled, exposure, maintenance, confidentiality, integrity, availability,
  incidents), each rated low / isolated / medium / high.
- RFV, the findings risk, is the sum of the CVSS scores of its open findings times a
  multiplier (x3 if any HIGH, x2 if any MEDIUM, else x1), capped at 100. Any CRITICAL
  finding sets it to 100.
- The score is the weighted mean of RFC and RFV: pass below `warn`, warn below `block`,
  block from `block` up.

A CRITICAL finding always blocks, whatever the score and the mode. In `warn` mode
(RISK_GATE_MODE, default) a score above the block threshold only warns, so teams see the
numbers before they are enforced.

Reports are read from the findings directory by file name:
    gosec.json                Go SAST (component from each file path)
    trivy-fs.json             trivy fs (component from each target path)
    trivy-helm.json           trivy config on deployments/helm/snare (component from that path)
    trivy-image-<name>.json   trivy image (component from `images:` in the context)

Inputs from the GitHub Actions environment, all optional so the script also runs locally:
    RISK_GATE_MODE      warn | block
    NEEDS_JSON          toJSON(needs): a scanner job that did not succeed fails the gate
    GITHUB_TOKEN, GITHUB_REPOSITORY, GITHUB_EVENT_NAME, GITHUB_EVENT_PATH, GITHUB_REF,
    GITHUB_SHA, GITHUB_STEP_SUMMARY, GITHUB_WORKSPACE

Derogation: when a maintainer listed in `derogation.approvers` adds the derogation label to
the pull request, the gate passes and records who allowed it. The label is read live from
the API, so re-running the gate job after labeling is enough.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
MARKER = "<!-- snare-risk-gate -->"
API = "https://api.github.com"


@dataclass(frozen=True)
class Finding:
    tool: str
    component: str
    severity: str
    cvss: float
    rule: str
    location: str
    title: str = ""


@dataclass
class ComponentResult:
    name: str
    rfc: float
    rfv: float
    score: float
    decision: str
    counts: dict[str, int] = field(default_factory=dict)
    hard_block: bool = False
    top: list[dict[str, Any]] = field(default_factory=list)


class GateError(Exception):
    """A missing or unreadable input: the gate fails closed."""


# --------------------------------------------------------------------------- scoring


def weighted_mean(pairs: list[tuple[float, float]]) -> float:
    """Weighted arithmetic mean of (weight, value) pairs; 0 when there is nothing to weigh."""
    total = sum(w for w, _ in pairs)
    return sum(w * v for w, v in pairs) / total if total else 0.0


def rfc(
    factors: Mapping[str, str], weights: Mapping[str, float], levels: Mapping[str, float]
) -> float:
    """Context risk of a component. Factors not rated for it are left out of the mean."""
    pairs = []
    for name, level in factors.items():
        if name not in weights:
            raise GateError(f"context factor {name!r} has no weight")
        if level not in levels:
            raise GateError(f"context level {level!r} for {name!r} is not one of {sorted(levels)}")
        pairs.append((float(weights[name]), float(levels[level])))
    return weighted_mean(pairs)


def rfv(findings: list[Finding]) -> float:
    """Findings risk of a component, from 0 to 100."""
    if not findings:
        return 0.0
    sev = {f.severity for f in findings}
    if "CRITICAL" in sev:
        return 100.0
    mult = 3 if "HIGH" in sev else 2 if "MEDIUM" in sev else 1
    return min(100.0, sum(f.cvss for f in findings) * mult)


def decide(score: float, hard_block: bool, thresholds: Mapping[str, float]) -> str:
    if hard_block or score >= thresholds["block"]:
        return "block"
    return "warn" if score >= thresholds["warn"] else "pass"


# --------------------------------------------------------------------------- context


class Context:
    def __init__(self, raw: dict[str, Any]):
        try:
            self.thresholds = {k: float(v) for k, v in raw["thresholds"].items()}
            w = raw["weights"]
            self.w_rfc, self.w_rfv = float(w["rfc"]), float(w["rfv"])
            self.factor_weights = {k: float(v) for k, v in w["factors"].items()}
            self.levels = {k: float(v) for k, v in raw["levels"].items()}
            self.severity_cvss = {k.upper(): float(v) for k, v in raw["severity_cvss"].items()}
            self.components: dict[str, dict[str, Any]] = raw["components"]
            self.default_component: str = raw["default_component"]
            self.derogation: dict[str, Any] = raw.get("derogation", {})
            self.status_issue: dict[str, Any] = raw.get("status_issue", {})
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            raise GateError(f"invalid risk context: {e!r}") from e
        if self.default_component not in self.components:
            raise GateError(f"default_component {self.default_component!r} is not a component")
        if not 0 <= self.thresholds["warn"] <= self.thresholds["block"] <= 100:
            raise GateError("thresholds must satisfy 0 <= warn <= block <= 100")
        # Longest path prefix wins, so `deployments/helm/` can be more specific than `deployments/`.
        self._paths = sorted(
            ((p, name) for name, c in self.components.items() for p in c.get("paths", [])),
            key=lambda x: -len(x[0]),
        )
        self.images = {
            img: name for name, c in self.components.items() for img in c.get("images", [])
        }

    @classmethod
    def load(cls, path: Path) -> Context:
        try:
            return cls(yaml.safe_load(path.read_text()))
        except (OSError, yaml.YAMLError) as e:
            raise GateError(f"cannot read risk context {path}: {e}") from e

    def component_for(self, rel_path: str) -> str:
        rel = rel_path.removeprefix("./")
        for prefix, name in self._paths:
            if rel == prefix.rstrip("/") or rel.startswith(prefix):
                return name
        return self.default_component

    def cvss_for(self, severity: str, score: float | None) -> float:
        return (
            float(score)
            if score
            else self.severity_cvss.get(severity, self.severity_cvss["UNKNOWN"])
        )

    def expected_reports(self) -> list[str]:
        return ["gosec.json", "trivy-fs.json", "trivy-helm.json"] + [
            f"trivy-image-{img}.json" for img in sorted(self.images)
        ]


# --------------------------------------------------------------------------- parsers


def _norm_sev(s: str | None) -> str:
    s = (s or "UNKNOWN").upper()
    return s if s in SEVERITIES else "UNKNOWN"


def _rel(path: str, root: Path) -> str:
    p = Path(path)
    if p.is_absolute():
        try:
            return p.relative_to(root).as_posix()
        except ValueError:
            return p.as_posix()
    return p.as_posix()


def parse_gosec(data: dict[str, Any], ctx: Context, root: Path) -> list[Finding]:
    out = []
    for issue in data.get("Issues") or []:
        rel = _rel(issue.get("file", ""), root)
        if not rel.startswith("sensors/"):
            rel = f"sensors/{rel}"  # gosec runs from sensors/; relative paths are relative to it
        sev = _norm_sev(issue.get("severity"))
        out.append(
            Finding(
                tool="gosec",
                component=ctx.component_for(rel),
                severity=sev,
                cvss=ctx.cvss_for(sev, None),
                rule=issue.get("rule_id", "?"),
                location=f"{rel}:{issue.get('line', '?')}",
                title=issue.get("details", ""),
            )
        )
    return out


def _cvss_v3(vuln: dict[str, Any]) -> float | None:
    scores = [v.get("V3Score") for v in (vuln.get("CVSS") or {}).values() if v.get("V3Score")]
    return max(scores) if scores else None


def parse_trivy(
    data: dict[str, Any], ctx: Context, *, fixed_component: str | None = None, prefix: str = ""
) -> list[Finding]:
    out = []
    for res in data.get("Results") or []:
        target = res.get("Target", "")
        comp = fixed_component or ctx.component_for(f"{prefix}{target}")
        for v in res.get("Vulnerabilities") or []:
            sev = _norm_sev(v.get("Severity"))
            out.append(
                Finding(
                    tool="trivy",
                    component=comp,
                    severity=sev,
                    cvss=ctx.cvss_for(sev, _cvss_v3(v)),
                    rule=v.get("VulnerabilityID", "?"),
                    location=f"{v.get('PkgName', '?')} {v.get('InstalledVersion', '')}".strip(),
                    title=v.get("Title", ""),
                )
            )
        for m in res.get("Misconfigurations") or []:
            if m.get("Status", "FAIL") != "FAIL":
                continue
            sev = _norm_sev(m.get("Severity"))
            out.append(
                Finding(
                    tool="trivy",
                    component=comp,
                    severity=sev,
                    cvss=ctx.cvss_for(sev, None),
                    rule=m.get("ID") or m.get("AVDID", "?"),
                    location=f"{prefix}{target}",
                    title=m.get("Title", ""),
                )
            )
    return out


def load_findings(findings_dir: Path, ctx: Context, root: Path) -> list[Finding]:
    missing = [r for r in ctx.expected_reports() if not (findings_dir / r).is_file()]
    if missing:
        raise GateError(f"missing scanner reports: {', '.join(missing)}")
    found: list[Finding] = []
    for path in sorted(findings_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text() or "{}")
        except (OSError, json.JSONDecodeError) as e:
            raise GateError(f"unreadable report {path.name}: {e}") from e
        name = path.name
        if name == "gosec.json":
            found += parse_gosec(data, ctx, root)
        elif name == "trivy-fs.json":
            found += parse_trivy(data, ctx)
        elif name == "trivy-helm.json":
            found += parse_trivy(data, ctx, prefix="deployments/helm/snare/")
        elif name.startswith("trivy-image-"):
            img = name.removeprefix("trivy-image-").removesuffix(".json")
            if img not in ctx.images:
                raise GateError(f"image {img!r} is not mapped to a component in the risk context")
            found += parse_trivy(data, ctx, fixed_component=ctx.images[img])
    return dedupe(found)


def dedupe(findings: list[Finding]) -> list[Finding]:
    """One finding per component, rule and location: the sensor images share a base layer."""
    seen: dict[tuple[str, str, str], Finding] = {}
    for f in findings:
        seen.setdefault((f.component, f.rule, f.location), f)
    return list(seen.values())


# --------------------------------------------------------------------------- evaluation


def evaluate(findings: list[Finding], ctx: Context) -> list[ComponentResult]:
    results = []
    for name, comp in ctx.components.items():
        fs = [f for f in findings if f.component == name]
        c = rfc(comp.get("factors", {}), ctx.factor_weights, ctx.levels)
        v = rfv(fs)
        score = weighted_mean([(ctx.w_rfc, c), (ctx.w_rfv, v)])
        hard = any(f.severity == "CRITICAL" for f in fs)
        order = {s: i for i, s in enumerate(SEVERITIES)}
        top = sorted(fs, key=lambda f: (order[f.severity], -f.cvss))[:5]
        results.append(
            ComponentResult(
                name=name,
                rfc=round(c, 1),
                rfv=round(v, 1),
                score=round(score, 1),
                decision=decide(score, hard, ctx.thresholds),
                counts={s: n for s in SEVERITIES if (n := sum(f.severity == s for f in fs))},
                hard_block=hard,
                top=[asdict(f) for f in top],
            )
        )
    return results


def failed_jobs(needs_json: str | None) -> list[str]:
    if not needs_json:
        return []
    try:
        needs = json.loads(needs_json)
    except json.JSONDecodeError as e:
        raise GateError(f"NEEDS_JSON is not JSON: {e}") from e
    return sorted(job for job, v in needs.items() if v.get("result") != "success")


# --------------------------------------------------------------------------- GitHub


class GitHub:
    def __init__(self, token: str, repo: str):
        self.token, self.repo = token, repo

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        req = urllib.request.Request(  # noqa: S310 -- fixed https://api.github.com base URL
            f"{API}{path}",
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310 -- same fixed URL
            raw = r.read()
        return json.loads(raw) if raw else None

    def label_adder(self, number: int, label: str) -> str | None:
        """Login of whoever last added `label` to the PR, if it is still on it."""
        labels = {
            lb["name"] for lb in self.call("GET", f"/repos/{self.repo}/issues/{number}/labels")
        }
        if label not in labels:
            return None
        events = self.call("GET", f"/repos/{self.repo}/issues/{number}/events?per_page=100")
        adders = [
            e["actor"]["login"]
            for e in events
            if e.get("event") == "labeled" and e.get("label", {}).get("name") == label
        ]
        return adders[-1] if adders else None

    def upsert_comment(self, number: int, body: str) -> None:
        comments = self.call("GET", f"/repos/{self.repo}/issues/{number}/comments?per_page=100")
        mine = [c for c in comments if MARKER in (c.get("body") or "")]
        if mine:
            self.call(
                "PATCH", f"/repos/{self.repo}/issues/comments/{mine[-1]['id']}", {"body": body}
            )
        else:
            self.call("POST", f"/repos/{self.repo}/issues/{number}/comments", {"body": body})

    def upsert_issue(self, title: str, body: str) -> None:
        issues = self.call(
            "GET",
            f"/repos/{self.repo}/issues?state=open&creator=github-actions%5Bbot%5D&per_page=100",
        )
        mine = [i for i in issues if i.get("title") == title and "pull_request" not in i]
        if mine:
            self.call("PATCH", f"/repos/{self.repo}/issues/{mine[0]['number']}", {"body": body})
        else:
            self.call("POST", f"/repos/{self.repo}/issues", {"title": title, "body": body})


# --------------------------------------------------------------------------- report

ICON = {"pass": "✅ pass", "warn": "⚠️ warn", "block": "⛔ block", "derogated": "🟣 derogated"}


def render(report: dict[str, Any]) -> str:
    lines = [
        MARKER,
        f"## Risk gate: {ICON[report['decision']]}",
        "",
        f"Mode `{report['mode']}` · thresholds warn {report['thresholds']['warn']:g}, "
        f"block {report['thresholds']['block']:g} · any CRITICAL finding blocks.",
        "",
        "| Component | Context (RFC) | Findings (RFV) | Score | Open findings | Decision |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ]
    for c in report["components"]:
        counts = ", ".join(f"{n} {s.lower()}" for s, n in c["counts"].items()) or "none"
        lines.append(
            f"| `{c['name']}` | {c['rfc']:.1f} | {c['rfv']:.1f} | **{c['score']:.1f}** | {counts} | {ICON[c['decision']]} |"
        )
    tops = [(c["name"], f) for c in report["components"] for f in c["top"]]
    if tops:
        lines += ["", "<details><summary>Top findings</summary>", ""]
        lines += [
            f"- `{name}` **{f['severity']}** {f['rule']} ({f['tool']}) in `{f['location']}` {f['title'][:120]}"
            for name, f in tops
        ]
        lines += ["", "</details>"]
    if report.get("derogation"):
        d = report["derogation"]
        lines += [
            "",
            f"🟣 Derogation: label `{d['label']}` added by @{d['by']}, an approver. Recorded.",
        ]
    for note in report.get("notes", []):
        lines += ["", f"> {note}"]
    lines += [
        "",
        "Score = weighted mean of the component context and its findings "
        "([how it works](https://github.com/hamzaakr/snare/blob/main/docs/risk-gate.md)).",
    ]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- main


def event() -> dict[str, Any]:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path or not Path(path).is_file():
        return {}
    return json.loads(Path(path).read_text())


def run(args: argparse.Namespace) -> int:
    env = os.environ
    mode = (env.get("RISK_GATE_MODE") or "warn").strip().lower()
    if mode not in ("warn", "block"):
        raise GateError(f"RISK_GATE_MODE must be warn or block, not {mode!r}")
    if failed := failed_jobs(env.get("NEEDS_JSON")):
        raise GateError(f"scanner jobs did not succeed: {', '.join(failed)}")

    ctx = Context.load(Path(args.context))
    root = Path(env.get("GITHUB_WORKSPACE") or Path.cwd())
    results = evaluate(load_findings(Path(args.findings), ctx, root), ctx)

    blocked = [r for r in results if r.decision == "block"]
    hard = [r for r in results if r.hard_block]
    decision = (
        "block" if blocked else "warn" if any(r.decision == "warn" for r in results) else "pass"
    )
    notes: list[str] = []
    derogation = None

    ev, name = event(), env.get("GITHUB_EVENT_NAME", "")
    token, repo = env.get("GITHUB_TOKEN"), env.get("GITHUB_REPOSITORY")
    gh = GitHub(token, repo) if token and repo else None
    pr = ev.get("pull_request") if name.startswith("pull_request") else None

    label, approvers = ctx.derogation.get("label"), set(ctx.derogation.get("approvers", []))
    if decision == "block" and pr and gh and label:
        try:
            by = gh.label_adder(pr["number"], label)
        except (urllib.error.URLError, KeyError, TimeoutError) as e:
            by = None
            notes.append(f"Could not read the derogation label ({e}).")
        if by and by in approvers:
            derogation = {"label": label, "by": by, "at": datetime.now(UTC).isoformat()}
            decision = "derogated"
        elif by:
            notes.append(
                f"Label `{label}` was added by @{by}, who is not a derogation approver: ignored."
            )

    if mode == "warn" and decision == "block" and not hard:
        notes.append("Warn mode: this score would block once RISK_GATE_MODE is set to `block`.")

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "sha": env.get("GITHUB_SHA"),
        "event": name,
        "mode": mode,
        "thresholds": ctx.thresholds,
        "decision": decision,
        "derogation": derogation,
        "notes": notes,
        "components": [asdict(r) for r in results],
    }
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2) + "\n")
    md = render(report)
    print(md)
    if summary := env.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as fh:
            fh.write(md)

    if gh:
        try:
            if pr and pr.get("head", {}).get("repo", {}).get("full_name") == repo:
                gh.upsert_comment(pr["number"], md)  # fork PRs get a read-only token: summary only
            elif (
                name in ("push", "schedule")
                and env.get("GITHUB_REF") == "refs/heads/main"
                and (title := ctx.status_issue.get("title"))
            ):
                gh.upsert_issue(title, md)
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"warning: could not post the report to GitHub: {e}", file=sys.stderr)

    if decision == "derogated":
        return 0
    if hard:
        return 1  # CRITICAL findings block in every mode
    return 1 if decision == "block" and mode == "block" else 0


def main() -> None:
    p = argparse.ArgumentParser(description="Risk gate for the AppSec scanners.")
    p.add_argument("--context", default=".github/risk-context.yml")
    p.add_argument("--findings", default="findings")
    p.add_argument("--out", default="risk-gate.json")
    args = p.parse_args()
    try:
        code = run(args)
    except GateError as e:
        print(f"risk gate: {e} (failing closed)", file=sys.stderr)
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary, "a") as fh:
                fh.write(f"{MARKER}\n## Risk gate: ⛔ error\n\n{e}. The gate fails closed.\n")
        code = 1
    raise SystemExit(code)


if __name__ == "__main__":
    main()
