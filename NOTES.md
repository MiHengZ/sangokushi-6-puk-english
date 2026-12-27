# RTK VI with Power Up Kit — English translation patch: technical notes

## Current state (1.6.4, 2026-12-26)
Player-facing instructions: README_EN.txt (also opened by the launcher's "Read Me First" in English mode).

The build sources were recovered from the released 1.6.3 files on 2026-12-23 (the working copy of 1.0-1.6.2 was lost).
They reproduce all 11 released files and San6WPK_EN.patch byte for byte. **Commit tools/, tr/ and art/ with every release.**

### Build
```
python3 tools/build_all.py GAME_DIR OUT_DIR            # San6WPK_EN.exe + the 10 .EN files
python3 tools/build_all.py GAME_DIR OUT_DIR 1.6.4      # also San6WPK_EN.patch (set PATCH_VERSION in tools/layouts.py)
```
- GAME_DIR = original Steam files (never modified). fonts/ needs tahoma.ttf, tahomabd.ttf, msmincho.ttc from Windows.
- work/San6WPK_unpacked.exe (DRM-free) is created from GAME_DIR if missing. Test builds get new names (San6WPK_EN_testNN.exe).
- Python packages: Pillow, numpy, opencv-python, cryptography. Also binutils.

### Where things are
- tr/strings_en.csv: EXE strings by address; empty english = stays Japanese. tr/string_refs.json: where each one is used.
  More strings: `python3 tools/addstrings.py VA "English"`.
- **Leave the short event names Japanese** (使者, 兵士, 文官, 献帝, 老仙, 南華 at 0x7716B4-0x7716DC and similar): the game refuses
  names over 4 bytes ("Name HIDE", no portrait). They are translated on screen through tr/scenario_names.csv.
- tr/scenario_names.csv: names translated on screen (ranks, items, places, kingdoms, event characters).
- tr/ui_en.csv: dialogs, menus, string tables. (out/ui_en.csv is only a copy.)
- tr/dialog_layouts.tsv: exact final position/size of moved controls, applied last (layouts.apply_final).
- tr/icon_pixels.json: changed pixels of six small icons.
- art/battle_titles/*.png + tools/sslgtitles.py: Tactical Simulation battle titles, one picture per word.
- tools/asm/names.s: name getters, long names, kingdom names (section .rtk6). tools/asm/windows.s: War Council wrapping,
  movie scaling, panel dragging, ruler label (section .rtkP). Call sites: SITES in build_names_patch.py, HOOK_SITES in patches.py.
- Outdated, don't run: tr/merge.py, tr/make_strings.py, tr/batch*.tsv (would overwrite newer translations).

### Terms
- Officer stats: LDR, STR (武力, "strength"; was WAR up to 1.6.3), INT, POL.

### Dialog layouts (tools/layouts.py)
- PRE_FIT: after font rescaling, before autofit, in scaled DLU -> prefer relative edits. POST_FIT: after autofit.
- tr/dialog_layouts.tsv wins over both; edit it for small moves.
- Controls placed by code: patches.RECT_OVERRIDES (MoveWindow hook, keyed by return address) and CODE_CONSTANTS.

### Messages (tools/msgbuild.py)
- tr/msg_b12.tsv, tr/msg_b61.tsv, tr/msg/bNNN.tsv: MSG-block-number <tab> text <tab> optional width in px. Entries that are
  missing stay Japanese. Block format: count, that many pointers, entries.
- Soft wrapping with Tahoma 8 widths; per-block widths in WIDTH (default 200 px).
- MONO_RANGES: Captive / Recruit speech bubbles (dialog 307, VOCtrl 5580) use a fixed-pitch font, 7 px per byte.
- Speaker literals stay Japanese; the NPC dictionary (tr/scenario_names.csv) translates them at display time.
- Block 46 (War Council) is not wrapped at build time: the bubble text object (0x4769D4, Tahoma 10, 4 lines per page)
  is word-wrapped at runtime by tools/bubblewrap.c (hooks 0x5B21CF text-object layout, flag set around the
  War Council call at 0x476CE3), measuring the real text after names/numbers are filled in.
- Troop estimates: 約/ごく少数 -> "about " / "very few" (mid-sentence in messages).

### Long names for created officers
- Extra letters packed into the Reading field (+0x29, 11 bytes = 13 five-bit codes): routines in tools/asm/names.s
  (originally C, longnames.c, lost).
- Create Officer name boxes accept 12 letters (LimitText 0x59372B/3B/4B); reading kana check skipped (0x595E3C).

### Officer Biography (dialog 305)
- Blocks 1-6 use msgbuild.wrap_even at BIO_WIDTH (354 px); max 4 lines, the build stops if one is longer. The text box (238 DLU =
  357 px) and the frame around it are rows of tr/dialog_layouts.tsv; change both together.

### Save files
- Save header description field is 60 bytes: keep save descriptions <= 55 characters.

### Launcher (launcher/)
- San6WPK_EN_Launcher.cs (C#, .NET Framework 4 WinForms) + build_launcher.bat (csc on the player's PC; prints the
  Steam Launch Options line and copies it to the clipboard). Steam needs the full path, so the line is generated per install.
- Artwork (background bitmap 200, button bitmaps GAME/README/LINK/MANUAL/QUERY/LINKEN/LINKMG/EXIT + U/F/D/X states)
  read at runtime from San6WPK_Launcher.exe; English labels drawn over the blanked button face. Nothing of Koei's shipped.
- Language choice in San6WPK_EN_Launcher.ini (Language, GameJP, GameEN, ReadmeEN). Hidden while the game runs, so
  Steam keeps counting play time.

### Open items
- Patcher/installer: generate San6WPK_EN.exe (DRM removal + patches) and the .EN files on the player's machine,
  so no Koei file is distributed.

## History (older notes)
## tools/
- ls11.py          Koei LS11 archive codec (message.s6). unpack()/pack(), verified round-trip.
- msgtool.py       message block parser/renderer/rebuilder (lossless; recalculates pointer tables).
- exestr.py        PE section info + Shift-JIS C-string scanner for the EXE.
- rsrc.py          PE resource walker: dialogs, menus, string tables.
- scenario.py      officer record layout in SNDATAxx.S6 (650 records x 650 bytes at 0x17D04).
- unsteamstub.py   removes SteamStub 3.1 (x86) from San6WPK.exe -> plain EXE.
- sjis_scan.py     generic Shift-JIS run finder / entropy.

## dumps/
- RTK6_text_inventory.xlsx  all text, one sheet per source; fill the yellow columns.
- messages.csv, exe_strings.csv, exe_resources.csv, officers.csv, scenario_tables.csv
- gaiji_chart.png  custom characters of S6GAIJI.TTE ({G:Exxx} tags).

## work/
- San6WPK_unpacked.exe  DRM-free copy of your EXE (for analysis; not for distribution).
- name_candidates.txt   functions to audit for officer-name field access.

## Key facts
- Text control codes in messages: {T} text start, newline = 0A 01 22, {05 05 05} wait, {02 xx yy} variables.
- Officer object (in memory): family +0x1A, given +0x1F, courtesy +0x24, reading +0x29 (5 bytes each).
  Getters: 0x40570B family, 0x40572F given, 0x405753 courtesy, 0x40595C reading (return char*).
- Dialog font: MS PMincho 9pt in 152 dialog templates.

## Milestone 1 — officer-name getter test (test/)
- build: python tools/build_names_patch.py work/San6WPK_unpacked.exe test/San6WPK_EN_test.exe test/test_names.csv
- New section .rtk6 at VA 0x8A1000: code (lookup + hooks) and name table at 0x8A2000 (650 x 96 bytes:
  family[20] given[20] courtesy[20] full[36]). Slot = (obj - [0x80D484 or 0x81BAD0]) / 0x120.
- Hooked getters: 0x40570B family, 0x40572F given, 0x405753 courtesy, 0x4056C3 full name (446 callers).
- Internal funcs kept on original Japanese fields: 405777 4057B6 4057F5 405886 4058F1 40FDEC 592FB7 5966F6.
- Authenticode certificate removed (invalid after patching).

## Milestone 1b — officer window layout (dialog 262)
- tools/dlglayout.py edits dialog templates in place (positions/sizes only); tools/layouts.py holds per-dialog English layouts.
- 262 (武将情報): width 188 -> 244 DLU. Name 56 DLU, courtesy 44, affiliation 56, rank 85; stat grid and lower half stretched proportionally.
- Test names: 35 officers of SNDATA05 (Chibi era: Cao Cao / Liu Bei / Sun Quan ... are rulers). Jin Xuan = stress test (21-char name, 15-char courtesy).
- Faction table: SNDATA at 0x7EF68, 27 records x 0xC0, ruler slot u16 at +10.
- Romanization note: cp932 has no ü, so Lü Meng -> "Lu Meng" (Koei style).

## Decisions (2026-11-20)
- Order: interface first (resources, menus, EXE UI strings), officer names after.
- UI font: Tahoma. Terminology: Koei's English RTK conventions where they exist. Review: glossary first, then batches.
- Officer names: family first (Liu Bei), companion .EN file per save.

## Glossary (glossary/)
- RTK6_glossary.xlsx: 354 terms for review (yellow column = changes). terms.tsv = source list.

## Milestone 2 — resource rebuilder + Tahoma (test/San6WPK_EN_test3.exe)
- tools/build.py OUT.exe [--names csv] [--ui csv] [--font Tahoma 8]  — one-step build from work/San6WPK_unpacked.exe
- tools/rsrcbuild.py: full resource tree parse/rebuild (all 263 resources round-trip byte-exact); new section .rsrcE.
- tools/uitext.py: dump/apply UI text; keys DLG-<id>-T / DLG-<id>-<index> / MENU-<id>-<path> / STR-<id>. dumps/ui_text.csv = 2,226 rows (replaces the older exe_resources.csv keys).
- All dialogs converted to DIALOGEX with Tahoma 8pt, ANSI charset. Coordinates rescaled per original font so pixel layout is unchanged (max 0.75 px):
  MS PMincho 9pt base units 7x12, MS Mincho 9pt 6x12, Tahoma 8pt 6x13 (tools/fontmetrics.py, fonts/). Text rows <=10 DLU keep height (13 px font).
- fonts/: tahoma.ttf, tahomabd.ttf, msmincho.ttc (copied by user; used for measuring text).

## Batch 1 — interface resources translated (test/San6WPK_EN_test4.exe)
- tr/batch1_menus.tsv + batch1_dialogs.tsv (Japanese -> English), batch1_strings.tsv (string tables by key),
  batch1_overrides.tsv (per-key short forms for embedded panels). tr/merge.py -> tr/ui_en.csv (2,002 rows, all ASCII).
- Build: python tools/build.py OUT.exe --names test/test_names.csv --ui tr/ui_en.csv
- tools/autofit.py widens popup dialogs so text fits (insert width at the overflow edge: shift right, widen spanning controls) -> column alignment kept.
  Embedded child panels (city 277/299, traps 163, battle 409/410/422) keep their size and use short forms.
- tools/overflow.py OUT.exe report.csv: measures every label with Tahoma metrics.
- Known transitional issue: text the game draws itself with ANSI calls shows Japanese as mojibake under Tahoma (Western charset). Disappears as EXE strings / messages get translated.

## test5 fixes
- Dialog hotkeys restored in the original visible style "Text (&X)" with the original letters (tr/merge.py); menus keep inline &.
- tr/runtime_samples.tsv: sample content for fields the game fills at runtime (dialog, control id, text); autofit sizes them too.
- tools/preview.py EXE DIALOG out.png: renders a dialog template (Tahoma 8) to check layouts without running the game.
- Fonts the game creates itself: helper 0x403DB0 (CFont::CreateFontIndirect, 6 callers): 0x581217 bold -12 "ＭＳ 明朝"; 0x58A190 uses SPI_GETNONCLIENTMETRICS message font; others derive from dialog fonts. To be retargeted to Tahoma in batch 2.

## Batch 2 prep — EXE string relocation (test/San6WPK_EN_test6a.exe = relocation only, text unchanged)
- dumps/batch2_src.csv: 2,081 UI strings (1,228 unique) referenced by code/pointer tables (debug logs, tables and noise excluded).
- dumps/string_refs.json: reference sites from disassembly (push/mov imm32) + aligned pointer tables.
- tools/strreloc.py: copies strings (any length) to new RW section .strE and repoints 2,136 references (each verified).
- build.py --strings tr/strings_en.csv (va, english)  |  --reloc-all (test: relocate untranslated).
- Runtime-positioned controls: e.g. Select Ruler (302) info panel labels are moved/resized by code with hardcoded pixel widths -> code patches needed.

## Batch 2 — EXE strings translated (test/San6WPK_EN_test6.exe); test6a (relocation only) confirmed working by user
- tr/batch2_a/b/c.tsv (Japanese -> English, 1,214 unique), tr/strings_en.csv (va, japanese, english; 2,061 rows) -> build.py --strings.
- Left untranslated on purpose: save-folder paths (%s\KOEI\35th\...), test/noise strings, 使/者 (single chars, usage unknown).
- 0x770088 "ＭＳ 明朝" -> "Tahoma": the game's own bold 12px panel font.
- Composite pieces: 約/万/千 -> "About "/"0,000"/",000" (troop estimates); name fragments with leading space (禅 -> " Shan").

## test7
- Officer lists: field table 0x75BDB8 (95 x {title*, width_units}); tab column arrays 0x75C3B0 (Status), 0x76A16C/0x76A394 (duel selects):
  reading column (field 4) removed; widths for English in tools/patches.py FIELD_WIDTHS.
  Column width = text extent of a sample (0x75CD04/0x75CCFC/0x75CCF0/0x75CCEC, was 驪) -> now "nn" units (~12 px), used by 10 lists.
- Message-style font (0x58A19B): system message font replaced by our Tahoma 8 LOGFONT (section .rtkP) -> runtime text measured like the templates.
- Extra strings: 群雄 0x75B818 -> Ruler, "%s人" 0x7763D4 -> "%s" (tools/addstrings.py adds strings + refs).
- Layout rules (tools/layouts.py): PRE_FIT (262 reading field removed, Style moved; 277 city panel widened +36 DLU experiment),
  POST_FIT (262 lower half stretched proportionally). autofit: extra width of wide controls spread over the columns below; icons never stretched.

## test8 — hardcoded pixel layouts
- Some windows ignore the template and place controls in OnInitDialog with pixel CRects + CWnd::MoveWindow (wrapper 0x404E60, 183 call sites).
- tools/patches.py: MoveWindow hook (section .rtkP) replaces the rect when the call's return address is in RECT_OVERRIDES;
  loop constants / window sizes patched via CODE_CONSTANTS. First user: Select Ruler (302, OnInitDialog 0x654376), window 706 -> 745 px.
- City panels: own cities (277) and other rulers' cities (299) widened +36 DLU; the floating city window follows the panel size (confirmed in test7).

## test9 — message.s6 interface text (step 1)
- msgtool render tags added: {K}/{H} = 1B 4B / 1B 48 (katakana/hiragana mode, text follows directly), {n} = 0A followed directly by text. Lossless over all 8,084 entries.
- tools/msgbuild.py SRC OUT tr/msg_*.tsv: applies translations, word-wraps English with Tahoma 8 widths (block 12: 300 px, block 61 body: 210 px), checks control bytes are preserved, packs LS11 and verifies by unpacking. Wrap report: dumps/msg_wrap_report.tsv.
- tr/msg_b12.tsv (94: refusal notices, city tooltips, unification), tr/msg_b61.tsv (70 title descriptions; gaiji names romanized).
- build.py --msgfile MESSAGE.EN: the EXE loads MESSAGE.EN instead of MESSAGE.S6 (the original file is untouched).
- Rank names shown in officer windows come from the scenario files (table of 0x50-byte records, 6-byte prefix + EXE "将軍"), not message.s6 -> step 2.
- Build: python tools/build.py OUT.exe --names out/test_names.csv --ui out/ui_en.csv --strings tr/strings_en.csv --msgfile MESSAGE.EN

## test10 — step 2: names from the scenario files
- Officer names: tr/officer_names.csv (632 officers, slot-keyed; family/given/courtesy in pinyin).
  Generated by tools/pinyin/ (readings from the CLDR pinyin collation shipped with Perl, grouped with glibc's
  iso14651_t1_pinyin; ambiguous characters resolved by hand in resolve.txt; gaiji in gaiji.txt; per-officer
  fixes in overrides.tsv). Dummy slots 550-649 (editor officers) -> "Officer 00".."Officer 99".
- Names patch now checks that the officer object still holds the scenario's Japanese family+given name
  (jp copy stored in each table entry); renamed/created officers keep their own name.
- Other names: getters of rank (0x64A340), item (0x4E26C3), force (0x54D1F7), map location (0x638234) and two
  unidentified classes (0x401B7B, 0x45614C) all return [this+8]; they are hooked to a Japanese->English
  dictionary (tr/scenario_names.csv + officer full names). Skipped while 0x80D488 (raw/serialise flag) is set.
- City names are an EXE pointer table at 0x7782C4 (already in strings_en.csv); added gaiji cities Ye, Qiao, Di.
- Rank suffix: rank table holds only a prefix (征東) + "将軍" appended by the EXE. Dictionary gives the full
  English rank; 0x76B5EC "将軍" -> " ", "%s将軍" -> "%s" (0x75BC98, 0x76C6B8, 0x7757B0).
- Build: python tools/build.py OUT.exe --names tr/officer_names.csv --namedict tr/scenario_names.csv
  --ui out/ui_en.csv --strings tr/strings_en.csv --msgfile MESSAGE.EN

## test11
- layouts.PRE_FIT: 305 Officer Biography reading line (1436) hidden; 268 Ruler Chronology captions 10001/10002 widened to 56 DLU.
- Findings: encyclopedia windows (title block 61, battlefield) draw with CFont::CreatePointFont(120 = 12pt) of the system
  message font (callers 0x506006.., 0x5076d2, 0x507812 -> 0x58A239); English there is ~1.6x Tahoma 8 width and 19 px per
  line, so block 61 needs re-wrapping (~190 px Tahoma-8 equivalent, max 5 lines) or a smaller point size.
- Garbled text = Japanese strings drawn with the now-ANSI fonts; disappears as message.s6 (step 3) is translated.
