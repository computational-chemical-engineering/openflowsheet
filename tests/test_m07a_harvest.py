"""M07a.A50 (part): the alpha's harvest (V02 alpha release spec §5.2 MR-3 and MR-5, FD-α7).

The harvest covers every manifest under `evidence/`, T08's included (T08 Amendment R8 4): its 58
limitations and 2 non-pass checks are classified E/S/P/B with pointers like every other manifest's
(T08.A21's rule, `t08_support_matrix.check_a21`, run by `test_t08_w2_support_envelope.py`), and
`HARVEST_EXCLUDED` excludes no manifest at `C_α`: it names `evidence/M07a/`, M07a's own
manifest, which is written after `C_α` (R-320), and `evidence/M07/`, M07's own, which is written
after C′; both belong to the next harvest (R-485). Those assertions about `C_α`, C′ and the
0.2.0 tag stand as history. After 0.2.0 the next harvest (C4) reads M07a's three manifests and
M07's. At 0.3.0 `HARVEST_EXCLUDED` named `evidence/S13/`, S13's own manifest, written after 0.3.0's
C (R-911), as R-485 excluded M07's from 0.2.0's harvest. At 0.4.0 it names `evidence/REL040/`,
the 0.4 line's own package, written after C; S13's manifest is harvested. At 0.5.0 it names
`evidence/REL050/` and REL040's manifest is harvested (RP §5.2). At 0.5.1 (REL051, R-1069) it names
`evidence/REL051/` and REL050's manifest is harvested. At 0.6.0 (REL060, R-1070) it names
`evidence/REL060/` and REL051's manifest is harvested. At 0.7.0 (REL070) it names
`evidence/REL070/` and REL060's manifest is harvested. At 0.7.1 (REL071, R-1201) it names
`evidence/REL071/` and REL070's manifest is harvested. At 0.8.0 (REL080) it names
`evidence/REL080/` and REL071's manifest is harvested. The harvest's size is held equal to
`HARVEST_SIZE`, which M07a's manifest quotes at `C_α` (MR-5); a new manifest moves it, and this
test with it.

The envelope's id and release at `C_α` (MR-3's pin) and the matrix re-emitted after the pin are
WO-10's, at the cut.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterable

from conftest import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import t08_support_matrix as matrix  # noqa: E402

T08_MANIFEST = "evidence/T08/67c66d98587f23bd7dfe8da28a8facccc92da21e/manifest.json"
#: (manifests, limitations, non-pass checks) the harvest reads (MR-5). M07a's manifest quotes
#: (23, 316, 29) at `C_α`; main's M02 follow-up, M03, M04 and M05 manifests moved it at the alpha's
#: merge into main; S01's three manifests (`ea12548…`, `implemented`, 17 and 6; `a3eaf09…` and
#: `465240a…`, `tested`, 12 and 1 each), all kept as every package keeps its superseded manifests,
#: moved it at S01's merge; S02's manifests (`66377ba…`, `implemented`, 14 and 2; `1810dde…`,
#: `tested`, 13 and 1) move it on `wp/S02`; the post-0.2.0 harvest (C4, R-485's next harvest)
#: adds M07a's three manifests (24 and 18) and M07's at C′ (4 and 0); S04's manifest (`5c29fbf…`,
#: `tested`, 4 and 1) moves it on `wp/S04` (D1 R-565 (4)); S05's (`601e04f…`, `implemented`, 11
#: and 3) moves it on `wp/C10` (WO-S05-2); S05's re-take (`4ac00a0…`, `tested`, 10 and 1) moves it
#: on `wp/C10` (WO-S05-3); S06's manifest (`be4ea98…`, `implemented`, 14 and 3) and its re-take
#: after the review (`ad264a2…`, `tested`, 12 and 1) move it on `wp/C11`; S05's re-take with D08
#: (`da829aa…`, `tested`, 10 and 1) moves it on `wp/S05-wo4` (WO-S05-4); S05's packaging manifest
#: (`01cdeed…`, `tested`, 10 and 1) moves it on `wp/S05-pack` (WO-S05-5); S07's manifest
#: (`7bfab70…`, `tested`, 13 and 1) moves it on `wp/S07` (WO-S07-3); S03's manifests (`959131d…`,
#: `implemented`, 31 and 3; `930aad1…`, `tested`, 30 and 2) move it on `wp/S03` (WO-S03-6); S10's
#: manifest (`c4f3751…`, `tested`, 34 and 3) moves it on `wp/S10` (WO-S10-7); S10's second manifest
#: (`f974cc8…`, `tested`, 41 and 3) moves it again on `wp/S10` (WO-S10-7a); S10's third manifest
#: (`f6f27c3…`, `tested`, 47 and 3) moves it on `wp/S10` (WO-S10-8); S08's manifest (`6d7d1a6…`,
#: `tested`, 12 and 2) moves it on `wp/S08` (WO-5); S09's two manifests
#: (`4d4df08…` `tested`, 23 and 2, and the superseded `6ce5b62…`, 24 and 3)
#: move it on `wp/S09` (WO-S09-5b); S10-C's manifest (`8f38f96…`, `tested`, 14 and 2) moves it on
#: `wp/S10C` (WO-5), and its R-782 manifest (`2aedd25…`, `tested`, 16 and 2) on `wp/S10C` (WO-R4);
#: S08b's manifest (`acbd126…`, `tested`, 8 and 2) moves it on `wp/S08b` (WO-4); S11's manifest
#: (`01e72ca…`, `tested`, 35 and 3) moves it on `wp/S11` (WO-I2); E01's manifest, filed as S12
#: (`d87078a…`, `tested`, 13 and 5), moves it on `wp/E01` (WO-I1), and its review-fix manifest
#: (`02fc8d2…`, `tested`, 14 and 5) on `wp/E01` (the E01 review); E01b's manifest, filed as S12b
#: (`1fd2954…`, `tested`, 15 and 5), moves it on `wp/E01b` (design note §10.10.7); DOC's
#: manifest, filed as S14 (`03d8edb…`, `tested`, 5 and 0), moves it on `wp/DOC` (brief 2), and its
#: brief-2 manifest
#: (`dfd886c…`, `tested`, 7 and 0) on `wp/DOC`. V03's WO-1…WO-4 manifest, filed as S13a
#: (`0ce3748…`, `tested`, 7 and 1), moves it on `wp/V03` (brief 6). F0's manifest (`ef1bf51…`,
#: `tested`, 6 and 0) moves it on `wp/F0`, and its CI-fix re-take (`eba4bcb…`, `tested`, 5 and
#: 0) on `wp/F0`. ADR 0055's RP package, filed as S15 (`3e7ccf0…`, `implemented`, 6 and 2), moves
#: it on `wp/RP` (WO-R6c); its tested re-take at `fd28ff7…` (6 and 0) on `wp/RP` (WO-R7).
#: X05's WO-3 manifest (`42c84f1…`, `tested`, 6 and 4) moves it on `wp/X05` (WO-4), and its
#: WO-4 re-take (`7c8d05e…`, `tested`, 7 and 0). X10 inventory's manifest (`18d3464…`,
#: `tested`, 6 and 0) moves it on `wp/X10`; its review-fix manifest (`033f192…`, `tested`, 7
#: and 0) on `wp/X10`. WIT's manifest, filed as X10a (`dbf884a…`, `tested`, 6 and 0), moves it
#: on `wp/WIT`. S15a's manifest (`d7cb4db…`, `tested`, 5 and 0) moves it on `wp/S15a`.
#: X05a's manifest (`b43d94b…`, `tested`, 5 and 0) moved it on `wp/X05a`; MSG's manifest
#: (`b1a8235…`, `implemented`, 4 and 2) moves it on `wp/MSG` (MSG_DECISIONS D9-9); WO-12's
#: (`9c76b93…`, `implemented`, 5 and 1) moves it again (D12-6); its tested manifest
#: (`5e9274d…`, `tested`, 5 and 0) moves it on `wp/MSG`. X10b's manifest (`c57d449…`, `tested`,
#: 8 and 0) moves it on `wp/X10b`.
#: ADR 0070's X02 manifest (`2ab11b6…`, `tested`, 7 and 3) moves it on `wp/X02` (WO-7).
#: Its CI-green re-take (`d26bcd3…`, `tested`, 7 and 3) moves it again on `wp/X02`.
#: OPT's WO-7 manifest (`a46ea80…`, `implemented`, 5 and 3) moves it on `wp/OPT`.
#: OPT's CI-green re-take (`c1b9b12…`, `tested`, 5 and 1) moves it again on `wp/OPT`.
#: RRC's first manifest (`6b892b0…`, `tested`, 7 and 1) moves it on `wp/RRC`.
#: MSG's catalogue-ruling manifest (`1602f72…`, `tested`, 8 and 0) moves it on `main` (MSGp merge).
#: ST's first manifest (`4512251…`, `tested`, 5 and 1) moves it on `wp/ST`.
#: X04's manifest (`0f7d9b8…`, `tested`, 4 and 1) moves it on `wp/X04`.
#: S15b's (REL040 prep) manifest (`829aadf…`, `tested`, 5 and 1) moves it on `wp/REL040p`.
#: S13's manifest (`a3e508e…`, `tested`, 10 and 0), harvested for 0.4.0, moves it on `wp/REL040`.
#: F1's manifest (`ed4b059…`, `implemented`, 11 and 3) moves it on `wp/F1`.
#: S16's manifest (`ef91549…`, `tested`, 11 and 0) moves it on `wp/S16`.
#: S17's manifest (`3612749…`, `implemented`, 6 and 0) moves it on `wp/S17`.
#: S19's manifest (`17967cc…`, `implemented`, 6 and 0) moves it on `wp/S19`.
#: S19's second manifest (`4f9f2c3…`, `implemented`, 8 and 3) moves it on `wp/S19-ev`.
#: WITNF's manifest (X10c, `8067229…`, `implemented`, 3 and 0) moves it on `wp/WITNF`.
#: S19's third manifest (`e3e9552…`, `implemented`, 9 and 0) moves it on `wp/S19-ev2`.
#: X07a's manifest (`9773c36…`, `implemented`, 1 and 1) moves it on `wp/X07a`.
#: F3's manifest (`ebdff46…`, `implemented`, 5 and 1) moves it on `wp/F3`.
#: Its fix-round-3 move (`05ccf88…`, `implemented`, 5 and 0) moves it again on `wp/F3`.
#: Its fix-round-4 move (`361c620…`, `implemented`, 6 and 0) moves it again on `wp/F3`.
#: The merge of main (c4a91a75) into wp/F3 sums both moves (98, 1129) + (1, 6) + (1, 9).
#: S19's G-END manifest (`043879a…`, `tested`, 13 and 0) moves it on `wp/S19`.
#: The merge of main (d29f1a50) into wp/X07a sums both sides over c4a91a75's (99, 1138, 146):
#: X07a's (1, 1, 1) and F3's (1, 6, 0).
#: X07a's tested manifest (`bd0b7df…`, 3 and 0; the implemented one stays) moves it on `wp/X07a`.
#: int/0.5-r2 sums X07a's (2, 4, 1) over main ceb38cec's (101, 1157, 146).
#: X01's tested manifest (`a0e4c54…`, 4 limitations, 0 checks) on `wp/X01`: (1, 4).
#: Its moved manifest (`bbbca49…`, 4 limitations, 0 checks; the a0e4c54 one stays) adds (1, 4).
#: int/0.5-r2 adds X01's (2, 8, 0) to (103, 1161, 147).
#: REL040's manifest (`84c6654…`, `tested`, 3 and 0), harvested for 0.5.0, moves it on `wp/REL050`.
#: X32's manifest (`2725fa7…`, `implemented`, 1 and 0) moves it on `wp/X32`.
#: wp/REL051 adds X32's (1, 1, 0) to (106, 1172, 147).
#: REL050's manifest (`0a800e6…`, `tested`, 3 and 0), harvested for 0.5.1, moves it on `wp/REL051`.
#: F2's manifest (`fb75c40…`, `tested`, 4 and 4) moves it on `wp/F2` (F2-WO8).
#: X06's tested manifest (`1a2782d…`, 4 limitations, 1 non-pass check) moves it on `wp/X06`.
#: X06-FR0 adds F2's (1, 4, 4) and X06's (1, 4, 1) to (108, 1176, 147) on `wp/X06` after the merge.
#: F8's manifest (`32981fb…`, `tested`, 4 and 3) moves it on `wp/F8` (F8-CO); the merge of `wp/F2`
#: into `wp/F8` (F8-FR0) holds both.
#: F8's manifest re-taken at the merge head (F8-FR item 9; `1867631…`, `tested`, 4 and 2; the
#: `32981fb…` one moves, as F2's and F3's did): measured (110, 1184, 153).
#: F8-FR1 (the merge of `wp/X06` into `wp/F8`) adds F8's (1, 4, 2) to X06-FR0's (110, 1184, 152).
#: REL051's manifest (`ee93468…`, `tested`, 3 and 0), harvested for 0.6.0, moves it on `wp/REL060`.
#: V17C3's tested manifest (`a3737ad…`, 5 limitations, 0 non-pass checks) moves it on `wp/V17C3`.
#: F4's tested manifest (cc82796, 7 limitations, 2 non-pass checks, SL-21) moves it.
#: F5's tested manifest (bc6bbfc, 10 limitations, 7 non-pass checks, SL-21) moves it.
#: F6's tested manifest (ab11af6, 11 limitations, 9 non-pass checks, SL-21) moves it.
#: F8's tested manifest (eca9f96, 7 limitations, 0 non-pass checks, SL-21) moves it.
#: X08's tested manifest (829d174, 16 limitations, 4 non-pass checks, X08 close-out) moves it.
#: X08-WO5 removes one of its limitations (the F-2 strict xfail): 15.
#: X08-M2's tested manifest (ff2b9b3a, 19 limitations, 4 non-pass checks) moves it.
#: X08-M3's tested manifest (95dcdb7d, 18 limitations, 3 non-pass checks) moves it.
#: X08's merge manifest (26932a44, 23 limitations, 3 non-pass checks; LINE07-X08-merged) moves it.
#: VR's manifest (7fbe3a61, `implemented`, 3 limitations; LINE07 VR-4) moves it.
#: VR's tested manifest (e841c340, 3 limitations, 0 non-pass checks; LINE07 VR-CI1) moves it.
#: PERF-1's manifest (8e405f27, 6 limitations, 2 non-pass checks) and PERF-2's (3e5620f1, 3
#: limitations, 1 non-pass check) move it.
#: PERF-2d's manifest (938e29e0, 4 limitations, 1 non-pass check) moves it.
#: PERF-2e's manifest (30f20a13, 4 limitations, 1 non-pass check) moves it.
#: PERF-6c's manifest (600a4d34, 3 limitations, 0 non-pass checks) moves it.
#: The merge of main (VR) into wp/PERF (2026-12-15) unites both; measured.
#: RR's manifest (f6abebb8, 3 limitations, 0 non-pass checks; LINE07 RR-close, 2026-12-16) moves it.
#: STAB1's manifest (633ac45a, 5 limitations, 2 non-pass checks: STAB1.A12, E-VS1-10.7's ambiguous
#: case; LINE07 STAB1-close, 2026-12-16) moves it.
#: POL's and E0's manifests (c39f3d97, 3 limitations each, 0 non-pass checks; LINE07 POLE0-close,
#: 2026-12-17) move it.
#: X10G's manifest (58875472, 3 limitations, 0 non-pass checks; LINE07 X10G-WO4, 2026-12-17)
#: moves it.
#: X11's manifest (0ecfa3e4, 7 limitations, 0 non-pass checks; LINE07 X11-WO5, 2026-12-17) moves it.
#: X09's manifest (e6778f68, 8 limitations, 0 non-pass checks; LINE07 X09-WO6, 2026-12-17) moves it.
#: X09's fix-round manifest (74ec881e, 7 limitations, 0 non-pass checks; LINE07 X09-FIX, 2026-12-18)
#: moves it.
#: The merge of main into wp/X09 (2026-12-18): base (132, 1346) + main's (2, 10) + X09's (2, 15).
#: PrISMa's tested manifest (0d7017a8, 9 limitations, 1 non-pass check: PRISMA.A21, blocked on WO4;
#: LINE07 PRISMA-WO5) moves it; the merge of `main` into `wp/PRISMA` adds both deltas over
#: 1698d8b9's (132, 1346, 193).
#: The merge of main 19626c66 into wp/PRISMA (2026-12-18): ccaee322's (134, 1356, 193) + main's
#: (2, 15, 0) + PrISMa's (1, 9, 1).
#: W3's tested manifest (20dd603f, 13 limitations, 0 non-pass checks; LINE07 W3-CLOSE,
#: 2026-12-19) moves it.
#: PERF-VCM's tested manifest (0eed0773, 4 limitations, 0 non-pass checks; LINE07 PERF-VCM-close,
#: 2026-12-19) moves it.
#: F6WO6's tested manifest (bc83ec7a, 8 limitations, 2 non-pass checks: E-F6-5, -6 not met; LINE07
#: capability-contract trial, 2026-12-20) moves it.
#: CH07's tested manifest (9530152f at the merged head 05113094, 4 limitations, 0 non-pass checks;
#: LINE07 CH07 close, CI 50714211303 fix-up, 2026-12-21) moves it.
#: F6GAP's tested manifest (f40c695c, 4 limitations, 0 non-pass checks; LINE07 CAP-PILOT-2 fix
#: round, 2026-12-21) moves it.
#: X17's manifest (874acc1c, 8 limitations, 0 non-pass checks; LINE07 X17-WO5, 2026-12-17) moves it.
#: X17's fix-round manifest (09e4ef56, 8 limitations, 1 non-pass check: X17.B1, reported not gated;
#: LINE07 X17-FIX, 2026-12-17) moves it.
#: X17's fix-round part 2 manifest (93f58df0, 8 limitations, 1 non-pass check: X17.B1; LINE07
#: X17-FIX2, 2026-12-18) moves it.
#: The merge of main 2d019182 into wp/X17 (X17-MM): main's (142, 1413, 196) + X17's (3, 24, 2)
#: over 1698d8b9's (132, 1346, 193).
#: X17's manifest at the merged head (8 limitations, 1 non-pass check: X17.B1; LINE07 X17-mergemain,
#: 2026-12-21) moves it.
#: F5's close-out manifest (1e44280c, 11 limitations, 3 non-pass checks: E-F5-2 not met, -3 partial,
#: -5 not met; LINE07 F5-WO6, 2026-12-22) moves it.
#: The merge of main c7d43871 into wp/F5-W3 (F5-MM): main's (146, 1445, 199) + F5's (1, 11, 3).
#: F5's manifest at the merged head (76212487, 10 limitations, 3 non-pass checks; LINE07 F5-MM,
#: 2026-12-22) moves it.
#: F4's close-out manifest (930d8c758, 10 limitations, no non-pass check; LINE07 F4-WO6,
#: 2026-12-22) moves it.
#: F6's close-out manifest (23fcbb3a1, 15 limitations, no non-pass check; LINE07 F6-WO9,
#: 2026-12-23) moves it.
#: REL060's manifest (`139a20e…`, `tested`, 3 and 0), harvested for 0.7.0, moves it on `wp/REL070`.
#: INFRA-1's manifest (57ebf1aac, 5 limitations, 1 non-pass check: INFRA-1.FULL; LINE08,
#: 2026-12-25) moves it.
#: X13's manifest (c5d223def, 7 limitations, no non-pass check; LINE08 X13-CLOSE, 2026-12-25)
#: and REL070's (`60a3cd7…`, `tested`, 3 and 0; with wp/REL071) move it.
#: F7's manifest (741611293, 7 limitations, 3 non-pass checks: F7.EXITS, F7.CLOSING-RUN,
#: F7.GENERATORS; LINE08 F7-WO9, 2026-12-26) moves it.
#: X07b's tested manifest (9fb46de5, 7 limitations, 2 non-pass checks: G7 on macOS arm64 and
#: Windows; X07B-6) moves it, on main's with F7 (X07B-MRG).
#: X07b's second manifest (0f817d499, 7 limitations, every check passes; the merge head) moves it.
#: SCALE-B's manifest (15df50b47, 6 limitations, every check passes) moves it.
#: X07b's third manifest (6034e8cb5, the reactor on four platforms, 8 limitations, every check
#: passes; LINE08 X07B-10) moves it.
#: TX's manifest (f9c1b2a43, 6 limitations, 1 non-pass check: TX.GENERATORS; re-taken after ADR
#: 0083 Amendment 2 was accepted) moves it.
#: CH08's manifest (cf5efae1c, 6 limitations, every check passes) moves it.
#: REL071's manifest (`2944a87…`, `tested`, 3 and 0), harvested for 0.8.0, moves it.
#: CMP-R12's manifest (682e6db50, 6 limitations, every check passes) moves it.
#: CMP-R12-FIX1's manifest (bcfa6c84c, 6 limitations, every check passes) moves it.
#: FIT's manifest (5b5b16945, 6 limitations, every check passes) moves it.
#: X27's manifest of WO1 and WO2 (04e5bc0d5, 9 limitations, every check passes) moves it.
#: X27's manifest of WO3 and WO4 (243bacc46, 10 limitations, 1 non-pass check: G9.PLATFORMS) moves
#: it.
#: X28F's manifest (62b9c9c73, 10 limitations, every check passes) moves it.
HARVEST_SIZE = (168, 1606, 213)
#: The 0.2.0 release candidate C′ (M07 spec §25, R-485).
C_PRIME = "ce993651ce37c1343e771b276160bd6623e43500"
#: The commit tagged v0.2.0.
TAG_0_2_0 = "5c82b4cc40dd4fefd3dbce45352910006e5dee13"
#: 0.3.0's release candidate C (V03 spec §4) and S13a's manifest, harvested (R-911).
C_0_3_0 = "a3e508e35fc5451fe56fa7b70941621992d35b50"
S13A_MANIFEST = "evidence/S13a/0ce3748a7a473950a295e2668201fb96c44d0ec1/manifest.json"
#: What the post-0.2.0 harvest adds per directory: (manifests, limitations, non-pass checks).
DEFERRED_BY_R485 = {"evidence/M07a/": (3, 24, 18), "evidence/M07/": (1, 4, 0)}


def _kinds(keys: Iterable[tuple[str, str]]) -> Counter[str]:
    """How many `limitations[i]` and `checks[i]` items `keys` holds."""
    return Counter(item.split("[")[0] for _, item in keys)


def _excluded_at(commit: str) -> tuple[str, ...]:
    """`HARVEST_EXCLUDED` as `scripts/t08_support_matrix.py` declares it at `commit`."""
    source = subprocess.run(
        ["git", "show", f"{commit}:scripts/t08_support_matrix.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    declared = re.search(r"^HARVEST_EXCLUDED: tuple\[str, \.\.\.\] = (.*)$", source, re.M)
    assert declared is not None, commit
    value = ast.literal_eval(declared.group(1))
    assert isinstance(value, tuple)
    return value


def _candidates() -> set[str]:
    """The commits named as `C_α`: the `## v0.2.0a1` heading's, once it is no longer pending,
    and the directory of every M07a manifest (`evidence/M07a/<C_α>/`)."""
    named = {path.parent.name for path in (REPO_ROOT / "evidence" / "M07a").glob("*/manifest.json")}
    text = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    heading = text[text.index("## v0.2.0a1") :].splitlines()[0]
    candidate = heading.split("`C_α` = `", 1)[1].split("`", 1)[0]
    if not candidate.startswith("[[PENDING: "):
        named.add(candidate)
    return named


def test_m07a_a50_nothing_is_excluded_from_the_harvest_at_c_alpha() -> None:
    """R-320, R-485: at C′ the exclusion is M07a's directory and at the 0.2.0 tag M07a's and M07's,
    and no manifest of a candidate is under it — none in the working tree before the cut, none in
    `C_α`'s tree under `evidence/M07a/` after it, none in C′'s tree under `evidence/M07/`. The
    working tree's exclusion (empty after 0.2.0, C4) excludes exactly what it names."""
    assert _excluded_at(C_PRIME) == ("evidence/M07a/",)
    assert _excluded_at(TAG_0_2_0) == ("evidence/M07a/", "evidence/M07/")
    manifests = set(matrix._manifests())
    excluded = {path for path in manifests if path.startswith(matrix.HARVEST_EXCLUDED)}
    assert manifests - excluded == {path for path, _ in matrix.harvest_items()}
    candidates = _candidates()
    if not candidates:
        assert excluded == set()
    for candidate in sorted(candidates):
        listed = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", candidate, "--", "evidence/M07a/"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        assert listed == "", (candidate, listed)
    listed = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", C_PRIME, "--", "evidence/M07/"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert not [path for path in listed.splitlines() if path.endswith("/manifest.json")], listed


def test_c4_the_post_0_2_0_harvest_reads_m07a_and_m07() -> None:
    """R-485's next harvest (C4): nothing is excluded, and every item of the manifests R-485
    deferred is in the harvest and classified once in the envelope. Only REL080's own directory is
    excluded at 0.8.0 (0.7.1 excluded `evidence/REL071/`, 0.7.0 `evidence/REL070/`, 0.6.0
    `evidence/REL060/`, 0.5.1 `evidence/REL051/`, 0.5.0 `evidence/REL050/`, 0.4.0
    `evidence/REL040/`; 0.3.0 `evidence/S13/`, R-911)."""
    assert matrix.HARVEST_EXCLUDED == ("evidence/REL080/",)
    items = matrix.harvest_items()
    classified = [(entry["manifest"], entry["item"]) for entry in matrix.load()["harvest"]]
    for directory, size in DEFERRED_BY_R485.items():
        deferred = {key for key in items if key[0].startswith(directory)}
        kinds = _kinds(deferred)
        found = (len({path for path, _ in deferred}), kinds["limitations"], kinds["checks"])
        assert found == size, directory
        assert all(classified.count(key) == 1 for key in deferred), directory


def test_r911_s13s_manifest_is_excluded_and_nothing_else() -> None:
    """R-911: 0.3.0's C holds no file under `evidence/S13/`; the exclusion removes only S13's own
    manifests (`evidence/S13/<40 hex>/manifest.json`); S13a's manifest is still harvested."""
    listed = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", C_0_3_0, "--", "evidence/S13/"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert listed == "", listed
    excluded = [path for path in matrix._manifests() if path.startswith(matrix.HARVEST_EXCLUDED)]
    assert all(
        re.fullmatch(r"evidence/REL080/[0-9a-f]{40}/manifest\.json", path) for path in excluded
    )
    harvested = {path for path, _ in matrix.harvest_items()}
    assert S13A_MANIFEST in harvested
    # 0.4.0's harvest takes S13's manifest, which 0.3.0's excluded (R-911).
    assert any(path.startswith("evidence/S13/") for path in harvested)
    # 0.5.0's harvest takes REL040's manifest, which 0.4.0's excluded (RP §5.2).
    assert any(path.startswith("evidence/REL040/") for path in harvested)
    # 0.5.1's harvest takes REL050's manifest, which 0.5.0's excluded (RP §5.2, R-1069).
    assert any(path.startswith("evidence/REL050/") for path in harvested)
    # 0.6.0's harvest takes REL051's manifest, which 0.5.1's excluded (RP §5.2, R-1070).
    assert any(path.startswith("evidence/REL051/") for path in harvested)
    # 0.7.0's harvest takes REL060's manifest, which 0.6.0's excluded (RP §5.2).
    assert any(path.startswith("evidence/REL060/") for path in harvested)
    # 0.7.1's harvest takes REL070's manifest, which 0.7.0's excluded (RP §5.2).
    assert any(path.startswith("evidence/REL070/") for path in harvested)
    # 0.8.0's harvest takes REL071's manifest, which 0.7.1's excluded (RP §5.2).
    assert any(path.startswith("evidence/REL071/") for path in harvested)


def test_m07a_a50_t08s_manifest_is_harvested_in_full() -> None:
    items = {key for key in matrix.harvest_items() if key[0] == T08_MANIFEST}
    assert _kinds(items) == Counter({"limitations": 58, "checks": 2})
    harvest = matrix.load()["harvest"]
    classified = {(entry["manifest"], entry["item"]) for entry in harvest}
    assert items <= classified


def test_m07a_a50_the_harvest_size_is_the_quoted_one() -> None:
    items = matrix.harvest_items()
    kinds = _kinds(items)
    found = (len({path for path, _ in items}), kinds["limitations"], kinds["checks"])
    assert found == HARVEST_SIZE
    assert len(matrix.load()["harvest"]) == sum(HARVEST_SIZE[1:])
