#!/usr/bin/env python3
"""Build the exact tested A31 firmware using SquashFS tools 4.6.1 on Linux."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zlib
from patch_controller import apply_patch

BASE = '0f4de8352091b7d688a4040e57cacc230c4bfa789454269c2546b2aaa4565ffa'
TARGET = 'cf2c46b12997d0d052b98d2da527aace109e8e08bd6777dc75819793db9b79b9'
HEADER = 0x1e035f
ROOT = 0x1e039f
MARKER = b'# START OF DATA - DO NOT MODIFY\n#\n'
CONTROLLER = b'system/workdir/bin/a01controller'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def patch_pseudo(raw):
    head, data = raw.split(MARKER, 1)
    rows = head.splitlines(keepends=True)
    matches = [r for r in rows if r.startswith(CONTROLLER + b' R ')]
    require(len(matches) == 1, 'Controller entry missing or ambiguous')
    fields = matches[0].split()
    require(len(fields) == 9 and fields[8] == b'0', 'Unexpected controller record')
    size, offset = map(int, fields[6:8])
    modified = apply_patch(data[offset:offset+size])
    delta = len(modified) - size
    output = []
    for row in rows:
        f = row.split()
        # This exact source has no whitespace in regular-file paths.
        if len(f) == 9 and f[1] == b'R':
            pos = int(f[7])
            if f[0] == CONTROLLER:
                f[6] = str(len(modified)).encode()
            elif pos > offset:
                f[7] = str(pos + delta).encode()
            row = b' '.join(f) + b'\n'
        output.append(row)
    return b''.join(output) + MARKER + data[:offset] + modified + data[offset+size:]

def build(source, output):
    original = source.read_bytes()
    require(digest(original) == BASE, 'Unsupported firmware SHA256')
    require(not output.exists(), 'Output already exists')
    env = os.environ.copy()
    env.pop('SOURCE_DATE_EPOCH', None)
    for name in ('unsquashfs', 'mksquashfs'):
        tool = shutil.which(name)
        require(tool is not None, name + ' not found')
        version = subprocess.run([tool, '-version'], capture_output=True, text=True)
        require('version 4.6.1 ' in version.stdout + version.stderr, name + ' must be version 4.6.1')
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work/'root.sq').write_bytes(original[ROOT:])
        subprocess.run(['unsquashfs','-pf',str(work/'original.pseudo'),str(work/'root.sq')],check=True,env=env)
        (work/'patched.pseudo').write_bytes(patch_pseudo((work/'original.pseudo').read_bytes()))
        (work/'empty').mkdir()
        subprocess.run(['mksquashfs',str(work/'empty'),str(work/'new.sq'),'-pf',str(work/'patched.pseudo'),'-noappend','-comp','xz','-b','524288','-mkfs-time','1723804071','-root-time','1704513336','-root-mode','775','-root-uid','0','-root-gid','0','-processors','1'],check=True,env=env)
        fs = (work/'new.sq').read_bytes()
        require(len(fs) == len(original)-ROOT, 'Unexpected filesystem allocation')
        header = bytearray(original[HEADER:ROOT])
        struct.pack_into('>I',header,24,zlib.crc32(fs)&0xffffffff)
        struct.pack_into('>I',header,4,0)
        struct.pack_into('>I',header,4,zlib.crc32(header)&0xffffffff)
        result = original[:HEADER]+header+fs
        require(digest(result)==TARGET,'Rebuilt firmware SHA256 mismatch: '+digest(result))
        with output.open('xb') as stream:
            stream.write(result)
    print('PASS: Exact production firmware SHA256:', TARGET)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    try:
        build(args.source,args.output)
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        parser.exit(1,f'ERROR: {exc}\n')
