# ADR 0059 — The evidence manifest's `work_package` admits the roadmap's package ids: an additive widening

**Status:** **Accepted, 2026-11-05** — its condition holds: the pattern was applied alone in `13eac60b` (with the
acceptance-2 unit check `test_work_package_pattern_widening_is_additive`), and `tests/test_evidence_manifests.py`
passes (410 passed) with every committed manifest unchanged and F0's `evidence/F0/ef1bf51a…/manifest.json` added
(`d0af0259`). Marked by the build lane. (Proposed 2026-11-05, design lane, `reviewer`, F0 ruling round D16; brief
`docs/briefs/F0-review.md`.) It became **Accepted** when the build lane has applied the pattern below in one isolated commit and recorded that
`tests/test_evidence_manifests.py` passes with every committed manifest unchanged and with F0's manifest
(`evidence/F0/<commit>/manifest.json`) added. The build lane marks it, as for ADRs 0050–0054.
**Author:** design lane (`reviewer`), review `docs/reviews/F0-review.md` (ruling 2).
**Change rule served:** plan §2.2 / `docs/interfaces-frozen.md` header: a widening of a frozen schema needs a
design-lane ADR. Precedent for an additive widening without a version move: ADR 0054 (and 0012, 0015, 0018, 0025).
**Register:** a new entry (next free R-number when committed) that **reverses the rejected alternative** of R-565 and
R-878 ("an ADR widening the pattern"), for the reasons under *What changed* below.

## Context (measured on `main` = `7783ec94`)

- `schemas/evidence-manifest.schema.json:21-24`: `"work_package": {"type": "string", "pattern":
  "^[PKTMSR][0-9]{2}[a-z]?$"}`. `tests/test_evidence_manifests.py:96` also requires the directory name
  `evidence/<work_package>/` to equal the field.
- ADR 0057 (Accepted by Frank, 2026-11-02) and `docs/roadmap/target-architecture.md` name the packages from 0.4 to 1.0:
  `F0`–`F8`; `X01`–`X26` with letter suffixes (`X07a`, `X07b`); and the named tracks `TX`, `MSG`, `ST`, `OPT`,
  `RRC`, `PrISMa` (roadmap dependency table, lines ~900–1000). None of them matches the pattern. `W1` is a design
  wave and `FB-04 (2)` is part of F5; neither carries a manifest.
- Precedent so far: each misfit got a fitting alias (R-565: `L01` → `S04`; `E01` → `S12`; R-878: `V03` → `S13`;
  ADR 0028: `M07a`). C-items carry no manifest (R-565).
- The schema's bytes enter no runtime identity: no module under `src/` reads it (it ships through the
  `_data/schemas` symlink), and no replay bundle, run manifest or release inventory hashes it.

## What changed since R-565 and R-878

Those rulings rejected a widening because the misfits were one-off labels, and an alias cost one line. The roadmap
now fixes more than forty package ids that do not fit, by Frank's acceptance. Aliasing each one would make every
evidence directory, check-id prefix and branch name of the next six releases differ from the id the authority
uses. That is a recurring cost and a standing source of mismatches. R-565's two objections still hold, and this ADR
respects them: the `L` and `C` letters stay out (no package/support-row ambiguity, and no one-digit C ids), and the two
other frozen schemas that share the old pattern are not touched.

## Decision

**D1.** `schemas/evidence-manifest.schema.json` `properties.work_package.pattern` becomes

```
^(?:[PKTMSR][0-9]{2}[a-z]?|F[0-9]|X[0-9]{2}[a-z]?|TX|MSG|ST|OPT|RRC|PrISMa)$
```

It is additive: every string the old pattern accepts, the first alternative accepts unchanged. It accepts `F0`–`F9`,
`X01`–`X99` with an optional lower-case letter, and the six named tracks. It still refuses `L01`, `C9`, `E01`,
`V03`, `W1`, `FB-04`, an empty string, lower-case-first ids, and angle-bracket placeholders.

**D2.** No version move and no other schema changes. `package_id` in the ledger schema and the model-manifest
schema keep `^[PKTMSR][0-9]{2}$`. If a roadmap package later needs either one (for example, F6's `std.*` model
manifests), its own design pass decides that, citing this ADR.

**D3.** A named track that is not in D1 gets its id by amending D1 (one alternative per id). It does not get a
generic upper-case pattern: a closed list keeps a mistyped id (`FO`, `MGS`) from passing as a package.

## Rejected alternatives

- *An alias for F0 (an `S`/`T` id), as R-565 and R-878 did.* It works for F0, but every later roadmap package
  would need the same alias. See *What changed*.
- *A generic shape (`^[A-Z][A-Za-z0-9]{1,7}$`).* It is simpler, but it admits `L01`, `C9` and typos. That reopens
  R-565's ambiguity objection, and it gives up the only check that a manifest names a package family.
- *Widening the ledger and model-manifest patterns too.* No package needs them yet. Freezing more surface than the
  blocker requires is what R-565 warned against.

## Acceptance evidence (the build lane records it)

1. `tests/test_evidence_manifests.py` passes, every committed manifest unchanged and F0's added.
2. A unit check that the new pattern accepts every id matching the old one (an exhaustive enumeration is cheap:
   6 × 100 × 27) and accepts `F0`, `X07a`, `MSG`, `PrISMa`, while it refuses `L01`, `C9`, `E01`, `W1`, `FB-04`, `f0`, `F10`.
3. No other file changes in the commit.

## Amendment 1 (2026-11-29, by D3): `V17C3`

D3 says a named track gets its id by amending D1, one alternative per id. The V17 campaign `v17-c3` (LINE07) is such a
track, and its evidence package is `V17C3`. The single alternative `|V17C3` is appended to
`properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after the `REL`
alternative of ADR 0074. The change is additive: every id the previous pattern accepts is still accepted, and no
other id is admitted (`V17`, `V17C`, `V17C4` and `V03` stay refused). It is applied in one isolated commit (subject
`V17C3-CO: work-package id V17C3 (ADR 0059 D3)`) with the pinned pattern string in
`tests/test_evidence_manifests.py` updated.

## Amendment 2 (2026-12-13, by D3): `VR`

The LINE07 verification-repairs package (V-1, V-2, V-3; ADR 0065 Amendment VR; branch `wp/VR`) is a named track not
in D1, and its evidence package is `VR`. The single alternative `|VR` is appended to
`properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after `|V17C3`. The
change is additive: every id the previous pattern accepts is still accepted, and no other id is admitted (`V`, `VR1`,
`VRS` and `vr` stay refused). It is applied in one isolated commit (subject `VR-4: work-package id VR (ADR 0059 D3)`)
with the pinned pattern string in `tests/test_evidence_manifests.py` updated.

## Amendment 3 (2026-12-13, by D3): `PERF`

The LINE07 performance track (card `ofs-line07-perf-gate`, `docs/derivations/PERF-plan.md`) is a named track, and its
evidence package is `PERF` (`evidence/PERF/<commit>/`, PERF-plan §3.6 and §8). The single alternative `|PERF` is
appended to `properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after
Amendment 2's `|VR` (renumbered from 2 when wp/VR and wp/PERF met in the merge of main into wp/PERF, 2026-12-15). The change is additive: every id the previous pattern accepts is still accepted, and no other
id is admitted (`PER`, `PERF1` and `perf` stay refused). It is applied in one isolated commit (subject
`PERF-1: work-package id PERF (ADR 0059 D3)`) with the pinned pattern string in `tests/test_evidence_manifests.py`
updated. Build-lane application of D3 (DECISION PERF-1-11 in `docs/PERF_DECISIONS.md`); revertible by that commit.

## Amendment 4 (2026-12-16, by D3): `RR`

The LINE07 Rachford-Rice package (`docs/RR_DECISIONS.md`, branch `wp/RR`) is a named track, and its evidence package is
`RR` (`evidence/RR/<commit>/`). The single alternative `|RR` is appended to `properties.work_package.pattern` in
`schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 3's `|PERF`. The change is additive: every id
the previous pattern accepts is still accepted, and no other id is admitted (`RR1` and `rr` stay refused). It is applied
in one isolated commit (subject `RR-close: work-package id RR (ADR 0059 D3)`) with the pinned pattern string in
`tests/test_evidence_manifests.py` updated. Build-lane application of D3 (DECISION RR-close-1 in
`docs/RR_DECISIONS.md`); revertible by that commit.

## Amendment 5 (2026-12-16, by D3): `STAB1`

The LINE07 fast-lane package STAB1 with FL1 and VS1 on one branch (`docs/STAB1_DECISIONS.md`, branch `wp/STAB1`, card
`ofs-line07-fastlane` A) is a named track, and its evidence package is `STAB1` (`evidence/STAB1/<commit>/`), covering
STAB1, FL1 and VS1. The single alternative `|STAB1` is appended to `properties.work_package.pattern` in
`schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 4's `|RR`. The change is additive: every id
the previous pattern accepts is still accepted, and no other id is admitted (`STAB`, `STAB2` and `stab1` stay refused).
It is applied in one isolated commit (subject `STAB1-close: work-package id STAB1 (ADR 0059 D3)`) with the pinned
pattern string in `tests/test_evidence_manifests.py` updated. Build-lane application of D3 (DECISION STAB1-close-1 in
`docs/STAB1_DECISIONS.md`), as RR-close-1 did for `RR`; revertible by that commit.

## Amendment 6 (2026-12-17, by D3): `POL` and `E0`

The LINE07 packages POL (the F0 diff and re-pin policy, `docs/POL_DECISIONS.md`, branch `wp/POL`) and E0 (cold-start
and import cost, E0-1 to E0-3 in `docs/PERF_DECISIONS.md`, branch `wp/E0`) are named tracks carried on one branch
(DECISION LINE07-POLE0-one-branch), and each has its own evidence package (`evidence/POL/<commit>/`,
`evidence/E0/<commit>/`). The alternatives `|POL` and `|E0` are appended, in that order, to
`properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 5's
`|STAB1`. The change is additive: every id the previous pattern accepts is still accepted, and no other id is admitted
(`POL1`, `pol` and `e0` stay refused). It is applied in one isolated commit (subject `POLE0-close: work-package ids POL
and E0 (ADR 0059 D3)`) with the pinned pattern string in `tests/test_evidence_manifests.py` updated; revertible by that
commit.

## Amendment 7 (2026-12-19, by D3): `W3`

The LINE07 package W3 (Seider's vinyl chloride process, registration `docs/derivations/W3-seider-vcm-registration.md`,
`docs/W3_DECISIONS.md`, branch `wp/W3`) has its own evidence package (`evidence/W3/<commit>/`). The alternative `|W3` is
appended to `properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after
Amendment 6's `|E0`. The change is additive: every id the previous pattern accepts is still accepted, and no other id is
admitted (`W1`, `W2`, `W31` and `w3` stay refused). It is applied in one isolated commit (subject `W3-close:
work-package id W3 (ADR 0059 D3)`) with the pinned pattern string in `tests/test_evidence_manifests.py` updated;
revertible by that commit.

## Amendment 8 (2026-12-19, by D3): `PERF-VCM`

The LINE07 work order PERF-VCM-a (card `ofs-line07-perf-vcm-1` A; brief `docs/briefs/LINE07-PERF-VCM-a.md`,
`docs/PERF-VCM_DECISIONS.md`, branch `wp/PERF-VCM`) has its own evidence package (`evidence/PERF-VCM/<commit>/`). The
alternative `|PERF-VCM` is appended to `properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`,
before `)$` and after Amendment 7's `|W3`. It is the first id with a hyphen, matching the branch name. The change is
additive: every id the previous pattern accepts is still accepted, and no other id is admitted (`PERF`, `PERF-VC` and
`perf-vcm` keep their previous verdicts). It was applied in the close-out commit c3d8905d (with
`PERF_VCM_ALTERNATIVE` in `tests/test_evidence_manifests.py`) rather than in an isolated commit; recorded here
afterwards by the orchestrator.

## Amendment 9 (2026-12-20, by D3): `F6WO6` (recorded) and `F6GAP`

`F6WO6`: the first capability-contract trial (card `ofs-line07-cap-pilot-1` A; record `docs/briefs/CAP-PILOT-F6WO6.md`,
branch `wp/F6WO6`) has its own evidence package (`evidence/F6WO6/<commit>/`). The alternative `|F6WO6` was appended
after Amendment 8's `|PERF-VCM` in the manifest commit 172adbce (with `F6WO6_ALTERNATIVE` in
`tests/test_evidence_manifests.py`) without its amendment; recorded here afterwards by the orchestrator (codex review
CAP-PILOT-2-R1 found the gap).

`F6GAP`: the second capability-contract trial (card `ofs-line07-cap-pilot-2` A; record `docs/briefs/CAP-PILOT-2.md`,
rulings `docs/derivations/F6GAP-rulings.md`, branch `wp/F6GAP`) has its own evidence package
(`evidence/F6GAP/<commit>/`). The alternative `|F6GAP` is appended after `|F6WO6`, before `)$`, in one isolated commit
with `F6GAP_ALTERNATIVE` in `tests/test_evidence_manifests.py`. Additive: every id the previous pattern accepts is
still accepted, and no other id is admitted (`F6`, `F6G`, `F6GAPS` and `f6gap` keep their previous verdicts).

## Amendment 10 (2026-12-21, by D3): `CH07`

The LINE07 code-health package CH07 (card `ofs-line07-codehealth` A; plan `docs/design/CH07-split-plan.md`,
`docs/CH07_DECISIONS.md`, branch `wp/CH07`) has its own evidence package (`evidence/CH07/<commit>/`). The alternative
`|CH07` is appended to `properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and
after `|F6WO6` (added with F6WO6's close-out commit 172adbce, PERF-VCM precedent, not recorded here before). The change
is additive: every id the previous pattern accepts is still accepted, and no other id is admitted (`CH0`, `CH071` and
`ch07` stay refused). It is applied in one isolated commit (subject `CH07-close: work-package id CH07 (ADR 0059 D3)`)
with the pinned pattern string in `tests/test_evidence_manifests.py` updated; revertible by that commit.

Merge note (2026-12-21, at the merge of `main` into `wp/F6GAP`): this amendment was written on `main` as Amendment 9
while Amendment 9 above (2026-12-20) stood on `wp/F6GAP`; it is renumbered 10, and in the merged pattern `|CH07`
follows Amendment 9's `|F6GAP` (`...|F6WO6|F6GAP|CH07)$`, with `CH07_ALTERNATIVE` after `F6GAP_ALTERNATIVE`).
Frozen evidence that cites "ADR 0059 Am9" for `CH07` means this amendment.

## Amendment 11 (2026-12-25, by D3): `INFRA-1`

The LINE08 package INFRA-1 (check commands and the pre-push command; branch `wp/INFRA-1`, merged 3ce6594f2) has its own
evidence package (`evidence/INFRA-1/<commit>/`). Its manifest reached `main` (2cb26d5f4) before this amendment, and CI on
`main` refused it (run 51726629331). The alternative `|INFRA-1` is appended to `properties.work_package.pattern` in
`schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 10's `|CH07`, with `INFRA1_ALTERNATIVE` in
`tests/test_evidence_manifests.py`. Additive: every id the previous pattern accepts is still accepted, and no other id is
admitted (`INFRA`, `INFRA-2` and `INFRA-11` stay refused).

## Amendment 12 (2026-12-27, by D3): `SCALE-B`

The LINE08 package SCALE-B (lockstep stability trials; branch `wp/SCALE-B`; `docs/design/D08-scale.md` section 6) has its
own evidence package (`evidence/SCALE-B/<commit>/`). The alternative `|SCALE-B` is appended to
`properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 11's
`|INFRA-1`, with `SCALEB_ALTERNATIVE` in `tests/test_evidence_manifests.py`. Additive: every id the previous pattern
accepts is still accepted, and no other id is admitted (`SCALE`, `SCALE-C` and `scale-b` stay refused).

## Amendment 13 (2026-12-30, by D3): `CH08`

The LINE08 package CH08 (repository code health above 9.0; branch `wp/CH08`; plan `docs/briefs/LINE08-CH08-A.md`) has its
own evidence package (`evidence/CH08/<commit>/`). The alternative `|CH08` is appended to
`properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 12's
`|SCALE-B`, with `CH08_ALTERNATIVE` in `tests/test_evidence_manifests.py`. Additive: every id the previous pattern
accepts is still accepted, and no other id is admitted (`CH0`, `CH09` and `ch08` stay refused).

## Amendment 14 (2027-01-01, by D3): `CMP-R12`

The package CMP-R12 (the registered comparisons of a steam cycle and of equilibrium reactors with IDAES and TESPy; branch
`wp/CMP-R12`; `docs/derivations/CMP-R12-registration.md`) has its own evidence package (`evidence/CMP-R12/<commit>/`).
The alternative `|CMP-R12` is appended to `properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`,
before `)$` and after Amendment 13's `|CH08`, with `CMPR12_ALTERNATIVE` in `tests/test_evidence_manifests.py`. Additive:
every id the previous pattern accepts is still accepted, and no other id is admitted (`CMP`, `CMP-R1`, `CMP-R13` and
`cmp-r12` stay refused).

## Amendment 15 (2027-01-02, by D3): `FIT`

The package FIT (solids, polymers and electrolytes against the version 2 formats; branch `wp/FIT`;
`docs/reviews/FIT-review.md`) has its own evidence package (`evidence/FIT/<commit>/`). The alternative `|FIT` is appended
to `properties.work_package.pattern` in `schemas/evidence-manifest.schema.json`, before `)$` and after Amendment 14's
`|CMP-R12`, with `FIT_ALTERNATIVE` in `tests/test_evidence_manifests.py`.
Additive: every id the previous pattern accepts is still accepted, and no other id is admitted (`FI`, `FITT` and `fit`
stay refused).
