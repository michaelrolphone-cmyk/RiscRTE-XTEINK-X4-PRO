"""Optional simulator-only path experiment. Never write to the paired kit."""
import hashlib
import json
from pathlib import PurePosixPath
import shutil
import struct
import zlib

import test_125 as bench
from verify_125 import FACTORY, SD, check, unpack_store

NESTED = {'points_in_time', 'contexts', 'lists', 'ble_scanner', 'timecard', 'waterfall'}


def prepare(source, folder):
    # Caller verified the original pair. Only replace boot.json data pages
    # on a private copy; preserve SPIFFS indices, lengths and all ELF bytes.
    image = bytearray((source/FACTORY).read_bytes())
    store = image[0x2f0000:0x800000]
    files = unpack_store(bytes(store))
    boot = json.loads(files['boot.json'])
    changed = set()
    for row in boot['app_capabilities']:
        spec = row.get('image_source', {})
        path = PurePosixPath(spec.get('path', ''))
        if len(path.parts) == 4:
            check(path.parts[0] == 'Apps' and path.parent.name.startswith('image-'), str(path))
            changed.add(path.parts[1])
            spec['path'] = str(path.parent.parent/path.name)
    check(changed == NESTED, 'unexpected nested layout')
    size = len(files['boot.json'])
    new = json.dumps(boot, separators=(',', ':')).encode().ljust(size)
    check(len(new) == size, 'boot.json does not fit')
    pages = [(addr, *struct.unpack_from('<HHB', store, addr))
             for addr in range(256, len(store), 256) if addr % 4096]
    oid, = [obj & 0x7fff for addr, obj, span, flags in pages if flags == 0xf8 and span == 0
            and store[addr+13:addr+45].split(b'\0')[0].lstrip(b'/') == b'boot.json']
    for addr, obj, span, flags in pages:
        if obj == oid and flags == 0xfc:
            content = new[span*251:(span+1)*251]
            store[addr+5:addr+5+len(content)] = content
    files['boot.json'] = new
    check(unpack_store(bytes(store)) == files, 'diagnostic SPIFFS mismatch')
    image[0x2f0000:0x800000] = store
    offset = 0xff2000
    image[offset+56:offset+88] = hashlib.sha256(store).digest()
    struct.pack_into('<I', image, offset+92, zlib.crc32(image[offset:offset+92]))
    (folder/'original').symlink_to(source.resolve(), target_is_directory=True)
    (folder/SD).symlink_to((source/SD).resolve())
    with (folder/FACTORY).open('xb') as output:
        output.write(image)
    return folder


def seed(kit, folder):
    inventory, table = bench.seed((kit/'original').resolve(), folder)
    for app in NESTED:
        elf = folder/inventory['apps'][app]['path']
        for src in (elf, elf.with_name('manifest.json')):
            target = src.parent.parent/src.name
            check(not target.exists(), 'fixture path collision')
            shutil.copyfile(src, target)
    return inventory, table
