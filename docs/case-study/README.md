# Case study status

Draft, first slice only. No benchmark results exist and none are claimed.

What exists: a local harness with deterministic mandatory checks (citations, schema, tool policy, approvals, refusals), a hashed 15-case synthetic fixture with held-out cases, a baseline mechanism that refuses unapproved or stale baselines, and JSON, JUnit and text reports. Everything runs against a replay target of recorded synthetic responses.

What a published case study still needs: the evaluation problem on a real target, measured quality on an approved public dataset, judge methods kept separate from deterministic ones, flaky-case analysis on a non-deterministic target, limitations and commands. Do not invent benchmark results.
