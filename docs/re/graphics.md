# Graphics

Render everything: `python -X utf8 tools/unpics.py work/pics 1000 1001 ...`, then `tools/montage.py` for sheets.

## Picture format (`union.cpk` entries 1000-1187), verified by rendering all of them

- Palettes first: 256 x RGBA8888 (1,024 bytes) each, usually one per strip set, in the same order. Exceptions: 1160 has
  one palette more than sets (set 5 "GOAL" uses palette 6, set 6 bubbles palette 8: look, don't assume); 1159 has 45
  groups of 4 palettes of 16 colours.
- Then strip sets: `u32 count, u32 offset of strip 0, ... , u32 end` (offsets from the set header, header padded to 16),
  each strip = `u32 raw size, 12 zero bytes, one gzip member` (zero mtime, XFL 4, OS 3). The strips of a set join into one
  texture, 8bpp (1159: 4bpp), swizzled in 16x8-byte blocks. The width isn't stored: 512, or 256 for most atlases, 128 for 1163 and
  1160 set 7, 128x64 for 1159. A 480x272 screen sits in 512x272.
- 1105-1146 (character portraits) have a `MAP\0` part table between palette and strips. 1179-1187 (menu chibis) are not
  decoded: animation frames of chibis in an unswizzled layout. No text expected; look at them in the tour.
- 1148, 1156: 2 KB, one palette and zeros. 1154: `ICON0.PNG` + `PIC1.PNG` for the save data, byte-identical to the disc's.
- 1173-1178, 1188, 1189: GIM / OMG models (summon effects, the roulette). Digits only, no Japanese.
- `pr.bin` atlas (P1): 512 px wide, 4bpp, swizzled, no palette beside it. The 8bpp textures at 0x10000 (P2) and 0x19000 (P3, P4)
  have none either, and it was not found in any file or in RAM: `PAL_P2`-`PAL_P4` in `tools/sysmsg.py` were measured on the
  screen by painting every index into the texture. Pinks and blues lie between the greys, so never draw with a ramp of indexes.

## Survey: every picture with Japanese on it

From the static sweep of every entry (the 20-odd sheets were read at 1:1), the three movies and the disc images. The
marker tour (phase 5) must confirm that nothing else stays Japanese. `Set` = strip set number in the entry.

| ID | Source | Japanese | Screen |
|---|---|---|---|
| P1 | `pr.bin` 0x0 (rows of 16 px) | system-message fragments joined at run time: セーブ ロード オプション スクリーンショット タイトル おまけ / は いいえ クイック この名前で しました を行います よろしいです / セーブして ゲームを終了しますか？ これで に戻ります に戻る / 名前を入力してください プロローグを スキップしますか？ + 9 character names / メモリースティック UMD digits 記録メディア / をチェックしています … が完了しました 作成しますか？ / 既にデータが存在します 上書きしますか？ 空き容量が不足しています / 指定の データを ここまでの の抜き差しを行ったり には保存されません 新規 / ロードできるデータがありません セーブされていないデータは する場合は / データが壊れているためロードできませんでした プレイ結果を保存 / データのセーブには 以上の空き容量が必要です MB KB されます / このままゲームを始めますか？ 済みです 現在の を削除し 再度 / ゲームデータのインストールには チェックを中止 が使用可能になりました / 電源を切ったりしないでください 失われます ゲームをやりなおしますか？ | every save/load/confirm box. English word order needs the fragment tables in the EBOOT changed, or whole sentences drawn |
| P2 | `pr.bin` 0xF000 | ○決定 ×終了 | quick-save window |
| P3 | `pr.bin` 0x19000 (gzip strip set, 256x192, 8bpp, swizzled) | ○撮影 △ウインドウ 表示 消去 ×終了 □スキップ 次へ | button prompts: screenshot mode shows 撮影 and 終了 (sprite numbers at 0x132300-0x132320; scenes `story_screenshot`, `board_screenshot`, the others forced by `prompts`), the match result pages スキップ and 次へ |
| P4 | same texture, rows 0-15 and 160-175 | © 2011 Kenji Inoue／PUBLISHED BY ENTERBRAIN.INC.／バカとテストと召喚獣2製作委員会 ©Kenji Inoue／角川書店, in two halves | title screen, bottom line |
| 1072 | set 0 | rules text, 7 lines (各個人に仮想通貨が与えられ、…) | prologue overlay |
| 1073 | set 0 | 賞品については、実現可能な限り学生の希望を尊重する | prologue overlay |
| 1074 | set 0 | blackboard with the 4 rules, handwritten | prologue CG |
| 1083 | set 0 | book cover オレとオマエの初恋嵐！ 金色追憶版 | CG |
| 1091 | set 0 | gate sign 学校法人 文月学園 (small) | background |
| 1099 | set 0 | 角川書店 publisher logo | boot logo; company logo, keep |
| 1103 | set 0 | この作品はフィクションであり、… (2 lines) | boot notice |
| 1104 | set 0 | ＜ご注意＞ anti-piracy notice (5 lines) | boot notice |
| 1147 | set 1 | game logo; 最初から 続きから オプション おまけ インストール フリープレイ, white and brown copies | title |
| 1149 | set 1 | option labels, two colours each: メッセージ ボリューム システム ボイス アウト インストール データ スキップ スピード オート, BGM SE, 14 character names + その他, 遅い 普通 速い 瞬時 オン オフ 既読のみ 既読／強制 個別設定 なし | options |
| 1150, 1151 | set 1 | 年 月 日 in the date font (the rest is English) | save, load: two entries with the same layout, redraw both |
| 1152 | set 1 | SD観賞 ランキング アルバム サウンド シーン再生, two colours | extras menu |
| 1152 | set 4 | 達成率 | album |
| 1152 | set 8 | 達成率 | scene replay |
| 1152 | set 11 | 9 given names; 待機 歩行(前) 歩行(後) 喜び ショック 勝利 敗北 休み | chibi viewer |
| 1157 | set 1 | 9 names; スタート地点 チェックポイント ジャンプ 一回休み カード 強制移動; ターン数 GP数 | stage / character select |
| 1157 | set 4 | 9 names in serif over their romaji (AKIHISA YOSHII ...), 得意科目 | character select. The romaji there is the game's own spelling: YUJI SAKAMOTO, KOHTA TSUCHIYA, SYOHKO KIRISHIMA, YUKO KINOSHITA |
| 1158 | set 1 | 9 names, two sizes | result screen |
| 1160 | set 0 | 温室みかん on the orange crate (first piece of equipment) | board, equipment picture |
| 1160 | set 2 | 机 椅子 ロッカー 黒板 教卓 掃除用具 観葉植物 時計 給水器 窓 | board, equipment kinds |
| 1160 | set 3 | board HUD, about 60 labels: あと マス; ルーレット カード マップ確認 委任 システム オプション セーブ ロード タイトルに戻る リスタート スクリーンショット; ターン ターン終了 マップON OFF; はい いいえ 買収 バトル 何もしない; エリア 所持備品 売却額GP ステージメニュー マップを確認する 確定 ルーレットストップ 勝利条件 残りターン 目標表示 目標GP ミニマップ表示 現在の試験科目 試験内容 システム 戻る; 位 x5; 点 採点結果 科目 出題 回答率 正答率 所持金 GP総数; stamps たいへんよくできました。 よくできました。 もうすこしがんばりましょう。; tags 買収 召喚 カード 休み | board |
| 1160 | set 5 | そこまで！ 一回休み 周達成！ チェックポイント通過！ エリアを独占しました エリア独占が崩れました 試召戦争開始 カードGET!! 即時発動カード 回復試験 | board banners |
| 1160 | set 7 | 高校 / 中学校 / 小学校 + subject, 23 labels (国語 英語 数学 古典 生物 物理 化学 現代社会 世界史 日本史 地理 政治経済 保健体育 理科 社会 算数) | test subject |
| 1161 | set 1 | 回避！ そこまで！ + 9 names | summon battle |
| 1163 | sets 8, 15 | 買収 struck through | card |
| 1163 | set 23 | 買収額 x1/2 | card |
| 1163 | set 24 | 所持金 x2 | card |
| 1163 | set 27 | SCORE 同点化 | card |
| 1165 | sets 11 (and its neighbour) | gate sign 学校法人文月学園, isometric | board map 2 |
| 1167 | sets 0, 1, 5, 6, 8-10, 13, 14, 17-19 | faint game logo in the backdrop | board map 4; follows the logo ruling (D5) |
| 1171 | set 4 | gate sign 学校法人文月学園 | board map 8 |
| 1172 | set 1 | リトライしますか？ | game over |
| X1 | `ICON0.PNG`, `PIC1.PNG` (3 places each: `PSP_GAME/`, `INSDIR/`, `USRDIR/DATA/`) and entry 1154 | game logo, © line | XMB, save data |
| M1 | `op.pmf` (77 s) | name cards of 9 characters with CV names, logo twice, and on the backs of two spinning cards | opening |
| M2 | `ed.pmf` (51 s) | the whole staff and cast roll over CGs, © line | ending; D3: English |
| M3 | `MOV_PR.pmf` (4 s) | long rules text scrolling past fast, white on black | prologue |

English files: `gfx/out/ENTRY_SET.png`, `gfx/xmb/` (X1), `tools/sysmsg.py` (P1-P4), `tools/gfx_movies.py` (M1-M3);
`tests/test_gfx.py` checks this table against them. Left on purpose:
- 1152 set 11: "Hide-/yoshi" is on two lines, because a name's sprite is 26 px wide and the code steps 26 px from name to name.
- M1: the pale names printed on the floor between two name cards, 2-4 moving frames each; the Japanese logo, sideways, on the backs of two
  spinning cards (about frames 1584-1587 and 1792-1799), sharp for a frame or two; bits of the old letters beside the giant words
  for a few frames (frames 124 and 130).
- M2: names in the staff roll with no public romanization have their usual reading, unconfirmed: any of them may be wrong
  except the cast (voice actors), Kenji Inoue and Yui Haga.

Cards (1163) have a picture and no name or description text anywhere on the disc. Chapter cards don't exist: the game
goes from story straight to the board (the banner 試召戦争開始 is in 1160 set 5).

## Writing pictures back

Same pixel size, same palette, `swizzle()` in `tools/unpics.py`, gzip each strip again, rewrite the set's strip offsets.

**Set offsets are hard-coded in the EBOOT** (verified: each table equals the offsets found in the file). u32 tables, file
offset in the decrypted ELF: 1147 0x14466C, 1149 0x1446A0, 1150 and 1151 0x1446BC, 1152 0x144728, 1157 0x144788,
1158 0x1447A8, 1161 0x144804, 1159 0x14490C, 1160 0x1449EC, 1162 0x144A30, 1163 0x144AE0, 1164 0x144BC0, 1165 0x144C50,
1166 0x144CE0, 1167 0x144D80, 1168 0x144E10, 1169 0x144EA0, 1170 0x144F30, 1171 0x144FB0, 1172 0x144FF8. In the files,
sets start on 2,048-byte steps, with 192-1,984 zero bytes free after each. So a redrawn set must fit its old slot (strip
sizes may change inside it), or its table must be patched and the entry rebuilt larger. An entry
with one set (CGs 1000-1104) has no such table, but must keep its sector count too (`containers.md` §CPK).

**Checksums at two levels** (`cpkx.seal`, `containers.md`): in the 21 entries with several sets, each set is a sealed
file of its own, from its header to the last 16 bytes before the next set (verified: all 308 sets reseal to the same
bytes). Reseal the set, then the entry.

**Verified by booting an edited disc:** entry 1103 with other pixels, gzip members of other lengths, new strip offsets
and a new trailer loads and shows the edit.
