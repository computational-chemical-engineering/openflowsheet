# X09 decisions

Purpose: the DECISIONs of the X09 work orders on `wp/X09`, each isolated and reversible. Append-only.
Registration: `docs/derivations/X09-registration.md` (X09.A1-A17, X09.R1-R6; section 15 is the work-order table).

## X09-WO4 (reactor start design, `architect`, 2026-12-17)

Note: `docs/design/X09-reactor-start.md`. Probe evidence (28 single-point evaluations, script sha256
ab3a1686ff10d4c9…, argument lists, raw JSON, logs): `~/.cache/line07/x09-wo4-probes/`, jobs `x09-wo4-probe1` to
`-probe6` through `.claude/skills/line07/run.sh`.

- **X09-WO4-1** Start strategy: continuation in T_in from T_a = min(max(T_in, 653.15), 693.15) (S1 and S2 of v3 at the
  anchor inlet; adaptive steps of at most 20 K, each warm from the last), with one fixed-dt march at the request as the
  fallback for a refused step; profile `M01-S123C-v1`. Rejected: S1 with a larger count (1600 steps at 573.15 K end at
  ‖g‖ 1.67e-1 against 1.7e-1 at 400: the group solver's restore-best cycle, not slowness); the continuation without the
  fallback (refused at 593-613 K at all four probed W1 cold points); a cold march everywhere (125-135 s a point, and
  not v3 inside V5). Evidence: C + M `ok` at 4 of W1's 9 cold-face points (T_out 707-735 K), C `ok` at 2 of W2's 9 where
  S1 cycles at one of them; route differences ≤ 1.07e-7. Reversible by: a new profile id in a new variant (append-only).
- **X09-WO4-2** Runner placement: a new packaged script `adapters/pymrm/child_cont.py` that loads `child.py` by path
  under the hash literal 0d2c345f… (X02 note §5.6's pattern) and `CHILD_SCRIPTS = ("child.py", "child_cont.py")`, not an
  edit of `child.py`. Reason: v3's `runner_sha256` pins `child.py`; an edit supersedes v3 (handshake
  `environment_mismatch`), against registration §6 (4) and Q1's default (M05 and the loop stay on v3). This departs from
  §15 row 5's file column only. Alternative: edit `child.py` and supersede v3. Reversible by: moving the profile into
  `child.py` in a later variant, with v3 superseded on purpose.
- **X09-WO4-3** C steps use dt_init 1e-6 (S2's, the group's `DT_INIT_1D`). Alternative: 1e-2 (12-17 instead of 24-32
  pseudo-steps; 3-5 % of a point; same answers within 7.3e-8). Reversible by: a new profile id.
- **X09-WO4-4** C's step and count: max_step_K 20 (10 K steps cost the same per step and stop at the same T; 20 K
  halves their number), n = 0 if d == 0 else max(1, ceil((d − 1e-6)/20)); num_timesteps 100 per step (largest of 44
  accepted steps: 39). Alternative: S2's 400 (a refused step then costs about 80 s instead of 20 s). Reversible by: a
  new profile id.
- **X09-WO4-5** The fallback: one march per request, at the request's inlet, from the last accepted fields, fixed dt
  0.5, 4000 steps (accepted marches took 959-1577; dt 0.1 did not converge in 3000). Alternatives: a march at each
  refused step (up to four marches); a cold march at the request (faster, 1019 against 1260 steps at one point, but not
  connected to V5's state). Reversible by: a new profile id.
- **X09-WO4-6** v4's numbers: `timeout_s` = ceil10(max(120, 3 × slowest in-box `wall_s`, 1.5 × (6000 × largest measured
  s per pseudo-step + 2 × slowest certificate))) (M02 §14.5 D4's rule plus a worst-case-count term for its reason);
  `measured_path_independence_rel` = max(1.56e-8, DG1's largest difference). ADR 0070 D6's decade rule is not applied:
  v4 is not start-capable, and the probed route differences (up to 1.07e-7) are bounded by twice round 2's defect
  threshold, not by the start. Alternative: D4's rule alone. Reversible by: a new variant.
- **X09-WO4-7** WO5's run plan: each full run evaluates W1's 21, W2's 18 further and V5's 21 inlets (60); once, V5 under
  v3, and the 36 new inlets under v3 direct and under the cold-march evidence switch (`OFS_EVIDENCE_COLD_MARCH`); design
  gates DG0 (R3 bitwise), DG1 (route differences ≤ 1e-6), DG2 (no anchor refusal); a DG miss stops before registration
  and never changes §6's selection rule. Alternative: only the registered R1-R6 runs (start independence in the new
  region then unmeasured). Reversible by: dropping the single runs from `reactor_box.py`.
