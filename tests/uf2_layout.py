"""Reject malformed UF2 and writes outside the pinned board application linker regions."""
import struct
import sys
from pathlib import Path

REGIONS = {"M1": (0x26000, 0xD4000), "Wio": (0x27000, 0xD4000)}
FAMILY = 0xADA52840

def verify(data, target="M1"):
    start, end = REGIONS[target]
    if not data or len(data) % 512:
        raise ValueError("Invalid UF2 file size")
    count = len(data) // 512
    numbers, addresses = set(), set()
    for offset in range(0, len(data), 512):
        magic0, magic1, flags, address, size, number, total, family = struct.unpack_from("<8I", data, offset)
        end_magic, = struct.unpack_from("<I", data, offset + 508)
        if (magic0, magic1, end_magic) != (0x0A324655, 0x9E5D5157, 0x0AB16F30):
            raise ValueError("Invalid UF2 magic")
        if flags != 0x2000 or family != FAMILY:
            raise ValueError("Unexpected UF2 flags or family")
        if size != 256 or address % size or address < start or address + size > end:
            raise ValueError(f"Outside {target} application or invalid alignment: {address:#x}+{size}")
        if number >= count or total != count or number in numbers or address in addresses:
            raise ValueError("Inconsistent UF2 block number/count or duplicate address")
        numbers.add(number)
        addresses.add(address)
    if start not in addresses:
        raise ValueError(f"Missing {target} application start")
    return count, min(addresses), max(addresses) + 256

if __name__ == "__main__":
    target = sys.argv[2] if len(sys.argv) > 2 else "M1"
    count, start, end = verify(Path(sys.argv[1]).read_bytes(), target)
    print(f"{target} UF2 layout OK: {count} blocks, {start:#x}..{end:#x} (exclusive)")
