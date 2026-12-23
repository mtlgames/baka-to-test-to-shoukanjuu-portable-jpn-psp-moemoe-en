"""EBOOT.BIN: decrypt to the plain ELF, sign an edited ELF again, and the scenario position table the code holds.

Library: decrypt(signed) -> elf; sign(elf) -> signed; scenarios(elf, sizes) -> elf with the table for those entry sizes.
Never put the plain ELF on a disc image: only PPSSPP boots it."""
import os
import struct
import tempfile
from pathlib import Path

import pyeboot

SC_TABLE = 0x145000   # file offset; per sc.cpk entry u16 first sector (from the CPK's ContentOffset), u16 sector count


def _run(fn, data, *args):
    """fn(infile, outfile, *args) on bytes, without the lines pyeboot prints from C."""
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / "a", Path(d) / "b"
        a.write_bytes(data)
        keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        try:
            ok = fn(str(a), str(b), *args)
        finally:
            os.dup2(keep, 1)
            os.close(keep)
            os.close(null)
        assert ok, f"pyeboot {fn.__name__} failed"
        return b.read_bytes()


def decrypt(signed):
    return _run(pyeboot.decrypt, signed)


def sign(elf):
    out = _run(pyeboot.sign, elf, "1")
    assert out[:4] == b"~PSP" and decrypt(out) == elf, "the signed EBOOT does not decrypt to the ELF"
    return out


def scenarios(elf, sizes):
    """The game finds sc.cpk entries by this table, not by the CPK's index: a stale one hangs on loading a scenario."""
    table, at = b"", 0
    for n in sizes:
        assert n % 2048 == 0, "the checksum must end the entry's last sector"
        table += struct.pack("<HH", at, n // 2048)
        at += n // 2048
    return elf[:SC_TABLE] + table + elf[SC_TABLE + len(table):]
