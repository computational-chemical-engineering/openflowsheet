"""M07a.A37: the alpha's step 8, the surface chain of V02 alpha release spec §5.3 (MR-1, MR-6).

`scripts/m07a_rc.py` composes the chain; this module runs it on the served tool list (items 1–4)
with §5.3's negative controls (i)–(iv), and holds the script's registered values equal to their
sources. G16-b, the step's other half, runs in the RC job only (40 reference runs).

On `main` the chain has three links: c_3 (R-295, M04's `surrogate_study` job kind) was registered at
the alpha's merge (R-457). MSG adds c_4 (R-934, ADR 0058's `RunResult.failure`; MSG-G10), X02
c_5 (R-950, ADR 0070's `solve_body.warm_start`), OPT c_6 (R-960, ADR 0071's `optimize` job
operation, `validate`'s `optimization` member and the two description texts it changed; OPT D-51,
D-59, D-87), and ST c_7 (R-1000, ADR 0068's `get_stream_table` tool; ST G12). Every control
first asserts that the unmodified served list passes, so no control passes merely because the
chain already fails. The released 0.2.0a1's step 8 (two links) is
read from its committed record at `C_α²`, not re-run (`test_m07a_a37_the_released_step_8_record`).
"""

from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from collections.abc import Iterator
from typing import Any

import pytest
import yaml
from conftest import PUBLIC_ROOT, REPO_ROOT
from f7_fixd_schema_support import FIXD_DESCRIPTIONS, pre_fixd_text
from tx_signed_schema_support import TX_SIGNED_DESCRIPTIONS, pre_wo17_text

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import m07a_rc  # noqa: E402
import t08_rc  # noqa: E402

M02_MANIFEST = (
    REPO_ROOT / "evidence" / "M02" / "ba90619c62329165a21731fdff01ebc9c7203287" / "manifest.json"
)
REVIEW = "src/openflowsheet/application/bindings/descriptions/REVIEW.json"
#: `C_α²`, the candidate 0.2.0a1 was tagged from (spec Amendment 3 §19.1, R-370).
C_ALPHA_2 = "cc73219a77f6a54579c8acb151ed6fae228c8a4c"
ALPHA_SURFACE = (
    REPO_ROOT / "evidence" / "M07a" / C_ALPHA_2 / "rc" / "surface" / "rc-alpha-surface.json"
)
REGISTER = REPO_ROOT / "docs" / "decision-register.md"
(
    L0,
    L1,
    L2,
    L3,
    L4,
    L5,
    L6,
    L7,
    L8,
    L9,
    L10,
    L11,
    L12,
    L13,
    L14,
    L15,
    L16,
    L17,
    L18,
    L19,
    L20,
    L21,
    L22,
    L23,
    L24,
    L25,
    L26,
    L27,
    L28,
    L29,
    L30,
    L31,
    L32,
) = m07a_rc.LINKS


@pytest.fixture
def served() -> Iterator[list[dict[str, Any]]]:
    pytest.importorskip("mcp")
    yield m07a_rc.served_tools()


def _wo8(served: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """F7-WO8's served list: `served` without the links of TX, of X07b and of F7-FIX-D."""
    return m07a_rc.strip_f7_text(m07a_rc.strip_f7_documents(_fixd(served)))


def _fixd(served: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """F7-FIX-D's served list: `served` without TX's links and X07b's."""
    return m07a_rc.strip_x07b(_c29(served))


def _c29(served: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """X07b's served list: `served` without TX's four links."""
    return m07a_rc.strip_tx_scenario(
        m07a_rc.strip_tx_text(m07a_rc.strip_tx_read(m07a_rc.strip_tx_signed(served)))
    )


def _wo8_texts() -> dict[str, str]:
    """The description files, `get_artifact.md` as before c_33, `submit_run.md` as F7-WO7b wrote
    it."""
    texts = m07a_rc.description_texts()
    signed = {name: pre_wo17_text(name) for name in TX_SIGNED_DESCRIPTIONS}
    return texts | signed | {name: pre_fixd_text(name) for name in FIXD_DESCRIPTIONS}


def assert_the_unmodified_list_passes(served: list[dict[str, Any]]) -> None:
    """A control's precondition: the chain holds on the list before the control modifies it."""
    assert m07a_rc.first_failure(m07a_rc.chain(copy.deepcopy(served))) is None


def test_m07a_a37_the_chain_holds_on_the_served_list(served: list[dict[str, Any]]) -> None:
    rows = m07a_rc.chain(served)
    assert [(r["item"], r["link"]) for r in rows] == [
        (1, "c_33"),
        (2, "c_33"),
        (2, "c_32"),
        (2, "c_31"),
        (2, "c_30"),
        (2, "c_29"),
        (2, "c_28"),
        (2, "c_27"),
        (2, "c_26"),
        (2, "c_25"),
        (2, "c_24"),
        (2, "c_23"),
        (2, "c_22"),
        (2, "c_21"),
        (2, "c_20"),
        (2, "c_19"),
        (2, "c_18"),
        (2, "c_17"),
        (2, "c_16"),
        (2, "c_15"),
        (2, "c_14"),
        (2, "c_13"),
        (2, "c_12"),
        (2, "c_11"),
        (2, "c_10"),
        (2, "c_9"),
        (2, "c_8"),
        (2, "c_7"),
        (2, "c_6"),
        (2, "c_5"),
        (2, "c_4"),
        (2, "c_3"),
        (2, "c_2"),
        (2, "c_1"),
        (3, None),
    ]
    assert m07a_rc.first_failure(rows) is None, rows
    assert rows[-2]["found"] == t08_rc.R133_DESCRIPTIONS_SHA256
    texts = m07a_rc.description_texts()
    assert m07a_rc.description_problems(m07a_rc.texts_before_links(texts)) == []
    assert m07a_rc.served_texts_are_the_files(served, texts)


def test_m07a_a37_item_2_two_separate_strips_do_not_satisfy_the_chain(
    served: list[dict[str, Any]],
) -> None:
    """s_1 applied to the served list itself, not to s_2's output, does not give `D_0`; s_2 applied
    to the served list itself, not to s_3's output, does not give `D_1` (R-457, F2)."""
    assert m07a_rc.digest(m07a_rc.strip_a3_2(served)) != m07a_rc.D_0
    assert m07a_rc.digest(m07a_rc.strip_m02(served)) != L0.digest


def test_m07a_a37_control_i_a_member_added_to_another_tools_output_schema(
    served: list[dict[str, Any]],
) -> None:
    assert_the_unmodified_list_passes(served)
    (tool,) = [t for t in served if t["name"] == "get_project"]
    tool["outputSchema"]["properties"]["probe"] = {"type": "string"}
    rows = m07a_rc.chain(served)
    assert m07a_rc.first_failure(rows) == "c_33 (R-1461)"
    assert [r["pass"] for r in rows[:28]] == [False] * 28


def one_member_too_many(strip: Any) -> Any:
    """`strip`, followed by deleting `get_project.outputSchema.properties.head`."""

    def too_many(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
        stripped = strip(tools)
        (tool,) = [t for t in stripped if t["name"] == "get_project"]
        del tool["outputSchema"]["properties"]["head"]
        return stripped

    return too_many


def test_m07a_a37_control_ii_s_m_strips_one_member_too_many(
    served: list[dict[str, Any]],
) -> None:
    assert_the_unmodified_list_passes(served)
    too_many = one_member_too_many(m07a_rc.strip_m04)
    links = (
        L0,
        L1,
        m07a_rc.Link("c_3", "R-295", too_many, L2.digest),
        L3,
        L4,
        L5,
        L6,
        L7,
        L8,
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert all(row["pass"] for row in rows[:23])
    assert m07a_rc.first_failure(rows) == "c_3 (R-295)"


def test_m07a_a37_control_ii_prime_an_inner_link_strips_one_member_too_many(
    served: list[dict[str, Any]],
) -> None:
    assert_the_unmodified_list_passes(served)
    too_many = one_member_too_many(m07a_rc.strip_m02)
    links = (
        L0,
        m07a_rc.Link("c_2", "R-234", too_many, L1.digest),
        L2,
        L3,
        L4,
        L5,
        L6,
        L7,
        L8,
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert all(row["pass"] for row in rows[:24])
    assert m07a_rc.first_failure(rows) == "c_2 (R-234)"


def test_m07a_a37_control_iii_one_byte_of_another_description_changed() -> None:
    texts = m07a_rc.description_texts()
    texts["list_jobs"] = texts["list_jobs"].replace(".", ",", 1)
    problems = m07a_rc.description_problems(m07a_rc.texts_before_links(texts))
    assert len(problems) == 1
    assert problems[0].startswith("list_jobs.md: ")


def test_m07a_a37_control_iv_elements_left_in_place(served: list[dict[str, Any]]) -> None:
    assert_the_unmodified_list_passes(served)
    links = (
        m07a_rc.Link("c_1", "R-192", lambda tools: tools, L0.digest),
        *(
            L1,
            L2,
            L3,
            L4,
            L5,
            L6,
            L7,
            L8,
            L9,
            L10,
            L11,
            L12,
            L13,
            L14,
            L15,
            L16,
            L17,
            L18,
            L19,
            L20,
            L21,
            L22,
            L23,
            L24,
            L25,
            L26,
            L27,
            L28,
            L29,
            L30,
            L31,
            L32,
        ),
    )
    rows = m07a_rc.chain(served, links)
    assert [r["pass"] for r in rows[:26]] == [True] * 26
    assert m07a_rc.first_failure(rows) == "c_1 (R-192)"


def test_m07a_a37_registered_values_equal_their_sources() -> None:
    import test_t08_w2_surface_digest as surface

    assert m07a_rc.LINKS[0].digest == surface.M06_A3_SERVED_SHA256
    assert m07a_rc.V17_C2_FILE_SHA256 == surface.V17_C2_FILE_SHA256
    assert m07a_rc.CHANGED == surface.CHANGED
    assert m07a_rc.D_0 == surface.T08_DESCRIPTIONS_SHA256
    manifest = json.loads(M02_MANIFEST.read_text(encoding="utf-8"))
    measured = manifest["checks"][0]["value"]["mcp_tool_list"]
    assert m07a_rc.LINKS[1].digest == measured["served_sha256"]
    assert measured["without_m02_sha256"] == m07a_rc.LINKS[0].digest
    released = json.loads(
        subprocess.run(
            ["git", "show", f"{PUBLIC_ROOT}:{REVIEW}"],
            cwd=REPO_ROOT,
            capture_output=True,
            check=True,
        ).stdout
    )
    for name, sha256 in m07a_rc.R133_FILE_SHA256.items():
        assert released["operations"][name]["sha256"] == sha256


def test_m07a_a37_link_c_3_is_r_295s_strip_and_r_457s_digest(
    served: list[dict[str, Any]],
) -> None:
    from m04_schema_support import without_m04

    assert m07a_rc.strip_m04(served) == without_m04(copy.deepcopy(served))
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-457 ")
    entry = register[start : register.index("\n## R-", start + 1)]
    assert L2.digest in entry


def test_m07a_a37_the_released_step_8_record() -> None:
    """0.2.0a1's step 8 at `C_α²`, read rather than re-run: two links, passed (R-457, AM-18)."""
    record = json.loads(ALPHA_SURFACE.read_text(encoding="utf-8"))
    assert record["passed"] is True
    assert record["first_failure"] is None
    assert [row["link"] for row in record["chain"]] == ["c_2", "c_2", "c_1", None]
    assert record["chain"][0]["found"] == L1.digest
    assert record["chain"][-1]["expected"] == m07a_rc.V17_C2_DIGEST


def test_m07a_a37_ci_dispatch_input_rc_alpha_selects_the_alphas_step_8() -> None:
    """The `rc_alpha` input runs steps 1–10 with the alpha's step 8; `rc` runs T08's, as before."""
    workflow = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text())
    inputs = workflow[True]["workflow_dispatch"]["inputs"]
    assert inputs["rc_alpha"]["type"] == "boolean"
    assert inputs["rc_alpha"]["default"] is False
    jobs = workflow["jobs"]
    for job in ("dist", "bundle-set", "rc-steps", "rc-ensemble"):
        assert "inputs.rc_alpha" in jobs[job]["if"], job
    assert jobs["clean-install"]["needs"] == "dist"
    assert jobs["bundle-replay"]["needs"] == "bundle-set"
    steps = {step.get("name"): step for step in jobs["rc-steps"]["steps"]}
    t08 = [s for s in steps.values() if "t08_rc.py surface" in s.get("run", "")]
    alpha = [s for s in steps.values() if "m07a_rc.py surface" in s.get("run", "")]
    assert len(t08) == len(alpha) == 1
    assert t08[0]["if"] == "always() && inputs.rc"
    assert alpha[0]["if"] == "always() && inputs.rc_alpha"


def test_msg_g10_link_c_4_is_msgs_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_4 (R-934): `without_msg` is the strip, and `D_4` the served digest the surface-digest
    test registers (MSG-G10), and R-976's register entry carries it (review Q5, M6; R-457's form).
    Frank's carry naming c_4 is a release-time item."""
    import test_t08_w2_surface_digest as surface
    from msg_schema_support import without_msg

    assert m07a_rc.strip_msg(served) == without_msg(copy.deepcopy(served))
    assert L3.digest == surface.MSG_SERVED_SHA256
    assert L4.digest == surface.X02_SERVED_SHA256
    assert L2.digest == surface.M04_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-976 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L3.digest in entry and L2.digest in entry


def test_msg_the_added_description_is_pinned_at_its_recorded_hash() -> None:
    """§5.3 item 4 with c_4 (ADR 0058 D7): `explain.md` is pinned at `REVIEW.json`'s hash, and one
    byte of it changed is caught as MSG's."""
    record = json.loads((REPO_ROOT / REVIEW).read_text(encoding="utf-8"))
    for name, sha256 in m07a_rc.MSG_FILE_SHA256.items():
        assert record["operations"][name]["sha256"] == sha256
    texts = m07a_rc.description_texts()
    texts["explain"] = texts["explain"].replace(".", ",", 1)
    (problem,) = m07a_rc.description_problems(m07a_rc.texts_before_links(texts))
    assert problem.startswith("explain.md: ") and " is not MSG's " in problem


def test_msg_g10_control_c_4_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_4 whose strip takes nothing out fails at c_3: `failure` reaches M04's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *(L0, L1, L2),
        m07a_rc.Link("c_4", "R-934", lambda tools: tools, L3.digest),
        *(
            L4,
            L5,
            L6,
            L7,
            L8,
            L9,
            L10,
            L11,
            L12,
            L13,
            L14,
            L15,
            L16,
            L17,
            L18,
            L19,
            L20,
            L21,
            L22,
            L23,
            L24,
            L25,
            L26,
            L27,
            L28,
            L29,
            L30,
            L31,
            L32,
        ),
    )
    rows = m07a_rc.chain(served, links)
    assert all(row["pass"] for row in rows[:21])
    assert m07a_rc.first_failure(rows) == "c_4 (R-934)"


def test_x02_link_c_5_is_x02s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_5 (R-950, ADR 0070): `without_x02` is the strip, `D_5` the served digest the surface-digest
    test registers, and R-950's register entry carries it with `D_4` (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from x02_schema_support import without_x02

    assert m07a_rc.strip_x02(served) == without_x02(copy.deepcopy(served))
    assert L4.digest == surface.X02_SERVED_SHA256
    assert L3.digest == surface.MSG_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-950 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L4.digest in entry and L3.digest in entry


def test_x02_control_c_5_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_5 whose strip takes nothing out fails at c_5: `warm_start` reaches MSG's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *(L0, L1, L2, L3),
        m07a_rc.Link("c_5", "R-950", lambda tools: tools, L4.digest),
        *(
            L5,
            L6,
            L7,
            L8,
            L9,
            L10,
            L11,
            L12,
            L13,
            L14,
            L15,
            L16,
            L17,
            L18,
            L19,
            L20,
            L21,
            L22,
            L23,
            L24,
            L25,
            L26,
            L27,
            L28,
            L29,
            L30,
            L31,
            L32,
        ),
    )
    rows = m07a_rc.chain(served, links)
    assert all(row["pass"] for row in rows[:20])
    assert m07a_rc.first_failure(rows) == "c_5 (R-950)"


def test_opt_link_c_6_is_opts_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_6 (R-960, ADR 0071; OPT design §4.13, G15): `without_opt` is the strip, `D_6` the served
    digest the surface-digest test registers, and R-960's register entry carries it with `D_5`
    (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from opt_schema_support import without_opt

    assert m07a_rc.strip_opt(served) == without_opt(copy.deepcopy(served))
    assert L5.digest == surface.OPT_SERVED_SHA256
    assert L4.digest == surface.X02_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-960 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L5.digest in entry and L4.digest in entry


def test_opt_control_c_6_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_6 whose strip takes nothing out fails at c_6: OPT's additions reach X02's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *(L0, L1, L2, L3, L4),
        m07a_rc.Link("c_6", "R-960", lambda tools: tools, L5.digest),
        *(
            L6,
            L7,
            L8,
            L9,
            L10,
            L11,
            L12,
            L13,
            L14,
            L15,
            L16,
            L17,
            L18,
            L19,
            L20,
            L21,
            L22,
            L23,
            L24,
            L25,
            L26,
            L27,
            L28,
            L29,
            L30,
            L31,
            L32,
        ),
    )
    rows = m07a_rc.chain(served, links)
    assert all(row["pass"] for row in rows[:3])
    assert m07a_rc.first_failure(rows) == "c_6 (R-960)"


def test_opt_control_c_6_restores_the_texts_only_with_the_strip(
    served: list[dict[str, Any]],
) -> None:
    """A c_6 that strips the schema members but leaves OPT's two description texts fails at c_6;
    item 4 on the served texts with only X04's two and F2's one undone names exactly those two
    files."""
    from f2_schema_support import F2_DESCRIPTIONS, pre_f2_text
    from opt_schema_support import OPT_DESCRIPTIONS, _without
    from x04_schema_support import X04_DESCRIPTIONS, pre_x04_text
    from x06_schema_support import X06_DESCRIPTIONS, pre_x06_text

    assert_the_unmodified_list_passes(served)
    links = (
        L0,
        L1,
        L2,
        L3,
        L4,
        m07a_rc.Link("c_6", "R-960", _without, L5.digest),
        L6,
        L7,
        L8,
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert all(row["pass"] for row in rows[:3])
    assert m07a_rc.first_failure(rows) == "c_6 (R-960)"
    texts = (
        _wo8_texts()
        | {name: pre_x04_text(name) for name in X04_DESCRIPTIONS}
        | {name: pre_f2_text(name) for name in F2_DESCRIPTIONS}
        | {name: pre_x06_text(name) for name in X06_DESCRIPTIONS}
    )
    problems = m07a_rc.description_problems(texts)
    assert sorted(p.split(".md:")[0] for p in problems) == sorted(OPT_DESCRIPTIONS)


def test_st_g12_link_c_7_is_sts_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_7 (R-1000, ADR 0068): `without_st` is the strip, `D_7` the served digest the surface-digest
    test registers (ST G12), `D_6` is what the strip leaves, and R-1000's register entry carries
    both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from st_schema_support import without_st

    assert m07a_rc.strip_st(served) == without_st(copy.deepcopy(served))
    assert L6.digest == surface.ST_SERVED_SHA256
    # X04's c_8, F1's c_9, F3's c_10, F2's c_11, X06's c_12, F8's c_13 and F5's c_14 postdate ST
    before_f2 = m07a_rc.strip_f2(
        m07a_rc.strip_x06(
            m07a_rc.strip_f8(
                m07a_rc.strip_f5(
                    m07a_rc.strip_f4(
                        m07a_rc.strip_f6(
                            m07a_rc.strip_f8_route(
                                m07a_rc.strip_x11(
                                    m07a_rc.strip_prisma(
                                        m07a_rc.strip_x17(
                                            m07a_rc.strip_f6_cycle(
                                                m07a_rc.strip_f7(
                                                    m07a_rc.strip_x13(
                                                        m07a_rc.strip_f7_runs(
                                                            m07a_rc.strip_f7_submit(
                                                                m07a_rc.strip_f7_checkpoint(
                                                                    _wo8(served)
                                                                )
                                                            )
                                                        )
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    before_x04 = m07a_rc.strip_x04(m07a_rc.strip_f1(m07a_rc.strip_f3(before_f2)))
    assert m07a_rc.digest(m07a_rc.strip_st(before_x04)) == L5.digest == surface.OPT_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1000 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L6.digest in entry and L5.digest in entry


def test_st_the_added_description_is_pinned_at_its_recorded_hash() -> None:
    """§5.3 item 4 with c_7 (R-1000, ADR 0068): `get_stream_table.md` is pinned at the hash
    `REVIEW.json` recorded at ST's merge, which is its pre-X04 copy's (X04's c_8 changed the file),
    and one byte of that copy changed is caught as ST's."""
    from x04_schema_support import pre_x04_text

    for name, sha256 in m07a_rc.ST_FILE_SHA256.items():
        assert hashlib.sha256(pre_x04_text(name).encode("utf-8")).hexdigest() == sha256
    texts = m07a_rc.texts_before_links(m07a_rc.description_texts())
    texts["get_stream_table"] = texts["get_stream_table"].replace(".", ",", 1)
    (problem,) = m07a_rc.description_problems(texts)
    assert problem.startswith("get_stream_table.md: ") and " is not ST's " in problem


def test_st_g12_control_c_7_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_7 whose strip takes nothing out fails at c_7: the tool reaches OPT's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *(L0, L1, L2, L3, L4, L5),
        m07a_rc.Link("c_7", "R-1000", lambda tools: tools, L6.digest),
        L7,
        L8,
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"] and rows[1]["pass"]
    assert m07a_rc.first_failure(rows) == "c_7 (R-1000)"


def test_x04_link_c_8_is_x04s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_8 (R-1010, ADR 0075, ADR 0019 Amendment 17): `without_x04` is the strip, `D_8` the served
    digest the surface-digest test registers, `D_7` is what the strip leaves, and R-1010's
    register entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from x04_schema_support import without_x04

    # F1's c_9, F3's c_10, F2's c_11, X06's c_12, F8's c_13 and F5's c_14 postdate X04
    before_f5 = m07a_rc.strip_f5(
        m07a_rc.strip_f4(
            m07a_rc.strip_f6(
                m07a_rc.strip_f8_route(
                    m07a_rc.strip_x11(
                        m07a_rc.strip_prisma(
                            m07a_rc.strip_x17(
                                m07a_rc.strip_f6_cycle(
                                    m07a_rc.strip_f7(
                                        m07a_rc.strip_x13(
                                            m07a_rc.strip_f7_runs(
                                                m07a_rc.strip_f7_submit(
                                                    m07a_rc.strip_f7_checkpoint(_wo8(served))
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    before_x06 = m07a_rc.strip_x06(m07a_rc.strip_f8(before_f5))
    before_f1 = m07a_rc.strip_f1(m07a_rc.strip_f3(m07a_rc.strip_f2(before_x06)))
    assert m07a_rc.strip_x04(before_f1) == without_x04(copy.deepcopy(before_f1))
    assert L7.digest == surface.X04_SERVED_SHA256
    assert m07a_rc.digest(m07a_rc.strip_x04(before_f1)) == L6.digest == surface.ST_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1010 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L7.digest in entry and L6.digest in entry


def test_x04_the_changed_descriptions_are_pinned_at_their_recorded_hash() -> None:
    """§5.3 item 4 with c_8 (R-1010): X04's two texts are the files `REVIEW.json` records, and
    `texts_before_links` undoes exactly those two, to the hashes the earlier links pinned."""
    from x04_schema_support import X04_DESCRIPTIONS

    record = json.loads((REPO_ROOT / REVIEW).read_text(encoding="utf-8"))
    texts = m07a_rc.description_texts()
    for name in X04_DESCRIPTIONS:
        found = hashlib.sha256(texts[name].encode("utf-8")).hexdigest()
        assert record["operations"][name]["sha256"] == found
    before = m07a_rc.texts_before_links(texts)
    undone = sorted(name for name in texts if before[name] != texts[name])
    from f2_schema_support import F2_DESCRIPTIONS
    from opt_schema_support import OPT_DESCRIPTIONS
    from x06_schema_support import X06_DESCRIPTIONS

    assert undone == sorted(
        {
            *X04_DESCRIPTIONS,
            *OPT_DESCRIPTIONS,
            *F2_DESCRIPTIONS,
            *X06_DESCRIPTIONS,
            *FIXD_DESCRIPTIONS,
            *TX_SIGNED_DESCRIPTIONS,
        }
    )
    assert m07a_rc.description_problems(before) == []


def test_x04_control_c_8_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_8 whose strip takes nothing out fails at c_8: X04's additions reach ST's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:7],
        m07a_rc.Link("c_8", "R-1010", lambda tools: tools, L7.digest),
        L8,
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_8 (R-1010)"


def test_x04_control_c_8_restores_the_texts_only_with_the_strip(
    served: list[dict[str, Any]],
) -> None:
    """A c_8 that strips the schema members but leaves X04's two description texts fails at c_8;
    item 4 on the served texts with only OPT's two and F2's one undone names exactly X04's two
    files."""
    from f2_schema_support import F2_DESCRIPTIONS, pre_f2_text
    from opt_schema_support import OPT_DESCRIPTIONS, pre_opt_text
    from x04_schema_support import X04_DESCRIPTIONS, _without
    from x06_schema_support import X06_DESCRIPTIONS, pre_x06_text

    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:7],
        m07a_rc.Link("c_8", "R-1010", _without, L7.digest),
        L8,
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_8 (R-1010)"
    texts = (
        _wo8_texts()
        | {name: pre_opt_text(name) for name in OPT_DESCRIPTIONS}
        | {name: pre_f2_text(name) for name in F2_DESCRIPTIONS}
        | {name: pre_x06_text(name) for name in X06_DESCRIPTIONS}
    )
    problems = m07a_rc.description_problems(texts)
    assert sorted(p.split(".md:")[0] for p in problems) == sorted(X04_DESCRIPTIONS)


def test_f1_link_c_9_is_f1s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_9 (R-1030, ADR 0060 D11, ADR 0019 Amendment 7): `without_f1` is the strip, `D_9` the
    served digest the surface-digest test registers, `D_8` is what the strip leaves, and R-1030's
    register entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from f1_schema_support import without_f1

    # F3's c_10, F2's c_11, X06's c_12, F8's c_13 and F5's c_14 postdate F1
    before_f3 = m07a_rc.strip_f3(
        m07a_rc.strip_f2(
            m07a_rc.strip_x06(
                m07a_rc.strip_f8(
                    m07a_rc.strip_f5(
                        m07a_rc.strip_f4(
                            m07a_rc.strip_f6(
                                m07a_rc.strip_f8_route(
                                    m07a_rc.strip_x11(
                                        m07a_rc.strip_prisma(
                                            m07a_rc.strip_x17(
                                                m07a_rc.strip_f6_cycle(
                                                    m07a_rc.strip_f7(
                                                        m07a_rc.strip_x13(
                                                            m07a_rc.strip_f7_runs(
                                                                m07a_rc.strip_f7_submit(
                                                                    m07a_rc.strip_f7_checkpoint(
                                                                        _wo8(served)
                                                                    )
                                                                )
                                                            )
                                                        )
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    assert m07a_rc.strip_f1(before_f3) == without_f1(copy.deepcopy(before_f3))
    assert L8.digest == surface.F1_SERVED_SHA256 == m07a_rc.digest(before_f3)
    assert m07a_rc.digest(m07a_rc.strip_f1(before_f3)) == L7.digest == surface.X04_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1030 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L8.digest in entry and L7.digest in entry


def test_f1_the_added_descriptions_are_pinned_at_their_recorded_hash() -> None:
    """§5.3 item 4 with c_9 (R-1030): F1's two texts are pinned at the hashes `REVIEW.json`
    recorded at F1's merge (`check_admission.md`'s is its pre-F2 copy's: F2's c_11 changed the
    file), and one byte of either changed is caught as F1's."""
    from f2_schema_support import F2_DESCRIPTIONS, pre_f2_text

    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    for name, sha256 in m07a_rc.F1_FILE_SHA256.items():
        if name in F2_DESCRIPTIONS:
            assert hashlib.sha256(pre_f2_text(name).encode("utf-8")).hexdigest() == sha256
        else:
            assert review["operations"][name]["sha256"] == sha256
    for name in m07a_rc.F1_FILE_SHA256:
        texts = m07a_rc.texts_before_links(m07a_rc.description_texts())
        texts[name] = texts[name].replace(".", ",", 1)
        (problem,) = m07a_rc.description_problems(texts)
        assert problem.startswith(f"{name}.md: ") and " is not F1's " in problem


def test_f1_control_c_9_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_9 whose strip takes nothing out fails at c_9: F1's tools reach X04's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:8],
        m07a_rc.Link("c_9", "R-1030", lambda tools: tools, L8.digest),
        L9,
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_9 (R-1030)"


def test_f3_link_c_10_is_f3s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_10 (R-1051, ADR 0061 D13, ADR 0019 Amendment 8): `without_f3` is the strip, `D_10` the
    served digest the surface-digest test registers, `D_9` is what the strip leaves, and R-1051's
    register entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from f3_schema_support import without_f3

    # F2's c_11, X06's c_12, F8's c_13 and F5's c_14 postdate F3
    before_f2 = m07a_rc.strip_f2(
        m07a_rc.strip_x06(
            m07a_rc.strip_f8(
                m07a_rc.strip_f5(
                    m07a_rc.strip_f4(
                        m07a_rc.strip_f6(
                            m07a_rc.strip_f8_route(
                                m07a_rc.strip_x11(
                                    m07a_rc.strip_prisma(
                                        m07a_rc.strip_x17(
                                            m07a_rc.strip_f6_cycle(
                                                m07a_rc.strip_f7(
                                                    m07a_rc.strip_x13(
                                                        m07a_rc.strip_f7_runs(
                                                            m07a_rc.strip_f7_submit(
                                                                m07a_rc.strip_f7_checkpoint(
                                                                    _wo8(served)
                                                                )
                                                            )
                                                        )
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    assert m07a_rc.strip_f3(before_f2) == without_f3(copy.deepcopy(before_f2))
    assert L9.digest == surface.F3_SERVED_SHA256 == m07a_rc.digest(before_f2)
    assert m07a_rc.digest(m07a_rc.strip_f3(before_f2)) == L8.digest == surface.F1_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1051 ")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L9.digest in entry and L8.digest in entry


def test_f3_the_added_descriptions_are_pinned_at_their_recorded_hash() -> None:
    """§5.3 item 4 with c_10 (R-1051): F3's five texts are pinned at the hashes `REVIEW.json`
    records, and one byte of any changed is caught as F3's."""
    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    for name, sha256 in m07a_rc.F3_FILE_SHA256.items():
        assert review["operations"][name]["sha256"] == sha256
    for name in m07a_rc.F3_FILE_SHA256:
        texts = m07a_rc.texts_before_links(m07a_rc.description_texts())
        texts[name] = texts[name].replace(".", ",", 1)
        (problem,) = m07a_rc.description_problems(texts)
        assert problem.startswith(f"{name}.md: ") and " is not F3's " in problem


def test_f3_control_c_10_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_10 whose strip takes nothing out fails at c_10: F3's tools reach F1's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:9],
        m07a_rc.Link("c_10", "R-1051", lambda tools: tools, L9.digest),
        L10,
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_10 (R-1051)"


def test_f2_link_c_11_is_f2s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_11 (R-1072, ADR 0062 D1, ADR 0019 Amendment 9): `without_f2` is the strip, `D_11` the
    served digest the surface-digest test registers (F2-WO2b, re-taken at F2-WO8), `D_10` is what
    the strip leaves,
    and R-1072's register entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from f2_schema_support import without_f2

    before_x06 = m07a_rc.strip_x06(
        m07a_rc.strip_f8(
            m07a_rc.strip_f5(
                m07a_rc.strip_f4(
                    m07a_rc.strip_f6(
                        m07a_rc.strip_f8_route(
                            m07a_rc.strip_x11(
                                m07a_rc.strip_prisma(
                                    m07a_rc.strip_x17(
                                        m07a_rc.strip_f6_cycle(
                                            m07a_rc.strip_f7(
                                                m07a_rc.strip_x13(
                                                    m07a_rc.strip_f7_runs(
                                                        m07a_rc.strip_f7_submit(
                                                            m07a_rc.strip_f7_checkpoint(
                                                                _wo8(served)
                                                            )
                                                        )
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )  # c_12, c_13, c_14 postdate F2
    assert m07a_rc.strip_f2(before_x06) == without_f2(copy.deepcopy(before_x06))
    assert L10.digest == surface.F2_SERVED_SHA256 == m07a_rc.digest(before_x06)
    assert m07a_rc.digest(m07a_rc.strip_f2(before_x06)) == L9.digest == surface.F3_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1072")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L10.digest in entry and L9.digest in entry


def test_f2_control_c_11_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_11 whose strip takes nothing out fails at c_11: F2's kinds reach F3's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:10],
        m07a_rc.Link("c_11", "R-1072", lambda tools: tools, L10.digest),
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_11 (R-1072)"


def test_f2_the_changed_description_is_pinned_at_its_recorded_hash() -> None:
    """§5.3 item 4 with c_11 (R-1072): F2's one text (`check_admission.md`, F2-WO8) is the file
    `REVIEW.json` records, and `texts_before_links` restores its pre-F2 copy, at F1's pin."""
    from f2_schema_support import F2_DESCRIPTIONS, pre_f2_text

    record = json.loads((REPO_ROOT / REVIEW).read_text(encoding="utf-8"))
    texts = m07a_rc.description_texts()
    for name in F2_DESCRIPTIONS:
        found = hashlib.sha256(texts[name].encode("utf-8")).hexdigest()
        assert record["operations"][name]["sha256"] == found
        assert m07a_rc.texts_before_links(texts)[name] == pre_f2_text(name)
    assert m07a_rc.description_problems(m07a_rc.texts_before_links(texts)) == []


def test_f2_control_c_11_restores_the_text_only_with_the_strip(
    served: list[dict[str, Any]],
) -> None:
    """A c_11 that strips F2's kinds but leaves `check_admission`'s text fails at c_11; item 4 on
    the served texts with only OPT's, X04's and X06's undone names exactly that file."""
    from f2_schema_support import _without
    from opt_schema_support import OPT_DESCRIPTIONS, pre_opt_text
    from x04_schema_support import X04_DESCRIPTIONS, pre_x04_text
    from x06_schema_support import X06_DESCRIPTIONS, pre_x06_text

    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:10],
        m07a_rc.Link("c_11", "R-1072", _without, L10.digest),
        L11,
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_11 (R-1072)"
    texts = (
        _wo8_texts()
        | {name: pre_opt_text(name) for name in OPT_DESCRIPTIONS}
        | {name: pre_x04_text(name) for name in X04_DESCRIPTIONS}
        | {name: pre_x06_text(name) for name in X06_DESCRIPTIONS}
    )
    problems = m07a_rc.description_problems(texts)
    assert [p.split(".md:")[0] for p in problems] == ["check_admission"]


def test_x06_link_c_12_is_x06s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_12 (R-1073, ADR 0078 D6, ADR 0019 Amendment 18): `without_x06` is the strip, `D_12` the
    served digest the surface-digest test registers, and `D_11` (F2's) is what the strip leaves
    (X06-FR0: F2 merges first, R-1072/R-1073). R-1073's register entry is on `main`; its digests
    are written there when the branch merges. F8's c_13 and F5's c_14 postdate X06 (F8-FR1)."""
    import test_t08_w2_surface_digest as surface
    from x06_schema_support import without_x06

    before_f8 = m07a_rc.strip_f8(
        m07a_rc.strip_f5(
            m07a_rc.strip_f4(
                m07a_rc.strip_f6(
                    m07a_rc.strip_f8_route(
                        m07a_rc.strip_x11(
                            m07a_rc.strip_prisma(
                                m07a_rc.strip_x17(
                                    m07a_rc.strip_f6_cycle(
                                        m07a_rc.strip_f7(
                                            m07a_rc.strip_x13(
                                                m07a_rc.strip_f7_runs(
                                                    m07a_rc.strip_f7_submit(
                                                        m07a_rc.strip_f7_checkpoint(_wo8(served))
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )  # F5's c_14 and F8's c_13 postdates X06
    assert (L10.name, L11.name, L11.register) == ("c_11", "c_12", "R-1073")
    assert m07a_rc.strip_x06(before_f8) == without_x06(copy.deepcopy(before_f8))
    assert L11.digest == surface.X06_SERVED_SHA256 == m07a_rc.digest(before_f8)
    assert m07a_rc.digest(m07a_rc.strip_x06(before_f8)) == L10.digest == surface.F2_SERVED_SHA256


def test_x06_the_added_descriptions_are_pinned_at_their_recorded_hash() -> None:
    """§5.3 item 4 with c_12 (R-1073): X06's three new texts are pinned at the hashes
    `REVIEW.json` records, and one byte of any changed is caught as X06's; its two changed texts
    are judged in their pre-X06 form."""
    from x06_schema_support import X06_DESCRIPTIONS, pre_x06_text

    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    for name, sha256 in m07a_rc.X06_FILE_SHA256.items():
        assert review["operations"][name]["sha256"] == sha256
    for name in m07a_rc.X06_FILE_SHA256:
        texts = m07a_rc.texts_before_links(m07a_rc.description_texts())
        texts[name] = texts[name].replace(".", ",", 1)
        (problem,) = m07a_rc.description_problems(texts)
        assert problem.startswith(f"{name}.md: ") and " is not X06's " in problem
    before = m07a_rc.texts_before_links(m07a_rc.description_texts())
    for name in X06_DESCRIPTIONS:
        assert before[name] == pre_x06_text(name)


def test_x06_control_c_12_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_12 whose strip takes nothing out fails at c_12: X06's additions reach F2's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:11],
        m07a_rc.Link("c_12", "R-1073", lambda tools: tools, L11.digest),
        L12,
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_12 (R-1073)"


def test_f8_link_c_13_is_f8s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_13 (R-1076, ADR 0067 D5, ADR 0019 Amendment 12): `without_f8` is the strip, `D_13` the
    served digest the surface-digest test registers (F8-WO1b, re-taken at F8-FR0 and F8-FR1),
    `D_12` (X06's) is what the strip leaves (F8-FR1: F2 and X06 merge first, R-1072/R-1073), and
    R-1076's register entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from f8_schema_support import without_f8

    # F5's c_14, F4's c_15 and F6's c_16 postdate F8
    before_f5 = m07a_rc.strip_f5(
        m07a_rc.strip_f4(
            m07a_rc.strip_f6(
                m07a_rc.strip_f8_route(
                    m07a_rc.strip_x11(
                        m07a_rc.strip_prisma(
                            m07a_rc.strip_x17(
                                m07a_rc.strip_f6_cycle(
                                    m07a_rc.strip_f7(
                                        m07a_rc.strip_x13(
                                            m07a_rc.strip_f7_runs(
                                                m07a_rc.strip_f7_submit(
                                                    m07a_rc.strip_f7_checkpoint(_wo8(served))
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    assert (L11.name, L12.name, L12.register) == ("c_12", "c_13", "R-1076")
    assert m07a_rc.strip_f8(before_f5) == without_f8(copy.deepcopy(before_f5))
    assert L12.digest == surface.F8_SERVED_SHA256 == m07a_rc.digest(before_f5)
    assert m07a_rc.digest(m07a_rc.strip_f8(before_f5)) == L11.digest == surface.X06_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1076")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L12.digest in entry and L11.digest in entry


def test_f8_control_c_13_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_13 whose strip takes nothing out fails at c_13: F8's additions reach X06's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:12],
        m07a_rc.Link("c_13", "R-1076", lambda tools: tools, L12.digest),
        L13,
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_13 (R-1076)"


def test_f5_link_c_14_is_f5s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_14 (R-1077, ADR 0064 D3): `without_f5` is the strip, `D_14` the served digest the
    surface-digest test registers (F5-S2a), `D_13` (F8's) is what the strip leaves, and R-1077's
    register entry carries both (R-457's form). F4's c_15 postdates F5."""
    import test_t08_w2_surface_digest as surface
    from f5_schema_support import without_f5

    before_f4 = m07a_rc.strip_f4(
        m07a_rc.strip_f6(
            m07a_rc.strip_f8_route(
                m07a_rc.strip_x11(
                    m07a_rc.strip_prisma(
                        m07a_rc.strip_x17(
                            m07a_rc.strip_f6_cycle(
                                m07a_rc.strip_f7(
                                    m07a_rc.strip_x13(
                                        m07a_rc.strip_f7_runs(
                                            m07a_rc.strip_f7_submit(
                                                m07a_rc.strip_f7_checkpoint(_wo8(served))
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    assert (L12.name, L13.name, L13.register) == ("c_13", "c_14", "R-1077")
    assert m07a_rc.strip_f5(before_f4) == without_f5(copy.deepcopy(before_f4))
    assert L13.digest == surface.F5_SERVED_SHA256 == m07a_rc.digest(before_f4)
    assert m07a_rc.digest(m07a_rc.strip_f5(before_f4)) == L12.digest == surface.F8_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1077")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L13.digest in entry and L12.digest in entry


def test_f5_control_c_14_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_14 whose strip takes nothing out fails at c_14: F5's additions reach F8's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:13],
        m07a_rc.Link("c_14", "R-1077", lambda tools: tools, L13.digest),
        L14,
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_14 (R-1077)"


def test_f4_link_c_15_is_f4s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_15 (R-1078, ADR 0063 D6): `without_f4` is the strip, `D_15` the served digest the
    surface-digest test registers (F4-WO4a), `D_14` (F5's) is what the strip leaves, and R-1078's
    register entry carries both (R-457's form). F6's c_16 postdates F4."""
    import test_t08_w2_surface_digest as surface
    from f4_schema_support import without_f4

    before_f6 = m07a_rc.strip_f6(
        m07a_rc.strip_f8_route(
            m07a_rc.strip_x11(
                m07a_rc.strip_prisma(
                    m07a_rc.strip_x17(
                        m07a_rc.strip_f6_cycle(
                            m07a_rc.strip_f7(
                                m07a_rc.strip_x13(
                                    m07a_rc.strip_f7_runs(
                                        m07a_rc.strip_f7_submit(
                                            m07a_rc.strip_f7_checkpoint(_wo8(served))
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    assert (L13.name, L14.name, L14.register) == ("c_14", "c_15", "R-1078")
    assert m07a_rc.strip_f4(before_f6) == without_f4(copy.deepcopy(before_f6))
    assert L14.digest == surface.F4_SERVED_SHA256 == m07a_rc.digest(before_f6)
    assert m07a_rc.digest(m07a_rc.strip_f4(before_f6)) == L13.digest == surface.F5_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1078")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L14.digest in entry and L13.digest in entry


def test_f4_control_c_15_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_15 whose strip takes nothing out fails at c_15: F4's additions reach F5's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:14],
        m07a_rc.Link("c_15", "R-1078", lambda tools: tools, L14.digest),
        L15,
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_15 (R-1078)"


def test_f6_link_c_16_is_f6s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_16 (R-1079, ADR 0065 D5, Amendment 10): `without_f6` is the strip, `D_16` the served
    digest the surface-digest test registers (F6-A10), `D_15` (F4's) is what the strip leaves,
    and R-1079's register entry carries both (R-457's form). SL-18d's c_17 postdates F6."""
    import test_t08_w2_surface_digest as surface
    from f6_schema_support import without_f6

    assert (L14.name, L15.name, L15.register) == ("c_15", "c_16", "R-1079")
    before_f8_route = m07a_rc.strip_f8_route(
        m07a_rc.strip_x11(
            m07a_rc.strip_prisma(
                m07a_rc.strip_x17(
                    m07a_rc.strip_f6_cycle(
                        m07a_rc.strip_f7(
                            m07a_rc.strip_x13(
                                m07a_rc.strip_f7_runs(
                                    m07a_rc.strip_f7_submit(
                                        m07a_rc.strip_f7_checkpoint(_wo8(served))
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )  # SL-18d's c_17 postdates F6
    assert m07a_rc.strip_f6(before_f8_route) == without_f6(copy.deepcopy(before_f8_route))
    assert L15.digest == surface.F6_SERVED_SHA256 == m07a_rc.digest(before_f8_route)
    assert (
        m07a_rc.digest(m07a_rc.strip_f6(before_f8_route)) == L14.digest == surface.F4_SERVED_SHA256
    )
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1079")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L15.digest in entry and L14.digest in entry


def test_f6_control_c_16_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_16 whose strip takes nothing out fails at c_16: F6's addition reaches F4's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:15],
        m07a_rc.Link("c_16", "R-1079", lambda tools: tools, L15.digest),
        L16,
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_16 (R-1079)"


def test_f8_route_link_c_17_is_sl18ds_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_17 (R-1081, LINE07-SL-18-R ruling 1, ADR 0065 Amendment 10 part 2): `without_f8_route` is
    the strip, `D_17` the served digest the surface-digest test registers (F8-SL-18d), `D_16`
    (F6's) is what the strip leaves, and R-1081's register entry carries both (R-457's form).
    X11's c_18, PRISMA's c_19 and X17's c_20 postdate SL-18d."""
    import test_t08_w2_surface_digest as surface
    from f8_route_schema_support import without_f8_route

    before_x11 = m07a_rc.strip_x11(
        m07a_rc.strip_prisma(
            m07a_rc.strip_x17(
                m07a_rc.strip_f6_cycle(
                    m07a_rc.strip_f7(
                        m07a_rc.strip_x13(
                            m07a_rc.strip_f7_runs(
                                m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served)))
                            )
                        )
                    )
                )
            )
        )
    )
    assert (L15.name, L16.name, L16.register) == ("c_16", "c_17", "R-1081")
    assert m07a_rc.strip_f8_route(before_x11) == without_f8_route(copy.deepcopy(before_x11))
    assert L16.digest == surface.F8_ROUTE_SERVED_SHA256 == m07a_rc.digest(before_x11)
    stripped = m07a_rc.strip_f8_route(before_x11)
    assert m07a_rc.digest(stripped) == L15.digest == surface.F6_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1081")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L16.digest in entry and L15.digest in entry


def test_f8_route_control_c_17_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_17 whose strip takes nothing out fails at c_17: SL-18d's additions reach F6's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:16],
        m07a_rc.Link("c_17", "R-1081", lambda tools: tools, L16.digest),
        L17,
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_17 (R-1081)"


def test_x11_link_c_18_is_x11s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_18 (R-1109, ADR 0019 Amendment 19; X11.E6): `without_x11` is the strip, `D_18` the served
    digest the surface-digest test registers (X11-WO2), `D_17` (SL-18d's) is what the strip leaves
    exactly, and R-1109's register entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from x11_schema_support import without_x11

    assert (L16.name, L17.name, L17.register) == ("c_17", "c_18", "R-1109")
    before_prisma = m07a_rc.strip_prisma(
        m07a_rc.strip_x17(
            m07a_rc.strip_f6_cycle(
                m07a_rc.strip_f7(
                    m07a_rc.strip_x13(
                        m07a_rc.strip_f7_runs(
                            m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served)))
                        )
                    )
                )
            )
        )
    )  # PRISMA's c_19 postdates X11
    assert m07a_rc.strip_x11(before_prisma) == without_x11(copy.deepcopy(before_prisma))
    assert L17.digest == surface.X11_SERVED_SHA256 == m07a_rc.digest(before_prisma)
    assert (
        m07a_rc.digest(m07a_rc.strip_x11(before_prisma))
        == L16.digest
        == surface.F8_ROUTE_SERVED_SHA256
    )
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1109")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L17.digest in entry and L16.digest in entry


def test_x11_the_added_description_is_pinned_at_its_recorded_hash() -> None:
    """§5.3 item 4 with c_18 (R-1109): X11's `fit_record` text is pinned at the hash `REVIEW.json`
    records, and one byte of it changed is caught as X11's."""
    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    for name, sha256 in m07a_rc.X11_FILE_SHA256.items():
        assert review["operations"][name]["sha256"] == sha256
        texts = m07a_rc.texts_before_links(m07a_rc.description_texts())
        texts[name] = texts[name].replace(".", ",", 1)
        (problem,) = m07a_rc.description_problems(texts)
        assert problem.startswith(f"{name}.md: ") and " is not X11's " in problem


def test_x11_control_c_18_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_18 whose strip takes nothing out fails at c_18: X11's tool reaches SL-18d's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:17],
        m07a_rc.Link("c_18", "R-1109", lambda tools: tools, L17.digest),
        L18,
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_18 (R-1109)"


def test_prisma_link_c_19_is_the_isotherm_kinds_strip_and_digest(
    served: list[dict[str, Any]],
) -> None:
    """c_19 (ADR 0062 Amendment PRISMA-A2, PRISMA-WO3; register label `PRISMA-A2`, its entry
    written with the amendment's card): `without_prisma` is the strip, `D_19` the served digest
    the surface-digest test registers, `D_18` (X11's) is what the strip leaves."""
    import test_t08_w2_surface_digest as surface
    from prisma_schema_support import without_prisma

    assert (L17.name, L18.name, L18.register) == ("c_18", "c_19", "PRISMA-A2")
    before_x17 = m07a_rc.strip_x17(
        m07a_rc.strip_f6_cycle(
            m07a_rc.strip_f7(
                m07a_rc.strip_x13(
                    m07a_rc.strip_f7_runs(
                        m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served)))
                    )
                )
            )
        )
    )  # X17's c_20 postdates PRISMA
    assert m07a_rc.strip_prisma(before_x17) == without_prisma(copy.deepcopy(before_x17))
    assert L18.digest == surface.PRISMA_SERVED_SHA256 == m07a_rc.digest(before_x17)
    assert (
        m07a_rc.digest(m07a_rc.strip_prisma(before_x17)) == L17.digest == surface.X11_SERVED_SHA256
    )


def test_prisma_control_c_19_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_19 whose strip takes nothing out fails at c_19: the isotherm kinds reach X11's
    digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:18],
        m07a_rc.Link("c_19", "PRISMA-A2", lambda tools: tools, L18.digest),
        L19,
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert rows[0]["pass"]
    assert m07a_rc.first_failure(rows) == "c_19 (PRISMA-A2)"


def test_x17_link_c_20_is_x17s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_20 (R-1101, X17-WO1, ruling LINE07-X17-WO1-R4; c_18 on `wp/X17` before the merge of
    `main`): `without_x17` is the strip, `D_20` the served digest the surface-digest test
    registers, `D_19` (PrISMa's) is what the strip leaves, and R-1101's register entry carries
    both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from x17_schema_support import without_x17

    assert (L18.name, L19.name, L19.register) == ("c_19", "c_20", "R-1101")
    before_f6 = m07a_rc.strip_f6_cycle(
        m07a_rc.strip_f7(
            m07a_rc.strip_x13(
                m07a_rc.strip_f7_runs(
                    m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served)))
                )
            )
        )
    )  # F6-SATB's c_21 postdates X17
    assert m07a_rc.strip_x17(before_f6) == without_x17(copy.deepcopy(before_f6))
    assert L19.digest == surface.X17_SERVED_SHA256 == m07a_rc.digest(before_f6)
    assert (
        m07a_rc.digest(m07a_rc.strip_x17(before_f6)) == L18.digest == surface.PRISMA_SERVED_SHA256
    )
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1101")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L19.digest in entry and L18.digest in entry


def test_x17_control_c_20_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_20 whose strip takes nothing out fails at c_20: X17's additions reach PrISMa's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:19],
        m07a_rc.Link("c_20", "R-1101", lambda tools: tools, L19.digest),
        L20,
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_20 (R-1101)"


def test_f6_cycle_link_c_21_is_the_cycle_rules_strip_and_digest(
    served: list[dict[str, Any]],
) -> None:
    """c_21 (ADR 0064 Amendment 11, F6-SATB; register label `F5-A11`, its entry written with the
    amendment's card, as PrISMa's): `without_f6_cycle` is the strip, `D_21` the served digest the
    surface-digest test registers, `D_20` (X17's) is what the strip leaves."""
    import test_t08_w2_surface_digest as surface
    from f6_cycle_schema_support import without_f6_cycle

    assert (L19.name, L20.name, L20.register) == ("c_20", "c_21", "F5-A11")
    after = m07a_rc.strip_f7(
        m07a_rc.strip_x13(
            m07a_rc.strip_f7_runs(
                m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served)))
            )
        )
    )  # F7's links postdate F6-SATB
    before = m07a_rc.strip_f6_cycle(after)
    assert before == without_f6_cycle(copy.deepcopy(after))
    assert L20.digest == surface.F6_CYCLE_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L19.digest == surface.X17_SERVED_SHA256


def test_f6_cycle_control_c_21_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_21 whose strip takes nothing out fails at c_21: the second value reaches X17's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:20],
        m07a_rc.Link("c_21", "F5-A11", lambda tools: tools, L20.digest),
        L21,
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_21 (F5-A11)"


def test_f7_link_c_22_is_f7s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_22 (ADR 0066 D3 and Amendment 1 A-3b, F7-WO1): `without_f7` is the strip, `D_22` the
    served digest the surface-digest test registers, `D_21` (F6-SATB's) is what the strip leaves."""
    import test_t08_w2_surface_digest as surface
    from f7_schema_support import without_f7

    assert (L20.name, L21.name, L21.register) == ("c_21", "c_22", "F7-A1")
    after = m07a_rc.strip_x13(
        m07a_rc.strip_f7_runs(m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served))))
    )  # R-1166's c_23 postdates F7-WO1
    before = m07a_rc.strip_f7(after)
    assert before == without_f7(copy.deepcopy(after))
    assert L21.digest == surface.F7_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L20.digest == surface.F6_CYCLE_SERVED_SHA256


def test_f7_control_c_22_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_22 whose strip takes nothing out fails at c_22: F7's kinds reach F6-SATB's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:21],
        m07a_rc.Link("c_22", "F7-A1", lambda tools: tools, L21.digest),
        L22,
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_22 (F7-A1)"


def test_x13_link_c_23_is_x13s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_23 (ADR 0082 D5, R-1166): `without_x13` is the strip, `D_23` the served digest the
    surface-digest test registers, `D_22` (F7-WO1's) is what the strip leaves."""
    import test_t08_w2_surface_digest as surface
    from x13_schema_support import without_x13

    assert (L21.name, L22.name, L22.register) == ("c_22", "c_23", "R-1166")
    after = m07a_rc.strip_f7_runs(
        m07a_rc.strip_f7_submit(m07a_rc.strip_f7_checkpoint(_wo8(served)))
    )  # R-1280's c_24 postdates X13
    before = m07a_rc.strip_x13(after)
    assert before == without_x13(copy.deepcopy(after))
    assert L22.digest == surface.X13_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L21.digest == surface.F7_SERVED_SHA256


def test_x13_control_c_23_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_23 whose strip takes nothing out fails at c_23: the kind reaches F7-WO1's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:22],
        m07a_rc.Link("c_23", "R-1166", lambda tools: tools, L22.digest),
        L23,
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_23 (R-1166)"


def test_f7_runs_link_c_24_is_wo7as_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_24 (ADR 0066 D11, F7-WO7a; R-1280): `without_f7_runs` is the strip, `D_24` the served
    digest the surface-digest test registers, `D_23` (X13's) is what the strip leaves."""
    import test_t08_w2_surface_digest as surface
    from f7_runs_schema_support import without_f7_runs

    assert (L22.name, L23.name, L23.register) == ("c_23", "c_24", "R-1280")
    after = m07a_rc.strip_f7_submit(
        m07a_rc.strip_f7_checkpoint(_wo8(served))
    )  # R-1314's c_25 postdates F7-WO7a
    before = m07a_rc.strip_f7_runs(after)
    assert before == without_f7_runs(copy.deepcopy(after))
    assert L23.digest == surface.F7_RUNS_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L22.digest == surface.X13_SERVED_SHA256


def test_f7_runs_control_c_24_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_24 whose strip takes nothing out fails at c_24: the additions reach X13's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:23],
        m07a_rc.Link("c_24", "R-1280", lambda tools: tools, L23.digest),
        L24,
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_24 (R-1280)"


def test_f7_submit_link_c_25_is_wo7bs_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_25 (ADR 0066 D11, F7-WO7b; R-1314): `without_f7_submit` is the strip, `D_25` the served
    digest the surface-digest test registers, `D_24` (F7-WO7a's) is what the strip leaves. The one
    new text is pinned as WO7b wrote it (c_27 changed it), and a changed byte is caught."""
    import test_t08_w2_surface_digest as surface
    from f7_submit_schema_support import without_f7_submit

    assert (L24.name, L24.register) == ("c_25", "R-1314")
    after = m07a_rc.strip_f7_checkpoint(_wo8(served))  # R-1326's c_26 postdates F7-WO7b
    before = m07a_rc.strip_f7_submit(after)
    assert before == without_f7_submit(copy.deepcopy(after))
    assert L24.digest == surface.F7_SUBMIT_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L23.digest == surface.F7_RUNS_SERVED_SHA256
    ((name, _),) = m07a_rc.F7_SUBMIT_FILE_SHA256.items()
    texts = m07a_rc.texts_before_links(m07a_rc.description_texts())
    texts[name] = texts[name].replace(".", ",", 1)
    (problem,) = m07a_rc.description_problems(texts)
    assert problem.startswith(f"{name}.md: ") and " is not F7's " in problem


def test_f7_submit_control_c_25_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_25 whose strip takes nothing out fails at c_25: `submit_run` reaches WO7a's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:24],
        m07a_rc.Link("c_25", "R-1314", lambda tools: tools, L24.digest),
        L25,
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_25 (R-1314)"


def test_f7_checkpoint_link_c_26_is_wo8s_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_26 (ADR 0066 D12, D14, F7-WO8; R-1326): `without_f7_checkpoint` is the strip, `D_26` the
    served digest the surface-digest test registers, `D_25` (F7-WO7b's) is what the strip leaves."""
    import test_t08_w2_surface_digest as surface
    from f7_checkpoint_schema_support import without_f7_checkpoint

    assert (L25.name, L25.register) == ("c_26", "R-1326")
    after = _wo8(served)  # F7-FIX-D's links postdate F7-WO8
    before = m07a_rc.strip_f7_checkpoint(_wo8(served))
    assert before == without_f7_checkpoint(copy.deepcopy(after))
    assert L25.digest == surface.F7_CHECKPOINT_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L24.digest == surface.F7_SUBMIT_SERVED_SHA256


def test_f7_checkpoint_control_c_26_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_26 whose strip takes nothing out fails at c_26: `resume_from` reaches WO7b's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:25],
        m07a_rc.Link("c_26", "R-1326", lambda tools: tools, L25.digest),
        L26,
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_26 (R-1326)"


def test_f7_text_link_c_27_is_the_reviewed_text(served: list[dict[str, Any]]) -> None:
    """c_27 (F7-REVIEW-C, C-2; R-1353): `without_f7_text` is the strip, `D_27` the served digest the
    surface-digest test registers, `D_26` (F7-WO8's) is what the strip leaves. The served text is
    the one `REVIEW.json` records as reviewed; without the strip the chain fails at c_27."""
    import test_t08_w2_surface_digest as surface

    assert (L26.name, L26.register) == ("c_27", "R-1353")
    after = m07a_rc.strip_f7_documents(_fixd(served))  # R-1354's c_28 postdates it
    assert L26.digest == surface.F7_TEXT_SERVED_SHA256 == m07a_rc.digest(after)
    before = m07a_rc.strip_f7_text(after)
    assert m07a_rc.digest(before) == L25.digest == surface.F7_CHECKPOINT_SERVED_SHA256
    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    (text,) = [tool["description"] for tool in served if tool["name"] == "submit_run"]
    found = hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert review["operations"]["submit_run"]["sha256"] == found
    links = (
        *m07a_rc.LINKS[:26],
        m07a_rc.Link("c_27", "R-1353", lambda tools: tools, L26.digest),
        L27,
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    assert m07a_rc.first_failure(m07a_rc.chain(served, links)) == "c_27 (R-1353)"


def test_f7_documents_link_c_28_is_b_5(served: list[dict[str, Any]]) -> None:
    """c_28 (ADR 0066 Amendment 2, B-5; R-1354): `with_document_sha256` is the strip, `D_28` the
    served digest the surface-digest test registers; without the strip the chain fails at c_28."""
    import test_t08_w2_surface_digest as surface

    assert (L27.name, L27.register) == ("c_28", "R-1354")
    after = _fixd(served)  # X07b's c_29 and TX's c_30 postdate it
    assert L27.digest == surface.F7_DOCUMENTS_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(m07a_rc.strip_f7_documents(after)) == L26.digest
    links = (
        *m07a_rc.LINKS[:27],
        m07a_rc.Link("c_28", "R-1354", lambda tools: tools, L27.digest),
        L28,
        L29,
        L30,
        L31,
        L32,
    )
    assert m07a_rc.first_failure(m07a_rc.chain(served, links)) == "c_28 (R-1354)"


def test_x07b_link_c_29_is_the_records_strip_and_digest(served: list[dict[str, Any]]) -> None:
    """c_29 (R-1349, X07B-3a): `without_x07b` is the strip, `D_29` the served digest the
    surface-digest test registers, `D_28` (F7-FIX-D's) is what the strip leaves, and the register
    entry carries both (R-457's form)."""
    import test_t08_w2_surface_digest as surface
    from x07b_schema_support import without_x07b

    assert (L27.name, L28.name, L28.register) == ("c_28", "c_29", "R-1349")
    after = _c29(served)  # TX's c_30 and c_31 postdate it
    before = m07a_rc.strip_x07b(after)
    assert before == without_x07b(copy.deepcopy(after))
    assert L28.digest == surface.X07B_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(before) == L27.digest == surface.F7_DOCUMENTS_SERVED_SHA256
    register = REGISTER.read_text(encoding="utf-8")
    start = register.index("\n## R-1349")
    end = register.find("\n## R-", start + 1)
    entry = register[start : end if end != -1 else None]
    assert L28.digest in entry and L27.digest in entry


def test_x07b_control_c_29_left_in_place(served: list[dict[str, Any]]) -> None:
    """A c_29 whose strip takes nothing out fails at c_29: the member reaches F7-FIX-D's digest."""
    assert_the_unmodified_list_passes(served)
    links = (
        *m07a_rc.LINKS[:28],
        m07a_rc.Link("c_29", "R-1349", lambda tools: tools, L28.digest),
        L29,
        L30,
        L31,
        L32,
    )
    rows = m07a_rc.chain(served, links)
    assert m07a_rc.first_failure(rows) == "c_29 (R-1349)"


def test_tx_scenario_link_c_30_is_c_1(served: list[dict[str, Any]]) -> None:
    """c_30 (ADR 0066 Amendment 3, C-1; R-1424): `without_scenario_document` is the strip, `D_30`
    the served digest the surface-digest test registers; without the strip the chain fails at
    c_30."""
    import test_t08_w2_surface_digest as surface

    assert (L29.name, L29.register) == ("c_30", "R-1424")
    after = m07a_rc.strip_tx_text(
        m07a_rc.strip_tx_read(m07a_rc.strip_tx_signed(served))
    )  # R-1450's c_31 postdates it
    assert L29.digest == surface.TX_SCENARIO_SERVED_SHA256 == m07a_rc.digest(after)
    assert m07a_rc.digest(m07a_rc.strip_tx_scenario(after)) == L28.digest
    links = (
        *m07a_rc.LINKS[:29],
        m07a_rc.Link("c_30", "R-1424", lambda tools: tools, L29.digest),
        L30,
        L31,
        L32,
    )
    assert m07a_rc.first_failure(m07a_rc.chain(served, links)) == "c_30 (R-1424)"


def test_tx_text_link_c_31_is_the_signed_text(served: list[dict[str, Any]]) -> None:
    """c_31 (card `ofs-08-scenario-request`, A; R-1450): `without_tx_text` is the strip, `D_31` the
    served digest the surface-digest test registers, `D_30` is what the strip leaves. The served
    text is `docs/design/TX-WO9-submit_run.md` byte for byte (c_33 replaced it later);
    without the strip the chain fails at c_31."""
    import test_t08_w2_surface_digest as surface

    after, served = (
        served,
        m07a_rc.strip_tx_read(m07a_rc.strip_tx_signed(served)),
    )  # R-1458's c_32 postdates it
    assert (L30.name, L30.register) == ("c_31", "R-1450")
    assert L30.digest == surface.TX_TEXT_SERVED_SHA256 == m07a_rc.digest(served)
    assert m07a_rc.digest(m07a_rc.strip_tx_text(served)) == L29.digest
    (text,) = [tool["description"] for tool in served if tool["name"] == "submit_run"]
    signed = (REGISTER.parent / "design/TX-WO9-submit_run.md").read_bytes()
    assert text.encode("utf-8") == signed
    links = (
        *m07a_rc.LINKS[:30],
        m07a_rc.Link("c_31", "R-1450", lambda tools: tools, L30.digest),
        *m07a_rc.LINKS[31:],
    )
    assert m07a_rc.first_failure(m07a_rc.chain(after, links)) == "c_31 (R-1450)"


def test_tx_read_link_c_32_is_the_trajectory_tool(served: list[dict[str, Any]]) -> None:
    """c_32 (ADR 0066 Amendment 5, E-2; R-1458): `without_tx_read` is the strip, `D_32` the served
    digest the surface-digest test registers, `D_31` is what the strip leaves; the added file is
    pinned at the hash `REVIEW.json` records. Without the strip the chain fails at c_32."""
    import test_t08_w2_surface_digest as surface

    after, served = served, m07a_rc.strip_tx_signed(served)  # R-1461's c_33 postdates it
    assert (L31.name, L31.register) == ("c_32", "R-1458")
    assert L31.digest == surface.TX_READ_SERVED_SHA256 == m07a_rc.digest(served)
    assert m07a_rc.digest(m07a_rc.strip_tx_read(served)) == L30.digest
    ((name, pinned),) = m07a_rc.TX_READ_FILE_SHA256.items()
    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    assert review["operations"][name]["sha256"] == pinned
    links = (
        *m07a_rc.LINKS[:31],
        m07a_rc.Link("c_32", "R-1458", lambda tools: tools, L31.digest),
        L32,
    )
    assert m07a_rc.first_failure(m07a_rc.chain(after, links)) == "c_32 (R-1458)"


def test_tx_signed_link_c_33_is_the_two_signed_texts(served: list[dict[str, Any]]) -> None:
    """c_33 (card `ofs-08-read-a-run`, A; R-1461): `without_tx_signed` is the strip, `D_33` the
    served digest the surface-digest test registers, `D_32` is what the strip leaves. The served
    texts are those of the card byte for byte and the ones `REVIEW.json` records; without the strip
    the chain fails at c_33."""
    import test_t08_w2_surface_digest as surface

    assert (L32.name, L32.register) == ("c_33", "R-1461")
    assert L32.digest == surface.TX_SIGNED_SERVED_SHA256 == m07a_rc.digest(served)
    assert m07a_rc.digest(m07a_rc.strip_tx_signed(served)) == L31.digest
    review = json.loads((m07a_rc.DESCRIPTIONS / "REVIEW.json").read_text("utf-8"))
    for name in ("submit_run", "get_artifact"):
        (text,) = [tool["description"] for tool in served if tool["name"] == name]
        signed = (REGISTER.parent / f"design/TX-WO17-{name}.md").read_bytes()
        assert text.encode("utf-8") == signed
        assert review["operations"][name]["sha256"] == hashlib.sha256(signed).hexdigest()
    links = (*m07a_rc.LINKS[:32], m07a_rc.Link("c_33", "R-1461", lambda tools: tools, L32.digest))
    assert m07a_rc.first_failure(m07a_rc.chain(served, links)) == "c_33 (R-1461)"
