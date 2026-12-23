/* Proportional text for every place that draws the game's fonts. Built and linked into the EBOOT by tools/engine.py;
   what each game function does: docs/re/text-engine.md.

   The game puts one glyph in each SIZE-texel cell of a texture and shows the cells STEP (SIZE - 2) px apart. So a line is
   drawn here pixel by pixel into the cell that shows that pixel, and the last SIZE - STEP texels of a cell stay empty.
   The drawing side of the game needs no change: it still gets a number of cells.

   The game passes arguments 5-8 in t0-t3, C here takes them on the stack: the entry_* stubs convert. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

enum { GLYPHS = 0xD98, NEWLINE = 0xFFFE, END = 0xFFFF, PAREN = 0x29, LETTER_J = 191 };

/* game code and data, addresses in engine.py */
extern u8 *section(u32 n);                                      /* pr.bin section; 9 = the 14 px font */
extern const u16 *board_string(u32 table, u32 index);
extern void wrap(u32 max_col, u32 max_row);                     /* cursor past the last column -> next row */
extern void record(u32 glyph), record_newline(void);            /* text for the quick save list */
extern u8 cursor[];                                             /* +0 column, +1 row, +2/+3 limits, +12 u16 wait, +16 record */
extern u8 typed[];                                              /* column, row of the message being typed */
extern const u16 *message_pc;
extern const u8 *font18;
extern u8 *work;
extern u8 chat[];                                              /* +0xD column, +0xE row, +0x48 texture */
/* own variables */
extern u16 pen_story, pen_chat, last, first;                    /* last: the glyph drawn before; first: see first_row() */
extern u8 board;                                                /* 1: cells are shown SIZE px apart */

__attribute__((noinline)) u32 advance(u32 g, const u8 *font, u32 size, u32 step) {
    u32 a = 0;
    if (g < GLYPHS)
        a = size == 18 ? font[g * 92 + 90] : font[g * 56 + 3] >> 4;
    return a ? a : step;   /* Japanese glyphs fill a cell */
}

u32 cells(int pen, u32 step) {
    u32 n = 0;
    for (; pen > 0; pen -= step)
        n++;
    return n;
}

/* returns the new pen */
u32 draw(u32 g, const u8 *font, u8 *dst, u32 pen, u32 colour, u32 stride, u32 size, u32 step) {
    u32 kern = size == 18 ? 3 : 2, next, cell = 0, x, y;
    if (g == LETTER_J && pen > kern && last)   /* its hook goes under the letter before it (not a space, 0), else "Hime ji" */
        pen -= kern;
    last = g;
    next = pen + advance(g, font, size, step);
    if (g >= GLYPHS)
        return next;
    font += g * (size == 18 ? 92 : 56);
    for (; pen >= step; pen -= step)
        cell += size;
    for (y = 0; y < size; y++) {
        u32 c = cell, r = pen;
        for (x = 0; x < size; x++) {
            u32 v = font[x >> 2] >> (x & 3) * 2 & 3;
            if (size == 14 && x == 14)
                break;
            if (v) {
                u32 at = c + r;
                dst[at >> 1] |= v + 3 * colour << (at & 1) * 4;
            }
            if (++r == step) {
                r = 0;
                c += size;
            }
        }
        font += size == 18 ? 5 : 4;
        dst += stride >> 1;
    }
    return next;
}

/* 0x82BA0: one glyph of a message at the cursor */
u32 story_glyph(u32 g, u8 *texture, u32 wait, u32 colour) {
    if (cursor[16] == 1)
        record(g);
    if (cursor[0] == 0)
        pen_story = 0;
    pen_story = draw(g, font18, texture + cursor[1] * (18 * 256), pen_story, colour, 512, 18, 16);
    cursor[0] = cells(pen_story, 16);
    wrap(cursor[2], cursor[3]);
    *(u16 *)(cursor + 12) += wait & 0xFF;
    return 1;
}

/* called for 0x82BA0 by the typing code: two letters a tick, so English takes about as long as Japanese */
u32 type_glyphs(u32 g, u8 *texture, u32 wait, u32 colour) {
    const u16 *pc = message_pc;
    u32 n = 1;
    story_glyph(g, texture, wait, colour);
    if (pc[1] < GLYPHS) {
        story_glyph(pc[1], texture, 0, colour);
        n = 2;
    }
    typed[0] = cursor[0] - 1;   /* the caller adds 1 */
    typed[1] = cursor[1];
    return n;
}

/* Name plate d: +0 shown, +1 cells, +4 offset, +6 step, +8 mode, +10 most cells, +16 and +20 texture */
/* 0x82548 without a string */
void clear_name(u32 none, u32 colour, u8 *d) {
    d[0] = d[1] = 0;
    *(u16 *)(d + 4) = *(u16 *)(d + 6) = 0;
    d[24] = 0xFF;
}

/* 0x82708: the speaker name of a message, p at its FFF0. Returns how many words to skip. */
u32 story_name(const u16 *p, u32 colour, u8 *d) {
    u32 n = 0, pen = 0, open = 1;
    const u16 *s = p + 2;
    if (p[1] != END && *(u8 **)(d + 20))
        for (; s[n] != END; n++) {
            if (s[n] == PAREN)
                open = 0;
            if (open) {
                if (cursor[16] == 1)
                    record(s[n]);
                pen = draw(s[n], font18, *(u8 **)(d + 20), pen, colour, 512, 18, 16);
            }
        }
    if (!pen)
        clear_name(0, 0, d);
    else {
        d[0] = 1;
        int room = d[10] * 16 - pen;   /* modes: 0 left, 1 right, 2 centred, 3 spread out (centred here), by pixels */
        d[1] = cells(pen, 16);
        *(u16 *)(d + 4) = room < 0 || !d[8] ? 0 : d[8] == 1 ? room : room >> 1;
        *(u16 *)(d + 6) = 16;
        if (cursor[16] == 1)
            record_newline();
    }
    return p[1] == END ? 0 : n + 1;
}

/* called by 0x58794: one glyph of board chatter */
void chat_glyph(u32 g, const u8 *font) {
    if (chat[0xD] == 0)
        pen_chat = 0;
    pen_chat = draw(g, font, *(u8 **)(chat + 0x48) + chat[0xE] * (14 * 128), pen_chat, 2, 256, 14, 12);
    chat[0xD] = cells(pen_chat, 12) - 1;   /* the caller adds 1 */
}

/* called for 0x82344 by 0x583D8: copy the speaker name of board chatter. v0 = its length, v1 = its cells */
unsigned long long chat_name(const u16 *s, u16 *dst) {
    const u8 *font = section(9);
    u32 n = 0, pen = 0, open = 1;
    for (; s[n] != END; n++) {
        if (s[n] == PAREN)
            open = 0;
        if (open) {
            *dst++ = s[n];
            pen += advance(s[n], font, 14, 12);
        }
    }
    *dst = END;
    return n | (unsigned long long)cells(pen, 12) << 32;
}

/* 0x8212C: a whole string; contiguous (0 in the original): cells are shown SIZE px apart */
void string(const u16 *s, u32 stride, u32 colour, u8 *dst, const u8 *font, u32 size, u32 contiguous) {
    u32 pen = 0, step = board | contiguous ? size : size - 2;
    if (!dst)
        return;
    for (; *s != END; s++)
        if (*s == NEWLINE) {
            dst += (stride >> 1) * size;
            pen = 0;
        } else
            pen = draw(*s, font, dst, pen, colour, stride, size, step);
}

/* 0x81F54: copy a string, note its rows' cells in w (+0 longest, +1 rows, +4... each). cap: most characters, + 0x100 for
   the 14 px font, + 0x200 for cells shown without overlap (engine.py sets it at the callers). Counts rows as the original
   does. */
u16 *copy(u8 *w, u16 *dst, const u16 *s, u32 cap, u32 mode) {
    u8 dummy[28];
    u32 size = cap & 0x100 ? 14 : 18, step = cap & 0x200 ? size : size - 2, pen = 0, rows = 0, n, i;
    const u8 *font = size == 14 ? section(9) : font18;
    if (!w)
        w = dummy;
    for (i = 0; i < 28; i++)
        w[i] = 0;
    for (cap &= 0xFF; cap; cap--, s++) {
        if (*s == END || (mode && *s >= GLYPHS))
            break;
        *dst++ = *s;
        if (*s == NEWLINE) {
            n = cells(pen, step);
            if (rows == 0 && w == work + 0x48000)
                first = pen;
            if (w[0] < n)
                w[0] = n;
            if (w[1] < 21) {
                w[4 + w[1]++] = n;
                rows++;
            }
            pen = 0;
        } else
            pen += advance(*s, font, size, step);
    }
    n = cells(pen, step);
    if (rows == 0) {
        if (w == work + 0x48000)
            first = pen;
        w[0] = w[4] = n;
        w[1] = 1;
    }
    return dst;
}

/* a board window's entry e: up to four strings, +0x18 u16 index, +0x20 u8 table; w+10 = 1: each on its own row, else joined.
   Cells of row number want, or of the longest row for want = -1 */
__attribute__((noinline)) u32 window_cells(const u8 *w, u32 entry, int want) {
    const u8 *e = w + entry * 20, *font = section(9);
    u32 most = 0, size = w[8], row = 0, pen = 0, i;
    if (size != 14)
        font = font18;
    for (i = 0; i < 4; i++) {
        u32 index = *(const u16 *)(e + 0x18 + 2 * i);
        const u16 *s;
        if (index >= 0x81)
            continue;
        for (s = board_string(e[0x20 + i], index); *s != END; s++)
            if (*s == NEWLINE) {
                if (want < 0 ? most < pen : row == want)
                    most = pen;
                row++;
                pen = 0;
            } else
                pen += advance(*s, font, size, size);
        if (w[10] == 1) {
            if (want < 0 ? most < pen : row == want)
                most = pen;
            row++;
            pen = 0;
        }
    }
    if (want < 0 ? most < pen : row == want)
        most = pen;
    return cells(most, size) | most << 8;   /* pixels for the frame and the centring (engine.py) */
}

/* 0x538FC */
u32 window_longest(const u8 *w, u32 entry) {
    return window_cells(w, entry & 0xFF, -1);
}

/* 0x53A20 */
u32 window_row(const u8 *w, u32 entry, u32 row) {
    return window_cells(w, entry & 0xFF, row & 0xFF);
}

/* called for 0x534E4 where a board string is centred by its length: pixels, the callers' sums are patched for it (WORDS) */
u32 title_width(u32 table, u32 index) {
    const u16 *s = board_string(table & 0xFF, index & 0xFFFF);
    const u8 *font = section(9);
    u32 pen = 0;
    for (; *s != END; s++)
        pen += advance(*s, font, 14, 14);
    return pen;
}

/* called for 0x741FC and 0x74248, which count the letters of a profile's or stage's first line to centre it: its pixels, as
   copy() noted them (engine.py) */
u32 first_row(void) {
    return first;
}

/* called for 0x13D78, the boot loader's step: when the fonts are in memory, point the string tables at the English strings
   behind the glyphs of lt.bin: count, then (vaddr of the pointer, offset in lt.bin) each */
extern u32 load_files(void);
extern u8 module[];   /* vaddr 0 */
extern const u8 *font18;
u32 load_strings(void) {
    u32 done = load_files(), n;
    const u32 *t = (const u32 *)(font18 + 0x4E7B0);
    if (done == 1)
        for (n = *t++; n; n--, t += 2)
            *(const u8 **)(module + t[0]) = font18 + t[1];
    return done;
}

__asm__(
    ".set noreorder\n"
    ".section .text.entry_string,\"ax\",@progbits\n.globl entry_string\nentry_string:\n"
    "addiu $sp, $sp, -32\nsw $ra, 28($sp)\nsw $8, 16($sp)\nsw $10, 24($sp)\njal string\nsw $9, 20($sp)\n"
    "lw $ra, 28($sp)\njr $ra\naddiu $sp, $sp, 32\n"
    ".section .text.entry_copy,\"ax\",@progbits\n.globl entry_copy\nentry_copy:\n"
    "addiu $sp, $sp, -32\nsw $ra, 28($sp)\njal copy\nsw $8, 16($sp)\n"
    "lw $ra, 28($sp)\njr $ra\naddiu $sp, $sp, 32\n"
    /* 0x82260 for board windows: eight arguments in registers, passed on untouched */
    ".section .text.entry_board,\"ax\",@progbits\n.globl entry_board\nentry_board:\n"
    "addiu $sp, $sp, -16\nsw $ra, 12($sp)\nlui $24, %hi(board)\nori $25, $zero, 1\njal draw_texture\n"
    "sb $25, %lo(board)($24)\nlui $24, %hi(board)\nsb $zero, %lo(board)($24)\n"
    "lw $ra, 12($sp)\njr $ra\naddiu $sp, $sp, 16\n"
    ".set reorder\n");
