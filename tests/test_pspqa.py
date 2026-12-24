import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import pspqa  # noqa: E402


def test_each_press_is_filed_once(tmp_path):
    states, out = tmp_path / 'states', tmp_path / 'out'
    states.mkdir(); out.mkdir()
    slot = states / 'NPJH50680_1.00_0.ppst'

    def press(data, t):
        slot.write_bytes(data); slot.with_suffix('.jpg').write_bytes(data)
        os.utime(slot, (t, t))

    press(b'one', 1000)
    (states / 'NPJH50680_1.00_0.undo.ppst').write_bytes(b'old')
    assert pspqa.collect(states, out, now=1001) == []   # still being written
    assert [d.name for d in pspqa.collect(states, out, now=1010)] == ['001']
    assert pspqa.collect(states, out, now=1011) == []
    press(b'two', 1020)                                  # same slot, overwritten
    assert [d.name for d in pspqa.collect(states, out, now=1030)] == ['002']
    assert (out / '001/state.ppst').read_bytes() == b'one'
    assert (out / '002/shot.jpg').read_bytes() == b'two'
