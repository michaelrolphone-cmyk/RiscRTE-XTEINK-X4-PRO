#!/usr/bin/env python3
"""Read one new immutable fixture and prepare unexecuted coverage. Never install."""
import argparse
import copy
from pathlib import Path

from bind import (HERE, check_payload, check_plan, checked_files, digest, draft,
                  encoded, load, require, zip_members)

LOCK = load((HERE / 'successor-input.json').read_bytes())
HISTORICAL = load((HERE / 'inputs.json').read_bytes())
SD = 'X4-0.1.124-Complete-SD-Keep-Existing.zip'
FACTORY = 'factory-candidate-erases-data-0x0.bin'
QUALIFICATION = 'qualification.json'
MANIFEST = HISTORICAL['candidate']['fixture_manifest_member']


def read(path):
    return load(path.read_bytes())


def identity(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def bind_metadata(run, artifact):
    spec, producer = LOCK['artifact'], LOCK['product']
    require(run['id'] == spec['run_id'] and run['head_sha'] == producer['revision']
            and run['path'] == producer['workflow'] and run['conclusion'] == 'success'
            and run['head_repository']['full_name'] == producer['repository']
            and run['repository']['full_name'] == producer['repository'],
            'Wrong producer/run/source')
    require(artifact['id'] == spec['id'] and artifact['name'] == spec['name']
            and artifact['size_in_bytes'] == spec['bytes']
            and artifact['digest'] == 'sha256:' + spec['sha256']
            and artifact['expires_at'] == spec['expires_at'] and not artifact['expired']
            and artifact['workflow_run']['id'] == spec['run_id']
            and artifact['workflow_run']['head_sha'] == producer['revision']
            and artifact['workflow_run']['repository_id'] == run['repository']['id'],
            'Wrong or expired artifact')


def bind_archive(raw):
    spec = LOCK['artifact']
    require(identity(raw) == {'bytes': spec['bytes'], 'sha256': spec['sha256']},
            'Wrong artifact bytes')
    files = zip_members(raw)
    require(set(HISTORICAL['artifact']['members']) <= set(files), 'Required members absent')
    declared = {}
    for line in files['SHA256SUMS'].decode('utf-8').splitlines():
        checksum, name = line.split('  ', 1)
        require(name not in declared, 'Duplicate checksum path')
        declared[name] = checksum
    actual = {name: digest(value) for name, value in files.items() if name != 'SHA256SUMS'}
    require(actual == declared, 'Producer index does not match archive')
    return files


def bind_fixture(files, product):
    admission, qualification = load(files['pair-admission.json']), load(files[QUALIFICATION])
    producer, spec = LOCK['product'], LOCK['artifact']
    pins = read(product / 'docs/native-paired-124/source-inputs.json')
    version = '0.1.124'
    require(admission['source_commit'] == admission['ci']['source_commit'] == producer['revision']
            and admission['ci']['run_id'] == spec['run_id'] and admission['version'] == version
            and admission['runtime_revision'] == pins['sources']['runtime']['revision'],
            'Admission does not describe pinned producer')
    require(admission['publication_enabled'] is False and admission['hardware_tested'] is False
            and qualification['device_accessed'] is False and qualification['hardware_tested'] is False
            and qualification['status'] == 'software-qualified-candidate-hardware-pending',
            'Incorrect preparation scope')
    for key, path in [('factory', FACTORY), ('sd_archive', SD), ('qualification', QUALIFICATION)]:
        require(identity(files[path]) == admission[key], 'Mismatched raw member: ' + path)
    require(len(files[FACTORY]) == 16 * 1024 * 1024, 'Wrong factory size')
    candidate = copy.deepcopy(HISTORICAL['candidate'])
    inventory = admission['payload_files']
    require(len(inventory) == 78 and sum(v['bytes'] for v in inventory.values()) == 11006894,
            'Unexpected full payload denominator')
    candidate.update({k: admission[k] for k in ('factory', 'sd_archive', 'qualification',
                                                 'payload_files', 'runtime_revision', 'source_commit')})
    profile = (product / 'profiles/native-paired-124.cmake').read_text()
    serial = (product / 'scripts/native_paired_serial.py').read_text()
    require('RISC_NATIVE_SERIAL_SD_INSTANCE=9' in profile and 'x4pro-sd' in profile
            and "'sd_wire_namespace': 12" in serial and "'sd_provider_instance': 9" in serial,
            'Wrong provider or namespace selector')
    payload = zip_members(files[SD])
    check_payload(payload, inventory)
    baseline = read(product / 'docs/native-paired-124/released-baseline.json')['sd']['files']
    require(len(baseline) == 77 and all(inventory.get(k) == v for k, v in baseline.items()),
            'Frozen baseline inventory changed')
    manifest = load(files[MANIFEST])
    check_plan(manifest, candidate)
    container = zip_members(files[MANIFEST.replace('.json', '.zip')])
    require(load(container['manifest.json']) == manifest, 'Container manifest mismatch')
    factory_name = 'firmware/' + FACTORY
    require(container[factory_name] == files[FACTORY], 'Container factory mismatch')
    row = manifest['firmware']['artifacts'][0]
    require({'bytes': row['bytes'], 'sha256': row['sha256']} == admission['factory'],
            'Wrong factory manifest identity')
    rows = manifest['payload']['files']
    require(set(container) == {'manifest.json', factory_name} | {r['source'] for r in rows},
            'Unexpected container set')
    for row in rows:
        name = row['destination'][1:]
        require(container[row['source']] == payload[name], 'Container payload mismatch')
        require(row['operation'] == ('replace' if name in baseline else 'create'), 'Incorrect mixed plan')
    return candidate


def refused(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('Negative control was accepted')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('product', 'matrix', 'run', 'metadata', 'artifact', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    run, artifact = read(args.run), read(args.metadata)
    bind_metadata(run, artifact)
    refused(bind_metadata, {**run, 'head_sha': HISTORICAL['product']['revision']}, artifact)
    refused(bind_metadata, run, {**artifact, 'id': HISTORICAL['artifact']['artifact_id']})
    refused(bind_metadata, run, {**artifact, 'expired': True})
    raw = args.artifact.read_bytes()
    files = bind_archive(raw)
    refused(bind_archive, raw[:-1])
    candidate = bind_fixture(files, args.product)
    shared = HISTORICAL['shared']
    require(shared['revision'] == LOCK['shared_revision'], 'Wrong shared matrix')
    directory = args.matrix / shared['directory']
    checked_files(directory, shared['files'])
    result = draft({'product': LOCK['product'], 'shared': shared, 'candidate': candidate,
                    'artifact': {'artifact_id': LOCK['artifact']['id'],
                                 'sha256': LOCK['artifact']['sha256']}},
                   read(directory / 'matrix.json'), read(directory / 'result-template.json'))
    args.output.mkdir(exist_ok=False)
    (args.output / 'draft.json').write_bytes(encoded(result))
    (args.output / 'receipt.json').write_bytes(encoded({
        'scope': LOCK['scope'], 'product': LOCK['product'], 'artifact': LOCK['artifact'],
        'shared_revision': LOCK['shared_revision'], 'members': {k: identity(v) for k, v in files.items()},
        'cases': 46, 'variants': 85, 'executed_cases': 0, 'device_accessed': False,
        'publication_authorized': False, 'hardware_acceptance': False,
    }))
    print('Software preparation only: exact successor bound, 46 cases/85 variants unexecuted.')


if __name__ == '__main__':
    main()
