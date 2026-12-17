# LINE07 X08: merge card (sent to hub as DECISION-REQUEST 2026-12-13)

Card id proposal: `ofs-line07-x08-merge`. Send only after CI run 49044228072 (ci, wp/X08 26932a44) has `success` on
all four check legs. Attempt 1: ubuntu-latest, ubuntu-24.04-arm, macos-latest, default-install and identity `success`;
windows-latest lost its hosted runner after 4 h 08 min ("The hosted runner lost communication with the server", no
test result), rerun as attempt 2 of the same run (no push). codehealth is informational (debt ratchet fails on every
X08 run). Fill in the manifest commit and the Windows totals before sending.

## Facts for the card

- Head tested by CI: wp/X08 26932a44. Merge candidate: wp/X08 8c7c5051, the manifest commit on top of it
  (`evidence/X08/26932a44.../manifest.json`, status `tested`, not reviewed); delta from 26932a44 = that one file.
- CI 49044228072 per leg (scripts/check.sh, every step success): ubuntu 23658 passed 0 failed; arm 23626 passed 0
  failed; macOS 20387 passed 0 failed, including `test_x08cid2_dormant_heater_under_either_sign[k+4]` (the X08-CI3
  failure that card `ofs-line07-x08-f1-overshoot` addressed); default-install 20018 passed 0 failed; windows-latest (attempt 2, job 150929800038) 20180 passed 0 failed
  (4:52:36); identity success; mypy clean on 506
  files; 17 strict xfails on each leg, unchanged.
- Delta from the last tested manifest (95dcdb7d), triage 3.2c: 27 commits, 16 src files (+281 -87). Numerics:
  `numerics/newton.py` K03 §5.3 (c) exact-target landing (R-1085, card `ofs-line07-x08-cid-landing` A) and (d)
  crossing-tie landing (R-1086, card `ofs-line07-x08-f1-overshoot` A, D5 item 1). Firings: 0 in the coverage matrix,
  F0 and the X08 pins; 1 in main's Newton tests (G7 start 3, G7 summary identical). The rest: test and pin fixes
  (X08-CI1), a bit-identical extraction (X08-CID-1), typing only (X08-CI2), a registry re-pin (X08-CI3).
- Hashes: compiler_sha256 c90e4c92 -> d0028d83; registry_sha256 1f5d1fe6 -> 1b705c14 (tables byte-identical). No
  certificate, R0, bundle, replay or served-digest move; F0 9/9; coverage 132 triples, 50 VERIFIED, 82 refused,
  byte-identical.
- Where the full coverage table ran: Linux x86-64 with CoolProp (locally and CI ubuntu). Other legs run the cases
  without CoolProp only; the 39 non-CoolProp cases on the other legs are deferred to 0.8 (triage 3.2d).
- Merge conflicts with main (two, textual): `scripts/slice_e2e.py` (main c7c26a42 and X08 fixed the same /tmp leak;
  resolution: main's version, which keeps `slice_e2e.json`) and `docs/decision-register.md` (main's R-1084, X08's
  R-1085 and R-1086: keep all three in number order). Main's only non-docs change since the merge base is that script.

## Notes the user signs with option A

1. X08 is `tested`, not `reviewed` (reviewer pass at 39955c3f, must-fixes closed and judged; no human sign-off claimed).
2. Known limitations carried in the manifest: E-F5-5 in part (X08.A14, A15; strict xfails), 14 strict xfails named
   by finding, the decanter solve about 6.5 min (now PERF's P1-1), three 0.8 defaults from the ADR card.
3. codehealth (informational): debt over touched files 434 -> 1787, 41 failures (large files, brain functions,
   repo-layers violations in `methods/`, `units_v2/`, one import-cycle edge `units_v2.binding ->
   application.v2_compiled_run`). For a code-health pass after PERF; not a merge gate.
4. After the merge: wp/VR (V-1..V-3, card `ofs-line07-vr-amendments` A) and wp/PERF branch from main.

## Action texts (verbatim)

A: "Merge wp/X08 at 8c7c5051 into main with a merge commit, resolving the two textual conflicts as on the card
(scripts/slice_e2e.py: main's version; docs/decision-register.md: R-1084, R-1085, R-1086 all kept). This brings K03
§5.3 (c) exact-target landing (R-1085) and (d) crossing-tie landing (R-1086) to main, with the manifest delta from
95dcdb7d as stated, the full coverage table having run on Linux x86-64 only. Then run F0 (scripts/corpus_identity.py
--check) and tests/test_sl19_slice_e2e.py on main, push main once only if both pass, and delete the x08 worktree."

B: "Merge as in A and run the same checks, but do not push main now; push it together with the next merge (wp/VR)."

C: "Do not merge now; nothing is pushed."

Orchestrator recommends A: the push runs CI on the merged main on all four legs before VR and PERF build on it,
which is the cheapest check of the conflict resolution; B saves one CI run but leaves the resolution untested off
Linux until VR merges.
