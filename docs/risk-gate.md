# Risk gate

The `risk gate` job in `.github/workflows/appsec.yml` turns the AppSec scanners into one
merge decision per pull request. Instead of every scanner failing the build on its own, the
gate weighs the open findings of each part of Snare against how sensitive and exposed that
part is. The model follows Revolut's DARC (Dynamic Application Risk Calculator), described in
"Improving product reliability by imposing constraints as a part of CI/CD process" (Revolut
Tech, 2023).

## How a score is computed

Each component in `.github/risk-context.yml` (`sensors`, `api`, `frontend`, `deploy`, `lab`)
gets two numbers from 0 to 100:

- **RFC, context risk.** Weighted mean of its context factors: data handled, exposure,
  maintenance, confidentiality, integrity, availability and incidents, each rated
  `low` (0), `isolated` (30), `medium` (60) or `high` (100). It changes only when the context
  file does.
- **RFV, findings risk.** The sum of the CVSS scores of the component's open findings, times
  3 if any is HIGH, 2 if any is MEDIUM, otherwise 1, capped at 100. Any CRITICAL finding sets
  it to 100. When a scanner gives no CVSS score, the severity stands in for it
  (`severity_cvss` in the context file).

**Score = weighted mean of RFC and RFV** (equal weights today).

| Score | Decision |
| --- | --- |
| below 50 | pass |
| 50 to 75 | warning on the pull request |
| 75 and above | block |

A CRITICAL finding blocks whatever the score.

Findings are mapped to components by path (longest prefix wins; anything else counts for
`api`), and image scans by image name. A CVE shared by several sensor images counts once.

Example: the internet-facing `sensors` component has an RFC of 80. With no findings it scores
40 (pass); one HIGH finding (CVSS 8) gives 52 (warning); four give 76 (block).

## Inputs

| Report | Scanner |
| --- | --- |
| `gosec.json` | gosec on `sensors/` |
| `trivy-fs.json` | trivy fs: dependency CVEs and Dockerfile misconfigurations (HIGH and CRITICAL, fixable only, `.trivyignore.yaml` applies) |
| `trivy-helm.json` | trivy config on the Helm chart |
| `trivy-image-<name>.json` | trivy image on each built image |

The gate fails closed: if a scanner job does not succeed, a report is missing or unreadable,
or the context file is invalid, the job fails.

zizmor, the license policy, gitleaks, CodeQL, dependency review and the audits in `vuln.yml`
are not part of the score and keep failing on their own.

## Modes

The repository variable `RISK_GATE_MODE` sets the mode (Settings, then Secrets and variables,
then Actions, then Variables):

- `warn` (default when unset): the score and decision are reported, a score above the block
  threshold only warns. Use it for the first weeks so the numbers are known before they are
  enforced.
- `block`: a score at or above the block threshold fails the job.

CRITICAL findings fail the job in both modes.

## Where the result shows up

- The job summary of every run.
- One comment on the pull request, updated on each run (same-repository pull requests only:
  pull requests from forks get a read-only token, so only the job summary).
- On `main` (push and the nightly schedule), the open issue titled "Risk gate status".
- `risk-gate.json`, uploaded as the `risk-gate` artifact (kept 90 days): the audit record of
  each decision, including derogations.

## Derogation (emergency bypass)

For an urgent fix that cannot wait for a finding to be fixed:

1. A maintainer listed under `derogation.approvers` adds the `security-derogation` label to
   the pull request.
2. Re-run the `risk gate` job (Actions, the failed run, then Re-run failed jobs).

The gate reads the label and who added it from the API. If that person is an approver, the
job passes and the comment, job summary and `risk-gate.json` record who allowed it. A label
added by anyone else is ignored and noted. Remove the label once the finding is fixed.

## Tuning

Change ratings, weights or thresholds in `.github/risk-context.yml` through a pull request,
like any code. When a new image or directory is added, map it to a component there: an
image missing from `images:` fails the gate.

Run the gate locally on reports you produced:

```bash
uv run --no-project --with pyyaml==6.0.4 python scripts/risk_gate.py --findings findings/
```
