# Centralized Observability, Log Streaming & Incident Triage Platform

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

```bash
pip install -r requirements-dev.txt && python -m pytest
cd terraform && terraform init -backend=false && terraform validate
```

## How to prove it works

- `pytest` covers each redaction pattern, label normalisation and sampling budget.
- `terraform validate`.

## Layout

```
src dirs   obs
terraform/  infrastructure
tests/      unit tests
```

## License

MIT
