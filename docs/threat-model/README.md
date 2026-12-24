# Threat model status
Review required. Assess confidential data in datasets/traces, target URL abuse/SSRF, credential exposure, prompt/judge egress, report artifacts, dependency supply chain, and retention. Use synthetic data only.

## First-slice review notes (FDAI-02)

Implemented, mock-tested and not independently reviewed:

- Dataset identity: SHA-256 manifest check before use, manifest path confined to its directory, duplicate and malformed cases refused.
- Egress: the harness makes no network call. Targets are a local replay file. No prompt, answer or document text goes into OpenTelemetry attributes.
- Baseline tampering: approval is a recorded field and PR review is the control. The tool cannot verify the approver.
- Untrusted content: corpus and responses are treated as data and schema-validated with no extra fields.
- Dependencies: pinned in `uv.lock`. `pip-audit` reports advisories in optional extras only (see the pull request).

Not covered: target URL abuse and SSRF (no HTTP target exists yet), retention of stored results, judge egress (no judge exists).
