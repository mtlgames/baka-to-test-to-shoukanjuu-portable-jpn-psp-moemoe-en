"""Lettering styles for gfx/*.tsv, on top of the two in tools/gfx.py (its STYLES lists the keys): one per label class."""

W, BR = (255, 255, 255, 255), (82, 56, 41, 255)
STYLES = {
    # hud: board labels, tags, stamps, crate
    "hud8": dict(font="ui-bold.ttf", size=8.5, fill=W),
    "hud10": dict(font="ui-bold.ttf", size=10, fill=W),
    "hud11": dict(font="ui-bold.ttf", size=11.5, fill=W),
    "hud-squares": dict(font="ui-black.ttf", size=14, fill=[W, (215, 215, 215, 255)], outline=[(1.6, (16, 16, 16, 255))], squeeze=0.75),
    "hud-equip": dict(font="ui-bold.ttf", size=11.5, fill=W, outline=[(1.2, (40, 40, 40, 255))]),
    "hud-score": dict(font="ui-bold.ttf", size=10, fill=(74, 74, 74, 255)),
    "hud-points": dict(font="ui-bold.ttf", size=12, fill=(74, 74, 74, 255)),
    "hud-tag": dict(font="ui-bold.ttf", size=7.5, fill=(175, 12, 12, 255), squeeze=0.68),
    "hud-stamp-red": dict(font="hand.ttf", size=13, fill=(170, 20, 20, 255), outline=[(0.3, (170, 20, 20, 255))]),
    "hud-stamp-gold": dict(font="hand.ttf", size=15, fill=(170, 115, 0, 255), outline=[(0.3, (170, 115, 0, 255))]),
    "hud-stamp-blue": dict(font="hand.ttf", size=12, fill=(0, 90, 170, 255), outline=[(0.3, (0, 90, 170, 255))]),
    "hud-crate": dict(font="ui-bold.ttf", size=8.5,fill=(12, 92, 10, 255), squeeze=0.7),
    # options, title menu
    "opt": dict(font="ui-bold.ttf", size=13, fill=W),
    "opt-brown": dict(font="ui-bold.ttf", size=13, fill=BR),
    "opt-small": dict(font="ui-bold.ttf", size=11.5, fill=W),
    "opt-small-brown": dict(font="ui-bold.ttf", size=11.5, fill=BR),
    # game logo: white edge, then the purple glow of the original
    "logo-top": dict(font="logo.ttf", size=30, fill=[(236, 196, 48, 255), (232, 150, 56, 255), (214, 92, 88, 255)], slant=0.18,
                     outline=[(0.8, (110, 40, 110, 255)), (2.6, W), (3.6, (190, 90, 200, 150))]),
    "logo-low": dict(font="logo.ttf", size=23, fill=[(240, 62, 92, 255), (238, 40, 140, 255)], slant=0.18,
                     outline=[(0.8, (110, 20, 90, 255)), (2.6, W), (3.6, (90, 170, 190, 150))]),
    "title": dict(font="ui-bold.ttf", size=15, fill=W),
    "title-brown": dict(font="ui-bold.ttf", size=15, fill=(107, 74, 57, 255)),
    # select (stage/character select, result, summon battle)
    "sel-name": dict(font="ui-bold.ttf", size=13, fill=W, outline=[(1, (46, 46, 46, 150))]),
    "sel-battle-name": dict(font="ui-bold.ttf", size=11, fill=W, outline=[(1, (6, 24, 64, 255))]),
    "sel-result": dict(font="ui-bold.ttf", size=11.5, fill=W, outline=[(0.8, (46, 46, 46, 150))]),
    "sel-result-small": dict(font="ui-bold.ttf", size=9.2, fill=W, outline=[(0.6, (46, 46, 46, 150))]),
    "sel-square": dict(font="ui-bold.ttf", size=9, fill=W),
    "sel-count": dict(font="ui-bold.ttf", size=12, fill=W),
    "sel-players": dict(font="ui-black.ttf", size=18, fill=(62, 62, 62, 255), outline=[(1.5, (232, 232, 233, 210))]),
    # 1157_04 (tools/gfx_select.py): serif name with the original's soft blue glow, and the plate label
    "sel-serif": dict(font="slab.ttf", size=13, fill=W, outline=[(1, (148, 244, 255, 60))]),
    "sel-plate": dict(font="ui-bold.ttf", size=9, fill=W),
    "sel-dodge": dict(font="ui-black.ttf", size=17, fill=[(240, 246, 255, 255), (150, 215, 255, 255)],
                      outline=[(2, (6, 24, 64, 255))]),
    "sel-stop": dict(font="ui-black.ttf", size=23, fill=(36, 80, 128, 255), slant=0.25,
                     outline=[(1, W), (2.4, (60, 140, 240, 150))]),
    # extras: menu labels (red, grey), chibi viewer names (26 px cells fixed by the code) and poses, date separator
    "extras-menu": dict(font="ui-bold.ttf", size=13, fill=W, outline=[(1.2, (87, 19, 28, 255)), (2, (0, 0, 0, 91))]),
    "extras-menu-grey": dict(font="ui-bold.ttf", size=13, fill=W, outline=[(1.2, (76, 70, 66, 255)), (2, (0, 0, 0, 91))]),
    "extras-name": dict(font="ui-bold.ttf", size=10, fill=W, squeeze=0.6, outline=[(0.8, (46, 46, 46, 150))]),
    "extras-name2": dict(font="ui-bold.ttf", size=7.5, fill=W, gap=-1, outline=[(0.8, (46, 46, 46, 150))]),
    "extras-pose": dict(font="ui-bold.ttf", size=10, fill=W, outline=[(0.8, (46, 46, 46, 150))]),
    "extras-date": dict(font="ui.ttf", size=10, fill=(100, 74, 55, 255)),
}
