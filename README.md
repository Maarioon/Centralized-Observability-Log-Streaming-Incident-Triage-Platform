# Centralized Observability, Log Streaming & Incident Triage Platform

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

One pipeline for logs, metrics and traces with PII scrubbing, cardinality control and surge sampling so the platform stays affordable and safe during an incident.

![Architecture](docs/architecture.svg)

## Problem

During a multi-service failure engineers lose minutes stitching tools together. Verbose error loops multiply log volume tenfold, unbounded labels bloat indexes, and secrets leak into plaintext logs.

## Architecture

- OpenTelemetry collectors and container stdout feed Kinesis/Firehose; hot search lives in OpenSearch, metrics/alerts in CloudWatch or Prometheus/Grafana, and everything archives to S3.
- Before indexing, a **scrubber** redacts emails, card numbers, bearer tokens and AWS keys.
- A **cardinality guard** keeps only allow-listed labels and collapses high-cardinality values (UUIDs, numeric ids, URLs).
- A **surge sampler** always keeps errors but samples routine lines when volume exceeds a per-second budget.

| Component | Role |
|---|---|
| `obs/scrub.py` | Regex redaction of PII and secrets |
| `obs/cardinality.py` | Label allow-list and value normalisation |
| `obs/sampling.py` | Budgeted sampling that never drops errors |
| `terraform/` | Kinesis stream, S3 archive with lifecycle, log group retention, error metric filter and alarm |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| Cost spikes during incidents | Sampler caps routine volume; errors always pass |
| Index bloat | URL/ID normalisation keeps label sets bounded |
| Secret leakage | Scrubber runs before any write; tests cover each pattern |

## Getting started

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/Centralized-Observability-Log-Streaming-Incident-Triage-Platform.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
cd terraform && terraform init -backend=false && terraform validate
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers each redaction pattern, label normalisation and sampling budget.
- `terraform validate`.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `obs/cardinality.py` | Keep label cardinality bounded. |
| `obs/sampling.py` | Budgeted sampling: errors always pass, routine lines are sampled when over budget. |
| `obs/scrub.py` | Redact secrets and PII from log lines. |
| `requirements-dev.txt` | Python dependencies |
| `terraform/main.tf` | Terraform configuration (9 resources, 1 variables) |
| `terraform/versions.tf` | Terraform and provider version pins |
| `tests/test_core.py` | Unit tests (3 test functions) |

## License

MIT
