# Romance of the Three Kingdoms VI with Power Up Kit (Steam) — English Patch

An unofficial fan translation of **三國志VI with パワーアップキット**, sold on Steam as
*Romance of the Three Kingdoms VI with Power Up Kit* (Koei Tecmo), into English. The Steam release
is the Japanese Windows version, and it has no English option. *RTK VI* is the sixth game in the
series: you pick a ruler in 2nd–3rd century China and build up cities, officers and armies to unify
the land, through diplomacy, duels and battles.

> **Made with the help of an AI.** The translation was done with Claude (Anthropic) and
> reviewed in game by the patch author. Terms and names follow Koei's English *Romance of the
> Three Kingdoms* releases where they exist. Corrections are welcome.

The patch contains no Koei Tecmo files: it builds the English files on your PC from your own copy
of the game, and leaves the Japanese game untouched and playable.

**[Download the latest release](../../releases/latest)**

## Screenshots

| | | |
|:-:|:-:|:-:|
| ![Main menu](docs/screenshots/01_main_menu.jpg) | ![Select ruler](docs/screenshots/02_select_ruler.jpg) | ![Strategy map and city panel](docs/screenshots/03_strategy_map.jpg) |
| Main menu | Select Ruler | Strategy map and city panel |
| ![Diplomacy](docs/screenshots/04_diplomacy.jpg) | ![Duel](docs/screenshots/05_duel.jpg) | ![Battle](docs/screenshots/06_battle.jpg) |
| Diplomacy | Duel | Battle |

## What's translated

- Menus, windows, buttons and system messages
- All game messages: advisors, diplomacy, battles, duels and events
- Officer biographies and the encyclopedias
- Officer, city, force, rank and item names, in pinyin with the family name first
  (Liu Bei, Cao Cao, Sun Quan)
- Most in-game graphics: the strategy map with English city names, command buttons, toolbars,
  battle and duel screens, and the Tactical Simulation battle titles
- A bilingual launcher with a 日本語 / English switch

Most windows were widened where English needs more room; a few small panels use short forms
(e.g. "Arm. Cav.").
The keyboard shortcuts keep the original letters, shown in brackets as in the Japanese game,
e.g. "Start a New Game (N)".

## Installing

You need the Steam version of 三國志VI with パワーアップキット and Windows with the .NET Framework 4
(included in Windows 8, 10 and 11).

1. Download `San6WPK_EN_Patch_<version>.zip` from the [Releases](../../releases) page and unpack
   it anywhere.
2. Run `San6WPK_EN_Patcher.exe`. It finds the game through Steam; if it doesn't, use
   **Browse...** to choose the folder that contains `San6WPK.exe`.
3. Press **Install**. The patcher checks your game files and builds the English files from them.
4. In Steam, right-click the game > **Properties** > **General** > **Launch Options**, and paste
   the line the patcher shows (it is already on your clipboard).

Pressing **Play** in Steam now opens the launcher. Pick **English** in the drop-down list at the
top right and start the game. Steam keeps counting your play time.

If the patcher says a file differs from the Steam version, run Steam's
**Verify integrity of game files** and try again.

**Uninstalling:** run `San6WPK_EN_Patcher.exe`, press **Uninstall**, and clear the Launch Options
in Steam.

The English and Japanese versions share the same save files, so you can switch at any time.

## How it works

The patcher adds new files next to the game and changes none of the originals:

- `San6WPK_EN.exe` — the English game program, rebuilt from your own `San6WPK.exe`
- `MESSAGE.EN` — English messages, biographies and encyclopedias
- `MAINSPR.EN`, `TOSHI.EN`, `SSLG.EN` and other `.EN` files — English graphics
- `San6WPK_EN_Launcher.exe` — the bilingual launcher

The release's `San6WPK_EN.patch` holds only instructions to copy parts of your original files,
plus the new English data, so no Koei file is distributed.

## Known issues

- Windows Security (Defender) may report `San6WPK_EN_Launcher.exe` as a trojan. This is a false
  positive: the launcher is a small unsigned program that starts the game. Its source code is in
  every release zip and in this repository. If it gets quarantined, restore it under
  Windows Security > Virus & threat protection > Protection history.
- The title logo stays in Japanese, and the manual opened from the launcher is Japanese only.
- Officers created in the English version can have longer names than the Japanese game allows;
  the Japanese version shows only part of such names.

Bug reports with a screenshot and a note of where it happened are welcome in
[Issues](../../issues).

## For developers

This repository holds the English translation tables and the tools that build the patch. It does
not contain the game, its program or its data files.

| Path | Contents |
|---|---|
| `tr/` | Translation tables: interface, program strings, messages (`tr/msg/`), officer and scenario names |
| `glossary/` | Glossary of game terms |
| `tools/` | Python tools: archive codec, message and resource rebuilders, EXE patches, graphics, patch builder |
| `launcher/` | Source of the bilingual launcher (C#) |
| `release/San6WPK_EN_Patch_<version>/source/` | Source of the patcher and launcher of the current release, with `build_release.bat` |
| `extract_images/` | Script that extracts the game's images for reference |
| `NOTES.md` | Technical notes: file formats, EXE addresses and the build commands |

## Credits

- Translation and hacking: **Motrini**, made with Claude
- Romance of the Three Kingdoms VI with Power Up Kit © Koei Tecmo. This is an unofficial fan
  project, not affiliated with or endorsed by Koei Tecmo. 三國志 and Romance of the Three Kingdoms
  are trademarks of Koei Tecmo Games Co., Ltd. You need your own copy of the game to use this patch.
