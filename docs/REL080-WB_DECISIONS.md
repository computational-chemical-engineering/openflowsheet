# REL080-WB decisions

- DECISION: where A-18 part (3) goes in RP §8 -> a paragraph at the end of §8.1. Alternative: §8.4. Reversible by: moving it.
- DECISION: how the test states n -> per line, link c_n's register entry (0.7: F5-A11, as at v0.7.0; 0.8: R-1461), and `len(LINKS) == 33`
  because the card `ofs-08-rel080-v17-carry` names c_14 to c_33; the first link of a later line moves that assertion.
  Alternative: no length assertion. Reversible by: deleting one test.
