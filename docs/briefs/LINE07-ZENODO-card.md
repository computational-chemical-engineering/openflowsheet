# LINE07: PrISMa Zenodo extract, card `ofs-line07-prisma-zenodo` (DECISION-REQUEST to hub 2026-12-22)

Context: PRISMA-WO4 (assertion PRISMA.A21) commits a small extract of the open deposit https://doi.org/10.5281/zenodo.11244258
(CC-BY-4.0): isotherm, density and heat-capacity rows for three materials and their cement-case KPI rows. Zenodo refused an
automated download on 2026-12-17 ("unusual traffic"), so a person has to fetch the two files. No gated 0.7 result depends on
them: the rows feed 0.8's first cases. The full-scope decision (`ofs-line07-scope-2` B) keeps the work order before 0.7.0.

A (recommendation): "The user downloads KPIs_Simulated.zip and Material_Properties.zip from the Zenodo deposit 10.5281/zenodo.11244258 in a browser into ~/Downloads on SMM-TR09. The orchestrator checks their md5 against the registered values and runs PRISMA-WO4 on them: a small extract with its source record, checksums and the CC-BY-4.0 rights row, committed to the repository before 0.7.0."

B: "Move PRISMA-WO4 (assertion PRISMA.A21) to 0.8; 0.7.0 is released without the Zenodo extract and its release notes say so."
