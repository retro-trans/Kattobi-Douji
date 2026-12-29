# Debug tools (Mesen 2.1.1, headless, muted)

| Command | Use |
|---|---|
| `python tools/extract.py` | Extract 221 records to `work/source/script.json` (local only) |
| `python work/translation/en/make_script_en.py` | Write `script.en.json` from the edited translation |
| `python tools/preview_story.py -v` | Show wrapped story pages and overflows |
| `python tools/build.py [--version 0.x.y]` | Build the English disk (repeatable, byte-identical) |
| `python tools/verify.py` | Check records, pointers, files, round trip and patch; writes `docs/coverage.md` |
| `python tools/bps.py make/apply ...` | Create or apply a BPS patch |
| `python tools/make_states.py` | Fresh boot; saves `e_title`, `e_mapnow`, `e_lineup`. Run after each build |
| `python tools/scene_sweep.py 01 25 out.png` | Show any story scenes (hex 01-25) |
| `python tools/play.py ...` | Scripted input, screenshots, memory/CHR dumps, pokes, watches; run without arguments for the list |
| `python tools/fds.py`, `chr_sheet.py`, `dis6502.py` | List disk files, draw tiles, disassemble |
| `python tools/strip_jp.py` | Confirm the English script holds no Japanese before committing |

Useful addresses: `$7F` inning (0-based), `$7E` half, `$7C/$7D` score, `$5C` match won, `$0700-$0708` skills owned,
`$070A/$070B` teams / map stop, `$BD/$BE` two-player team cursors, `$80AD+n` scene for map stop n.
Win shortcut from the lineup: write `A9 01 85 5C EA EA` at `$A8CA`.
Savestates keep the old build's resident code: remake them after building.

## Playtest commands

- `tools/play.py` also accepts `reset`, player 2 buttons (`2a`, `2up`, `2down*3`) and `match:FRAMES:NAME`.
- `match` plays with buttons only. It reads the hand from memory to choose cards and never writes memory.
- `python tools/play_match.py DISK STATE_IN STATE_OUT NAME [chunk]` plays a match to its end, saving after each chunk.
- Each disk file name has its own save (`work/emulator/mesen/Saves/<name>.ips`), so copy the disk to a new name for an isolated save.
- Stopping the shell of a running job can leave its `Mesen.exe` running. Check by command line before ending it.
