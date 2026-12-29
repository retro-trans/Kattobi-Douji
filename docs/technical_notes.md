# Technical notes

## Text
- Text is one 8x8 tile per character; `tools/scan_text.py` holds the source table. Original dakuten are separate tiles.
- Story: `TITLE`, message printer `$9743`, 63-entry pointer table `$9E3C`, 37 scenes from `$9CBF`.
- Story text now uses a variable-width font: three lines of 128 px per box, drawn into CHR-RAM one letter at a time.
  Text is 4 px below the tile grid, so each line uses two tile rows: 48 tiles in $40-$7C and 48 beside the portraits ($88-$DF).
  A third line may be at most 119 px wide, or it touches the arrow (`ARROW` in `tools/build.py`).
  Line breaks are chosen by `balance` in `tools/build.py`: three-line pages are evened out, two-line pages fill the first line.
  Codes: FE new line, FB new page, FD chain next message, FC yes/no choice, F1 16 px indent, FF end.
- Menus use a fixed 8x8 English font in the old hiragana tiles. Map labels and player names use a narrow proportional font.

## Memory and disk changes
| Item | Change |
|---|---|
| `MAIN1` (side A) | Extended from $867F to $8FFF: VWF code, font, story text |
| `TITLE` (side A) | New printer and text in the space of the old ones |
| `MAIN2` (side A) | Strings and load lists moved into freed string space; NMI hook in the unused tail $CFBE |
| `VEC` (side A) | $DFC6-$DFF5 (unused) holds match strings |
| `GA1SNG`, `GA2SNG` (side B) | Extended to $DDEF: match name code and strings, same bytes in both |
| `NAMES` (side B, new, ID 94) | Name font, names and lineup code at $8680, loaded for the lineup only |
| `GAMCHR` (side B, new copy, ID 92) | Card tiles reloaded after the lineup, which borrows their CHR space |
| `OP-1`, `OPEN` (side A) | Redrawn title logo (107 of 117 tiles) |

Roster records keep their 8 bytes; the 4 name bytes are now ID, slot, 0, 0. The 5th byte and stats are unchanged.
Free space left: side A 11,468 bytes, side B 8,704 bytes (budget 65,500 per side).

## Risks on real hardware (not tested on a console)
- Two extra file loads on side B make the lineup and match loads slightly longer. File counts are now 17 and 16.
- VRAM work per frame: story letters send at most 47 buffer bytes per frame (a letter that crosses two tile columns takes one more frame of sending); match names read 32 bytes in one vertical blank, replacing the
  normal sprite/buffer step that frame, then send two tiles per frame.
- The disk image has no CRCs or gaps (as in the source image); a tool that writes real disks must add them.
- Save data from the Japanese version is not compatible (name bytes differ).
- Emulator tests used automatic side switching. Manual side swaps have not been tested; the swap code itself is unchanged.
- After a warm reset a stray "F" and dashes show above the title. The Japanese version does the same.
