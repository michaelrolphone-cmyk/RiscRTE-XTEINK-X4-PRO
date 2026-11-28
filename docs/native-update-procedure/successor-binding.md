# Separate X4 successor preparation binding

This gate binds the already-built, noninstallable .124 fixture from
`e4e66680d8e59d9e2d44a1d93beeb8803417a223` (run 46189166534, artifact 15280703913).
It verifies source/job/archive identity and actual member bytes; it does not
replace the historical inputs, rebuild firmware, access a device, or provide
install instructions. The workflow uploads only a structured verification
receipt and an unexecuted result draft, never the input firmware or payload ZIP.

The original workflow, input lock, and frozen rejection remain unchanged.
The 46-case / 85-variant shared matrix stays frozen and unexecuted. The intended
content volume is wire namespace 12, not provider instance 9; the modeled full
factory method erases internal data and has unknown external-volume effects.
Real device, bootstrap, trust, published assets, Catalog, backup, and hardware
permission remain unbound. Do not use this draft to flash a device.
