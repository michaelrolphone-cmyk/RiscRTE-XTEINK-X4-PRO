# Source-bound Runtime fixture tests

The development adapters from `2e8d15dec9a8623f3804f2550edbc17ba86e1fda`
are preserved in [the consolidation history](history/retained-consolidation-deltas/README.md).
Run `python3 -B tests/test_current_native_fixture.py` for their host contracts.
The tests verify the source digests and load the adapters in isolation.
The 0.1.122 build and qualification scripts remain byte-identical to the
frozen release. These tests confer no release or hardware qualification.

## Adapter behavior

The development fixture supplies explicit metadata FileSources for both
roots. It reads cohort ELF bytes through the candidate Runtime imageSource
and RuntimeFileImage before production ELF role and import checks. Hardware
and product storage callbacks must remain unused.

The marker tests compare linked Runtime identity values in the ELF and BIN
against the version in the locked Runtime source. A product adopting these
adapters still needs a versioned recipe and fresh qualification covering
product identity, final linked startup mutations, SD admission, immutable
baseline payloads, IQ placement, and source custody.
