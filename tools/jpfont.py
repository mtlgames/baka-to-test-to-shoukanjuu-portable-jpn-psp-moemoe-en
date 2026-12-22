"""Glyph index -> character of the text font (USRDIR/DATA/lt.bin): JIS X 0208 levels 0-1 in order, without undefined
cells, the large circle and the box-drawing row, then 24 extra kanji."""


def _jis(row, cell):
    try:
        return bytes([0xA0 + row, 0xA0 + cell]).decode("euc_jp")
    except UnicodeDecodeError:
        return None


CHARS = [c for r in (*range(1, 8), *range(16, 48)) for k in range(1, 95) if (c := _jis(r, k)) and c != "◯"]
CHARS += "吼喩囁囮奢屓恫愕拇檻鬱殲璧絆翔舐贄贅贔邉餞騙傲驕"

if __name__ == "__main__":
    print(len(CHARS))
    assert CHARS[0] == "\u3000" and CHARS[146] == "０" and CHARS[211] == "い" and CHARS[3455] == "腕"
