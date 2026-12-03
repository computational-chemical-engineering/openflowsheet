"""The unit-model framework v2 (ADR 0065, F6).

This layer was introduced by package F6 (ADR 0065).

`manifest` holds the `ModelManifest` v2 (D2: the `unit_model` v2 payload) and its validation;
`types` the `UnitModelV2` protocol and the types it exchanges (D1). The compiler, sides, forms,
routing and reactivation arrive with later work orders (ADR 0065 "## Work orders"). Nothing in
this package imports `openflowsheet.models`, a thermo provider or `application.revision_binding`
(E-F6-1).
"""
