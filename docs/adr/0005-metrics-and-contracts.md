# ADR 0005: Metrics and contracts
Status: Proposed. JSON Schema for case and result records; deterministic metrics remain authoritative for schema/citation/tool compliance. Ragas/Phoenix metrics complement rather than replace them.

## Implementation record (FDAI-02, first slice)

Owner decisions of 25 December 2026, implemented in `src/fdai_eval/`:

- Mandatory checks (schema, citation validity, tool policy, approval refusals, required refusals) must pass 100%. A check with no applicable case fails the run.
- Quality scores have no fixed threshold. A measured run becomes a versioned baseline that the owner approves. Later runs may not fall below it. Unapproved, missing, malformed, stale and mismatched baselines are refused.
- Schemas are versioned (`MAJOR.MINOR`). Old records are read by their pinned version. A breaking change needs owner approval first.
- The published `contracts/dataset.schema.json` is unchanged. Strict schemas live in `src/fdai_eval/schemas/` and every case must still satisfy the published contract.
- Ragas, Phoenix and OpenTelemetry are optional and never decide safety.
- Ragas and Phoenix extras are deferred until fixed releases exist: orjson 3.13.0 (PYSEC advisories, via Phoenix) and pillow 13.0.0 (CVE-2026-137940, via Ragas). The adapter port stays.

Status remains Proposed until the owner accepts the ADR.
