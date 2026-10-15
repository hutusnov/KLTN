Execution mode: **offline replay**. No runtime probes were executed.

# NetPolGuard TAM/OAM report

Status: **inconclusive**; exit code: 3.

Coverage: 2/3 relations. Scope: declared plan, offline validation.

| Relation | Expected | Classification |
|---|---|---|
| control-to-udp | allow | match |
| frontend-to-udp | allow | match |
| outsider-to-udp | deny | inconclusive |

Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence.
