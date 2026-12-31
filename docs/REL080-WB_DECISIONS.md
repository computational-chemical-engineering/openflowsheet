# REL080-WB decisions

- DECISION: where A-18 part (3) goes in RP §8 -> a paragraph at the end of §8.1. Alternative: §8.4. Reversible by: moving it.
- DECISION: how the test states n -> per line, link c_n's register entry (0.7: F5-A11, as at v0.7.0; 0.8: R-1461), and `len(LINKS) == 33`
  because the card `ofs-08-rel080-v17-carry` names c_14 to c_33; the first link of a later line moves that assertion.
  Alternative: no length assertion. Reversible by: deleting one test.
- STOP (item 4, `docs/m03-ipopt-audit.md` section 12 still says ADR 0032 Amendment 2 is Proposed): NOT changed. The file is in
  the `M03 N1` scope of A-18 part (3), and the signed card `ofs-08-rel080-standing` allows the row only if the files in those
  scopes are the same as at `a572b1d0e` or differ only in records taken again with equal licence lists. An edit of the audit's
  text is neither as read literally. For the orchestrator: change it after the row is written (it then lapses at the next
  candidate), or leave it and say so in the notes. Default: leave it for 0.9.
