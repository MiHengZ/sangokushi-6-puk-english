Romance of the Three Kingdoms VI with Power Up Kit
English Patch 1.6.4 by Motrini (made with Claude)
Unofficial fan translation
======================================================

This patch translates the Steam release of 三國志VI with パワーアップキット
into English: menus, windows, messages, officer biographies, encyclopedias,
officer/city/force names and most in-game graphics.

The Japanese game stays installed and playable. No original game file is
changed: the English text and graphics are kept in separate files ending
in .EN, which only the English game program loads.

The patch contains no Koei Tecmo files: the patcher builds the English
files on your PC from your own copy of the game.


Requirements
------------
- The Steam version of 三國志VI with パワーアップキット (App folder "San6WPK").
- Windows with the .NET Framework 4 (included in Windows 8, 10 and 11).


Installation
------------
1. Unpack the patch anywhere (it does not have to be in the game folder).
2. Run San6WPK_EN_Patcher.exe. It finds the game folder through Steam;
   if it does not, use Browse... to choose the folder that contains
   San6WPK.exe.
3. Press Install. The patcher checks that your game files are the Steam
   version and builds the English files from them. No original game file
   is changed.
4. In Steam, right-click the game > Properties > General > Launch Options,
   and paste the line the patcher shows (it is already on the clipboard).
   It looks like:
       "C:\...\San6WPK\San6WPK_EN_Launcher.exe" %command%

Pressing Play in Steam now opens the bilingual launcher. Steam keeps
counting your play time as usual.

If the patcher reports that a file differs from the Steam version, use
Steam's "Verify integrity of game files" and try again.


Files added to the game folder
------------------------------
San6WPK_EN.exe             English game program (built from your San6WPK.exe)
MESSAGE.EN                 English messages, biographies and encyclopedias
MAINSPR.EN MAINSMR.EN      English map graphics (spring/summer/autumn/winter)
MAINAUT.EN MAINWIN.EN
TOSHI.EN HEXUNIT.EN        English city, battle and command graphics
IKBKGND.EN IKMODE.EN       English duel graphics
SSLG.EN                    English Tactical Simulation battle titles
San6WPK_EN_Launcher.exe    Bilingual launcher
San6WPK_EN_Launcher.ini    Launcher settings (created when you pick a language)
README_EN.txt              This file


Using the launcher
------------------
- The drop-down list at the top right switches between 日本語 and English.
  It changes both the launcher and the version of the game that starts.
  Your choice is remembered (San6WPK_EN_Launcher.ini).
- Start Game: starts the Japanese or English game.
- Read Me First: opens this file in English mode, Readme.txt in Japanese mode.
- Manual: opens the original manual (Japanese only).
- Online Registration, Support, Survey, My GAMECITY: Koei Tecmo's
  Japanese websites, as in the original launcher.

To go back to the original launcher, clear the Launch Options in Steam.


Save games
----------
The English and Japanese versions share the same save files, so you can
switch at any time. Officers you create in the English version may have
names longer than the Japanese game allows; the Japanese version shows
only part of such names.


Translation notes
-----------------
- Names are in pinyin, family name first (Liu Bei, Cao Cao, Sun Quan).
  Letters with accents are not available in the game's character set, so
  Lü Bu is written Lu Bu, as in Koei's own English releases.
- Terms follow Koei's English Romance of the Three Kingdoms releases
  where they exist.
- Keyboard shortcuts keep the original letters, shown in brackets as in
  the Japanese game, e.g. "End the Council (X)".
- The Japanese reading (furigana) fields were removed, since they have
  no use in English.
- The title logo is left in Japanese.


Uninstalling
------------
Run San6WPK_EN_Patcher.exe and press Uninstall, then clear the Launch
Options in Steam. The Japanese game is untouched.


Changelog
---------
1.6.4
- The officer stat "War" (WAR) is now called "Strength" (STR) everywhere:
  officer windows and lists, items, duels and the tutorial.
- Officer Biography: long biographies are no longer cut off. The window is
  larger and the text uses its full width.

1.6.3
- Strategy map: long ruler names (e.g. Gongsun Gong) are no longer cut
  off in the ruler label at the top of the screen.

1.6.2
- Event scenes: event-only characters (the envoy, soldier, court
  official, Emperor Xian, Old Sage/Nanhua) now show their portrait and
  name instead of an empty picture and "Name HIDE" (e.g. the imperial
  envoy in the first scenario's opening events).

1.6.1
- Officer Info: the rank no longer shows "General" twice in Japanese
  (e.g. "Lieutenant General将軍").
- Ruler Chronology: removed a leftover Japanese month header.

1.6
- Army names that are not kingdoms are now in English too: Hanzhong
  (Liu Bei's army in the Tactical Simulation Battle for Jing Province),
  Chengdu, Xiangping and Shanyue. They showed as garbled characters in
  messages such as "...of Hanzhong's army".

1.5
- Tactical Simulation: fixed the game freezing on the Load menu. English
  battle names were too long for the save slot and overwrote the saved
  campaign progress. Save slots now show a short battle name (e.g.
  "Tong Pass") followed by the date. Saves made with 1.4 or earlier
  after a battle with a long name may still freeze the Load menu: save
  again over that slot with 1.5 after finishing a battle.
- Battle unit info window: the troop type label (e.g. "Arm. Cav.") is no
  longer cut off.
- Kingdom names of emperors (Wei, Wu, Shu, Han...) are now in English
  in the city panel, with a space before the title ("Wei Emperor Cao
  Rui"). The kingdom Xia was mistranslated as "Summer".
- Events that depend on which kingdoms exist (Wei, Wu) work again; the
  translated names no longer matched the Japanese scenario data.
- Uninstall now also removes SSLG.EN if the .patch file is missing.
- Note: Windows Security (Defender) may report San6WPK_EN_Launcher.exe as
  a trojan. This is a false positive: the launcher is a small unsigned
  program that starts the game, which Defender sometimes treats as
  suspicious. Its source code is included in the source folder. If it is
  quarantined, restore it from Windows Security > Virus & threat
  protection > Protection history (choose Actions > Restore or Allow).

1.4
- Tactical Simulation: the battle titles shown at the start of each
  battle are now in English (e.g. "Battle of Chibi"), drawn in the style
  of the original lettering. As in the Japanese game, they appear one
  word at a time and then slide off the screen.

1.3
- In-game panels (such as the city panel) now move together with their
  contents while you drag them, like the other windows. Before, only an
  outline was shown, and with Windows display scaling turned on it did
  not match where the panel would land.

1.2
- The opening and ending movies are scaled to fill the window, keeping
  their proportions.
- City window: the information boxes use the full width of the window,
  and the labels are written out in full (Population, Commerce,
  Infantry, Strategist...).
- Audience with the Emperor: your full title is shown.
- Duel Tactics: the full explanation of every policy and tactic is shown.
- Duels: officers no longer occasionally introduce themselves with their
  Japanese names.
- Officers and General Rank windows are wider, so their lists need less
  scrolling.
- An advisor now suggests holding a "meeting" with discontented officers
  (an "audience" is only with the Emperor).

1.1
- General Rank: the 出 mark for officers already sent on a campaign
  (whose rank cannot be changed) is now a "D" (deployed), like the "G"
  marks next to it.
- Unit orders in battle: the Staff Duty box now shows the whole name of
  the order (e.g. "False Orders" was cut off).

1.0
- First release.


Disclaimer
----------
This is an unofficial fan translation, not affiliated with or endorsed by
KOEI TECMO GAMES CO., LTD. 三國志 and Romance of the Three Kingdoms are
trademarks of KOEI TECMO GAMES CO., LTD. You need your own copy of the
game to use this patch.
