# LINE08 decisions (append-only; grep it)

- 2026-12-24 12:49Z **LINE08 opened** beside 0.7.0's tail (release run 51584300823 waits for the PyPI approval). State, rules, ledger (30 work orders, 14 exits, 6 line items) and skill written. Earlier 0.8 history: LINE07_DECISIONS, grep `D08`.
- DECISION LINE08-LEDGER: `scripts/wo_ledger.py` serves several lines (`--line`, default 0.8); a line's merges end at its release tag, so 0.7's ledger stays valid. The commit hook checks both. Committed on main without a branch, tests run locally; CI sees it with the first package. Alternative: a second script. Reversible by: reverting this commit.
- DECISION LINE08-ORDER: the ledger's order (checks, INFRA-1, then F7 and X13 side by side; TX after F7-WO5). Alternative: F7 alone first. Reversible by: the `order` fields.
- DECISION LINE08-BUILD-ON-PROPOSED: F7-WO1 may be built before ADR 0066 is signed, as F4 to F6 were; the merge waits for the card. Reversible by: not merging the branch.
