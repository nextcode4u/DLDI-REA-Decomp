"""Extract only the reviewed compact ROMs. Run with --write to regenerate."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import sys
from zipfile import ZipFile
from zlib import crc32

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT.parent / 'block0-archive'
sys.path.insert(0, str(ROOT.parent / 'raw-nand'))
from patch_safe_mode import crc16, patch_stock_rom

# Distinct executable and banner combinations. Never pick by NAND ID.
SOURCES = (
    'ds-fire-card-16gbit-disturbo',
    'ds-linker-16gbit-disturbo',
    'ds-linker-8gbit-patched-safe-mode',
    'expresscard-16gbit-pre-udisk-145', 'n-card-16gbit-disturbo',
    'n-card-8gbit-fireline-banner-janni9009', 'neoflash-mk5-16gbit-janni9009',
    'neoflash-mk5-dx-16gbit-sylverrez',
)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def extract(path):
    with ZipFile(path) as z:
        def member(name):
            key, = [k for k in z.namelist() if Path(k).name == name]
            return z.read(key)
        main, spare = member('main.bin'), member('spare.bin')
    require(len(main) == 262144 and len(spare) == 8192, 'geometry')
    offsets = unpack_from('<8I', main, 0x8000)
    require(offsets[0] == 0x20000, 'unexpected boot layout')
    size, = unpack_from('<I', main, offsets[0] + 0x80)
    blocks = (size + 0x3fff) // 0x4000
    require(0 < size <= 0x20000 and offsets[:blocks] == tuple(
        0x20000 + i*0x4000 for i in range(blocks)), 'unexpected map')
    rom = main[0x20000:0x20000 + size]
    require(crc16(rom[:350]) == unpack_from('<H', rom, 350)[0], 'header CRC')
    src, _, _, length = unpack_from('<4I', rom, 0x20)
    start, _, _, count = unpack_from('<4I', rom, 0x30)
    require(512 <= src < src + length <= start and start + 512 <= size, 'section bounds')
    if count == 56:
        rom, _ = patch_stock_rom(rom)
    require(unpack_from('<III', rom, 0x34) == (0x02380000, 0x02380000, 512), 'DSi ARM7')
    arm7 = rom[start:start + 512]
    if crc16(arm7[:108]) == 0x1a2d:
        payload = arm7[108:164]
    else:
        require(crc16(arm7[:60]) == 0x2382 and
                unpack_from('<II', arm7, 116) == (56, 0x03800000), 'relocation')
        payload = arm7[60:116]
    handoff, = unpack_from('<I', payload, 52)
    require(crc16(payload[:52]) == 0x4b78 and handoff in (0x1918027e, 0x1118027e)
            and all(payload == spare[i*64:i*64+56] for i in (1, 4, 5)), 'boot records')
    require(crc16(rom[:350]) == unpack_from('<H', rom, 350)[0], 'patched header CRC')
    return rom, crc32(rom[src:src + length]), handoff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    hashes = {name: digest for digest, name in (line.split() for line in
              (ARCHIVE / 'SHA256SUMS').read_text().splitlines() if line.strip())}
    manifest = ''
    for name in SOURCES:
        source = ARCHIVE / (name + '.zip')
        require(sha256(source.read_bytes()).hexdigest() == hashes[source.name], source.name)
        rom, arm9, handoff = extract(source)
        rel = name + '/safe-replacement.nds'
        target = ROOT / rel
        if args.write:
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(rom)
        require(target.read_bytes() == rom, rel)
        manifest += f'{sha256(rom).hexdigest()}  {rel}\n'
        print(f'{arm9:08X} {handoff:08X} {name}')
    if args.write:
        (ROOT / 'SHA256SUMS').write_text(manifest)
    require((ROOT / 'SHA256SUMS').read_text() == manifest, 'output checksums')


if __name__ == '__main__':
    main()
