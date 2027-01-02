# X27-MANIFEST2: the evidence manifest of WO3 and WO4

Agent: `sonnet-implementer`, worktree `.claude/worktrees/x27w4`, branch `wp/X27-WO4` (main is merged in). Do not spawn sub-agents. Context: 120k planned, 200k hard stop.

As `docs/briefs/X27-MANIFEST1.md`, steps 2 to 4, with these differences:

- `<commit>` is the head when you start. Pattern: `evidence/X27/04e5bc0d547c729075a2109caba82d78bb917de1/manifest.json`, which stays as it is.
- Scope: WO3 with DC3, WO4, FIX5, FIX6: the projection of an external model's answer, the session with its program, the template and the example. Sources: `docs/X27_DECISIONS.md` (sections WO3, DC3, WO4, FIX5), `docs/reviews/X27-DC3.md`, `docs/reviews/X27-review2.md`. Gates claimed: G1, G4, G8, G9, G19, G20, each by a command that you run at the commit, with the number it gives; a gate whose number you cannot reproduce with one command is not claimed, and you say so.
- Limitations, at least: no unit that a user can place (WO5); the size limit of a model's error output is checked five times a second and can be passed by about 0.5 GB, more by a model that ignores TERM, and output between two questions is seen late (WO5b); on POSIX a program that a model starts is not ended by the host; a trace fed at 1e-16 mol/s or less with a reacting bulk, 39 of 720 blocked; CI run 53238322969 at f602a1a7e was green on Linux and macOS and failed on Windows in two tests, not in the product (a clean-up, a test name too long), repaired in FIX6 and not yet run on Windows; no second review of FIX5; no human sign-off.
- `benchmarks/t08/support_envelope.yaml`: add your entries after the last X27 entry.
- Test folders below `~/.cache/line07/pt/`, nothing large in `/tmp`.

Report: at most 150 words.
