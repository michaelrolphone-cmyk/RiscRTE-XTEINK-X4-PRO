# Later 0.1.122 development script variants

These two exact source snapshots are retained from consolidation commit `2e8d15dec9a8623f3804f2550edbc17ba86e1fda`. They are development evidence and are not executable build entry points from this directory.

- `native_idf61_candidate.py` adds validation of the linked Runtime marker against the exact locked source instead of the literal 0.4.0 marker.
- `native_idf61_qualification.py` adds an experimental source-bound Runtime file-admission fixture for the later Runtime shape.

The historical 0.1.122 entry points in `scripts/` are restored byte-for-byte from `c9ecac4058ead7a82b0f74560ac5b19f0b858b3f` to meet the existing frozen-history contract. Do not change the frozen tests or use these snapshots to relabel historical results. The .123 and .124 recipes have separately named entry points and pins; their shared call into the frozen candidate script is for the unchanged ELF import reader. The newer Wi-Fi build similarly uses unchanged source/provenance helpers. A future recipe requiring these development changes must use its own versioned entry points and fresh qualification.
