# X27 build decisions (append-only)

Design: `docs/design/X27-external-models.md` (e54be1d9f). ADR 0084, Accepted 2027-01-01.

- 2027-01-01 16:37Z **Defaults of U1 to U5 taken with the card `ofs-x27-external-models` A:** U1 `VERIFIED` with the limitation `external_model` in words; U2 `external add`, command line only; U3 WO1 to WO9 in one release, WO10 in it if it does not delay it, WO11 after; U4 adapters as packages in this repository; U5 a public pymrm reactor and a small model in plain Python.
- 2027-01-01 16:37Z **Addition by the orchestrator:** the card says that a flowsheet with both an external model and a flash is not tested. WO5's acceptance gets that case: an external reactor, a `std.flash` and a recycle with purge, by a registered reference. The register entry of this ADR waits for the merge of wp/POST080-BUILD (R-1466, R-1467 there; R-1468 is for ADR 0057 Amendment 4).
