# LINE07: why a reader can trust a result, card `ofs-line07-review-wording-2` (DECISION-REQUEST to hub 2026-12-23)

Replaces card `ofs-line07-review-wording` (answered "something else", signed 2026-12-23): commit c0b35104d of wp/DOCFIX is not merged. The user's note: leave the
mention of human review out; say what carries trust instead. Nothing is committed yet; the text goes in after the signature.

What a reader should know: which checks a result has passed, and where they stop.

Checked against the evidence (2026-12-23):
- Certificate and verifier: `src/openflowsheet/verify/phase_check.py` is a separate implementation (imports nothing of the solver's phase code); it shares the property methods.
- Columns, four shared cases, tolerance 1e-6 relative plus a small absolute part (S03 spec): `evidence/S09/4d4df087*` RC1, RC2 agree with BioSTEAM, DWSIM and IDAES; RC3 with
  BioSTEAM and IDAES (DWSIM did not converge, S03); RC4 with BioSTEAM only. The present sentence, "agree to tight tolerances", does not say this.
- Measured data: the Wilson method for methanol, ethanol and water (limitations page, row "Empirical validation", unchanged).

**Home page.** Old: "Comparisons with IDAES, DWSIM and BioSTEAM on shared cases agree to tight tolerances; because those tools share the equations, this is verification, not
validation. Human numerical and process-modelling review of the project is still pending."
New: "Why trust a result, and how far? Every converged run is checked again by a separate verifier, and its certificate lists every check. Four distillation cases were also
solved with other programs: BioSTEAM agrees on all four, IDAES on three and DWSIM on two, to about one part in a million; the other runs gave no result that could be compared. Those programs
use the same equations, so this shows that the equations are solved correctly, not that they describe a real plant. What has been compared with measurements, and what has not, is in
[Limitations and support](guide/limitations.md#verification-validation-optimality)."

**Limitations page.** Old row: "Human review | numerical and process-modelling review by a person is pending in every evidence manifest". New: the row is removed. The row "Numerical
verification" gets the same numbers per program.

**README.** Old row "Not established": "Optimality evidence; human numerical or process-modeling review — ... `pending` in every evidence manifest and no agent may set them". New:
"Optimality evidence; validation of the ammonia loop and of every other result not listed in the row above".

**Extra sentence (option A only), home page and limitations page:** "The checks are automated, and AI agents wrote most of the code and the checks."

A (recommendation): "Replace the sentences on human review on the home page, the limitations page and the README by the new text in docs/briefs/LINE07-review-wording-card.md, with the
extra sentence that the checks are automated and that AI agents wrote most of the code and the checks."

B: "Replace the sentences on human review on the home page, the limitations page and the README by the new text in docs/briefs/LINE07-review-wording-card.md, without the extra
sentence about AI agents."

Why A: once the review sentence is gone, nothing else on these pages tells a reader who did the checking. "Most of" is for the user to confirm.
