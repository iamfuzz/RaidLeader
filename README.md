# Raid Leader

Pick an item from the preloaded loot list, choose quantity (1-3), press **Start bid**. The app types
`/rsay .bax <item>` into EverQuest (via pyperclip + keystrokes). Quantity 2 or 3 sends `/rsay .bax 2 <item>` / `.bax 3 <item>`.

## Plane of Time kills

Tick any of On time, Phase 1-3, or the Phase 4-6 bosses and press **Send kills**. Each one is typed into
EverQuest as `/rsay .kill <name>`. Sent kills stay checked but turn grey and won't be sent again; uncheck and
recheck one to send it again. **Clear** resets everything. The nickname for each boss is in `KILLS` in `raidleader.py`.

## Install (Windows)
1. Install Python 3.10+ from python.org (tick "Add Python to PATH").
2. Download the zip from the latest [Release](../../releases/latest) and unzip it.
3. Start EverQuest, then double-click `RaidLeader.bat` (it installs `pyperclip` the first time).

EverQuest's window title must be `EverQuest` (change `eq_window_title` in `config.json` if yours differs).
Keep EverQuest running; the app brings it to the front before typing.

Loot lives in `loot.json`: `{"raids": {"Raid name": {"Boss": ["Item", ...]}}}`.
