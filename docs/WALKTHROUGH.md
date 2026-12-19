# Hands-on walkthrough: centralised logging that is safe, affordable and useful at 3 a.m.

Logs are only useful if (1) they do not leak secrets and personal data, (2) you can afford to keep them, (3) metrics built from them do not explode in cost, and (4) the right person is alerted when errors spike. This project handles each with a small tested module (`scrub`, `sampling`, `cardinality`) and the AWS pipeline: a Kinesis stream, an archive bucket with a lifecycle, a metric filter and an alarm.

Time: about 75 minutes. Python 3.11+ locally; Terraform 1.6+ and a lab AWS account for the cloud part.

---

## The pipeline

```
apps -> scrub (redact) -> sample (budget) -> Kinesis "central-logs" -> S3 archive (30 d Glacier, 365 d expire)
apps -> CloudWatch log group /apps/central (14 d) -> metric filter "level":"error" -> AppErrors
AppErrors > 50 per minute for 3 minutes -> alarm -> SNS incident-triage -> on-call
metrics labels -> clean_labels (bounded cardinality)
```

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/Centralized-Observability-Log-Streaming-Incident-Triage-Platform.git
cd Centralized-Observability-Log-Streaming-Incident-Triage-Platform
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. Scrub secrets and PII before logs leave the app (`obs/scrub.py`)

`scrub(line)` applies five regular expressions: email addresses, 13 to 16 digit card-like numbers (with spaces or dashes), `Bearer` tokens, AWS access key IDs (`AKIA...`), and `password=`, `secret:`, `api_key=` style pairs. Real outputs:

```text
user bob@example.com paid with 4111 1111 1111 1111  -> user [REDACTED:email] paid with [REDACTED:card]
Authorization: Bearer abcdef1234567890xyz           -> Authorization: [REDACTED:bearer]
key AKIAABCDEFGHIJKLMNOP used                        -> key [REDACTED:aws_key] used
login password=hunter2 ok                            -> login password=[REDACTED:password] ok
order 12345 shipped                                  -> order 12345 shipped      (short numbers untouched)
```

Remember the limits: regexes catch known shapes only. A card pattern also matches some long non-card numbers (false positives), and a secret in free text with no marker is not caught. The strongest defence is to **not log the data at all**; scrubbing is the safety net.

## Step 3. Control the volume (`obs/sampling.py`)

Debug and info lines can be 99 % of the cost. `Sampler(budget_per_sec)`: **errors, fatals and criticals are always kept**. Other lines are kept freely up to the budget per second; beyond it, only **1 in 10 of the excess** survives so the shape of traffic is preserved. Real run, budget 5, 30 info lines in one second:

```text
kept 7 of 30: lines 1,2,3,4,5 (within budget) and 15, 25 (every 10th excess line)
errors with budget 0 -> kept, always (and 3 of 3 "ERROR" at budget 1 kept)
budget 2, 5 lines in second 1 and 5 in second 2 -> 2 and 2 kept (the budget resets each second)
```

Sampling loses information by design; keep a trace ID on every line so you can still follow one request, and sample **before** the expensive step (shipping and indexing).

## Step 4. Keep metric labels bounded (`obs/cardinality.py`)

Each distinct label combination creates a separate time series. A label with a user ID or a raw URL means millions of series and a huge bill. `clean_labels(labels)` keeps only an allow-list (`service`, `env`, `level`, `route`, `status`, `region`) and normalises routes by replacing numeric segments and UUIDs with `:id` and dropping query strings. Real outputs:

```text
normalise_route('/users/42/orders/7?x=1')                          -> /users/:id/orders/:id
normalise_route('/v1/items/123e4567-e89b-12d3-a456-426614174000/view') -> /v1/items/:id/view
clean_labels({'service':'api','user_id':'u123','route':'/orders/99','status':200,'trace_id':'abc'})
  -> {'service': 'api', 'route': '/orders/:id', 'status': 200}
```

Per-user and per-trace data belongs in **logs and traces**, not metric labels.

## Step 5. The infrastructure (`terraform/main.tf`)

| Resource | Purpose |
|---|---|
| `aws_kinesis_stream.logs` | On-demand stream `central-logs`, 24 h retention: the central transport |
| `aws_s3_bucket.archive` | `log-archive-<account id>`, public access fully blocked |
| Lifecycle rule `tier-and-expire` | After 30 days move to Glacier, delete after 365 days (cost control and a retention policy) |
| `aws_cloudwatch_log_group.app` | `/apps/central`, 14 days retention |
| `aws_cloudwatch_log_metric_filter.errors` | Counts log events matching `"level":"error"` into metric `Central/AppErrors` (works when logs are JSON with that exact field) |
| `aws_sns_topic.triage` + email subscription | Destination for alerts (`alert_email` default is a placeholder; set yours and confirm the email) |
| Alarm `app-error-spike` | More than 50 errors per minute for 3 consecutive minutes |

Not included: the producers, a Firehose or consumer that moves Kinesis data to S3, encryption on the bucket and stream, and dashboards. Add a Firehose delivery stream (Kinesis source, S3 destination) to complete the archive path.

```powershell
aws sso login
cd terraform
terraform init
terraform validate
terraform plan -var alert_email=you@yourdomain.com -out tfplan
terraform apply tfplan
```

## Step 6. Trigger a real alert

```powershell
1..60 | ForEach-Object {
  aws logs put-log-events --log-group-name /apps/central --log-stream-name t1 --log-events "timestamp=$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()),message={\"level\":\"error\",\"msg\":\"test\"}"
}
```

(First create the stream: `aws logs create-log-stream --log-group-name /apps/central --log-stream-name t1`. Newer CLI versions need a sequence token only on old API behaviour; if a call fails, send events in one batch.) After about three minutes above the threshold, the alarm fires and you get an email.

## Exercises

1. Add a scrub pattern for your country's national ID format and test it on positive and negative samples.
2. Make `Sampler` deterministic per trace ID so a sampled request keeps all its lines.
3. Add the Firehose delivery stream and a partitioned (`dt=YYYY-MM-DD/`) S3 prefix.
4. Replace the e-mail alarm with an SNS to Slack or PagerDuty integration.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Metric stays at zero | Log lines are not JSON, or field spacing differs | Match the filter pattern to your real format |
| Alarm never fires on test | Threshold is more than 50 per minute for 3 minutes | Send more events or lower the threshold for testing |
| Card pattern redacts order IDs | Long digit strings | Tighten the regex (Luhn check) |

## Clean up

Empty the archive bucket, then `terraform destroy`.
