#!/usr/bin/env python3
"""Exercise retained Runtime adapters independently of the frozen release recipes."""
import hashlib
import sys
from pathlib import Path
from types import ModuleType
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
RETAINED = ROOT / 'docs/native-idf61/history/retained-consolidation-deltas'
# Exact development sources from 2e8d15dec9a8623f3804f2550edbc17ba86e1fda.
ADAPTERS = {
    'native_idf61_candidate': 'd3a98a3273e9e11f9057a11d0ed106835808b363746d2fc52e2ab481112013d0',
    'native_idf61_qualification': 'd45fd54c6a9337f1e007150a20396962a87947189f012565554cf1fa1176f9e8',
}


def retained_adapter(name, directory=RETAINED):
    # Compile the verified bytes in a private namespace. The normal imports and
    # build entry points must still resolve to the original 0.1.122 scripts.
    source = directory / (name + '.py')
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != ADAPTERS[name]:
        raise ValueError(f'Retained adapter identity changed: {name}')
    module = ModuleType('_retained_' + name)
    module.__file__ = str(source)
    with mock.patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
        exec(compile(data, str(source), 'exec'), vars(module))
    return module


class AdapterIsolation(unittest.TestCase):
    def test_release_scripts_cannot_replace_retained_adapters(self):
        for name in ADAPTERS:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'identity changed'):
                retained_adapter(name, ROOT / 'scripts')

    def test_does_not_replace_cached_release_modules(self):
        original_path = sys.path.copy()
        cached = {name: ModuleType(name) for name in ADAPTERS}
        with mock.patch.dict(sys.modules, cached):
            for name in ADAPTERS:
                with self.subTest(name=name):
                    self.assertIsNot(retained_adapter(name), cached[name])
                    self.assertIs(sys.modules[name], cached[name])
                    self.assertEqual(sys.path, original_path)


class SourceBoundFixture(unittest.TestCase):
    def test_metadata_and_candidate_image_use_explicit_sources(self):
        source = "#undef private\n  RiscBoot::Runtime runtime(runtimePort);\nRiscBoot::Runtime candidate({});unsigned admitted=0;\nstorageCalls,admitted,cooperativeYields);"
        qualification = retained_adapter('native_idf61_qualification')
        adapted = qualification.source_bound_fixture(source, Path('/locked/runtime'))
        self.assertIn('/locked/runtime/test/RuntimeFileFixture.h', adapted)
        self.assertIn('runtimePort.files=files.sources();', adapted)
        self.assertIn('std::string(argv[1]),std::string(argv[2])', adapted)
        self.assertIn('CohortElf::Context admitted{&candidate,0}', adapted)
        self.assertIn('admitted.admitted', adapted)
        for altered in (source.replace('#undef private', ''), source + source):
            with self.assertRaises(ValueError):
                qualification.source_bound_fixture(altered, Path('/locked/runtime'))

    def test_image_reader_keeps_production_admission_and_roles(self):
        prefix = '// exact production export table and admitElf implementation\n'
        header = prefix + 'static bool file(void* context,const char* path,bool provider){\n obsolete();\n}\n// suffix\n'
        qualification = retained_adapter('native_idf61_qualification')
        adapted = qualification.source_bound_header(header)
        self.assertIn(prefix, adapted)
        self.assertTrue(adapted.endswith('// suffix\n'))
        self.assertIn('c.candidate->imageSource()', adapted)
        self.assertIn('admitElf(image.bytes,image.size,provider?ElfRole::Driver:ElfRole::Application)', adapted)
        self.assertIn('operationSafe()', adapted)
        self.assertIn('free(image.bytes);if(!valid)return false;', adapted)
        self.assertNotIn('obsolete()', adapted)
        with self.assertRaises(ValueError):
            qualification.source_bound_header('changed header')

class SourceBoundVersion(unittest.TestCase):
    def test_linked_version_requires_exact_source_identity_values(self):
        import tempfile
        recipe = retained_adapter('native_idf61_candidate')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'platformio.ini').write_text('[common]\nversion = 0.4.7\n')
            good = b'RISC_RUNTIME_VERSION:0.4.7\0'
            blobs = dict(firmware_bin=good, firmware_elf=good)
            recipe.verify_runtime_version(blobs, root)
            recipe.verify_runtime_version(dict(firmware_bin=good, firmware_elf=good + good), root)
            for key in blobs:
                for bad in (b'', b'RISC_RUNTIME_VERSION:0.4.0\0', good + b'RISC_RUNTIME_VERSION:0.4.0\0'):
                    with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                        recipe.verify_runtime_version({**blobs, key: bad}, root)
            for config in ('', 'version = invalid\n', 'version = 0.4.7\nversion = invalid\n'):
                (root / 'platformio.ini').write_text(config)
                with self.assertRaises(ValueError):
                    recipe.verify_runtime_version(blobs, root)

if __name__ == '__main__':
    unittest.main()
