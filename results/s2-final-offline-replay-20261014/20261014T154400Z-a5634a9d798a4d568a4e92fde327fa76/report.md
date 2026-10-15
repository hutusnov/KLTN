Execution mode: **offline replay**. No runtime probes were executed.

# NetPolGuard TAM/OAM report

Status: **drift**; exit code: 1.

Coverage: 3/3 relations. Scope: declared plan, offline validation.

| Relation | Expected | Classification |
|---|---|---|
| control-to-api | deny | over-permission |
| frontend-to-api | deny | over-permission |
| outsider-to-api | deny | over-permission |

Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence.
