# `openflowsheet-demo-units`

An OpenFlowsheet plugin with a unit model, `demo_units.pressure_drop`, and a property method,
`demo_units.water` (IAPWS-95 water through a plugin). A version 2 revision on the thermal
coordinate `h_mass` selects them by id.

The plugin guide (`docs-site/guide/plugins.md`, "Selectability") explains the parts.
`tests/test_x01_plugin_selection.py` solves, verifies and replays a flowsheet with them.
