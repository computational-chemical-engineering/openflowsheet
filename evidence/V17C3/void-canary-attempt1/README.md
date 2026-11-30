# v17-c3 canary attempt 1: void (card ofs-line07-v17c3-void401, the user, option A)

Run 2026-11-30 at C a43821a9 on Claude Code 2.1.283, before the token file held a valid setup-token token.
CAN-c1 and CAN-ii-e: `401 Invalid bearer token` before the first model call, `total_cost_usd` 0, recorded
`infrastructure_failure` `service_error`; CAN-ii-e-control (no token) passed. Void as a pre-model authentication
failure (registration erratum 2). Records copied unedited from `benchmarks/t07/v17/runs/canary/` (`runs/`, with
`runs.SHA256SUMS`); the ignored artifact files are held outside the repository, listed by hash in
`artifacts.SHA256SUMS` (the control's transcript carries the operator identifier by design; never committed).
Log: `docs/LINE07_DECISIONS.md` on main, 2026-11-30 entries "v17-c3 canaries, attempt 1" and "attempt 2".
