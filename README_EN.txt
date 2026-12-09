Romance of the Three Kingdoms VI with Power Up Kit
English Patch 1.0 by Motrini (made with Claude)
Unofficial fan translation
======================================================

This patch translates the Steam release of 三國志VI with パワーアップキット
into English: menus, windows, messages, officer biographies, encyclopedias,
officer/city/force names and most in-game graphics.

The Japanese game stays installed and playable. No original game file is
changed: the English text and graphics are kept in separate files ending
in .EN, which only the English game program loads.


Requirements
------------
- The Steam version of 三國志VI with パワーアップキット (App folder "San6WPK").
- Windows with the .NET Framework 4 (included in Windows 8, 10 and 11),
  only needed to build the bilingual launcher.


Files added to the game folder
------------------------------
San6WPK_EN.exe             English game program
MESSAGE.EN                 English messages, biographies and encyclopedias
MAINSPR.EN MAINSMR.EN      English map graphics (spring/summer/autumn/winter)
MAINAUT.EN MAINWIN.EN
TOSHI.EN HEXUNIT.EN        English city, battle and command graphics
IKBKGND.EN IKMODE.EN       English duel graphics
San6WPK_EN_Launcher.cs     Source code of the bilingual launcher
build_launcher.bat         Builds the launcher on your PC
README_EN.txt              This file


Installation
------------
1. Copy all the files above into the game folder, e.g.
   C:\Program Files (x86)\Steam\steamapps\common\San6WPK
2. Double-click build_launcher.bat. It builds San6WPK_EN_Launcher.exe
   and copies a line to the clipboard, which looks like:
       "C:\...\San6WPK\San6WPK_EN_Launcher.exe" %command%
3. In Steam, right-click the game > Properties > General >
   Launch Options, and paste the line.

Pressing Play in Steam now opens the bilingual launcher. Steam keeps
counting your play time as usual.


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
- The title logo and the Tactical Simulation battle titles are left in
  Japanese.


Uninstalling
------------
Clear the Launch Options in Steam and delete the files listed above
(plus San6WPK_EN_Launcher.exe and San6WPK_EN_Launcher.ini).
The Japanese game is untouched.


Disclaimer
----------
This is an unofficial fan translation, not affiliated with or endorsed by
KOEI TECMO GAMES CO., LTD. 三國志 and Romance of the Three Kingdoms are
trademarks of KOEI TECMO GAMES CO., LTD. You need your own copy of the
game to use this patch.
