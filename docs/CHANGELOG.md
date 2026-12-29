# Changelog

## 0.8.0 - 2026-12-29
- First public release. Same disk bytes as 0.2.3; only the version number changed.
- Disk SHA1 24d25d8974cff6c6fc3f163170b2aad17d82e03e.

## 0.2.3 - 2026-12-29
- `extract.py` creates `work/source` when it is missing.
- Two-line dialogue is no longer split into even halves: it breaks after a sentence when both halves fit, otherwise the first line is filled. No wording changed.
- Disk SHA1 24d25d8974cff6c6fc3f163170b2aad17d82e03e.

## 0.2.2 - 2026-12-29
- Story text sits 4 px lower in its boxes: about 6 px above and 4-5 px below, instead of 2 and 8-9. The Yes/No pointer moved with it.
- Rewrapped two pages so a third line does not touch the arrow. No wording changed.
- Disk SHA1 5c33c1234663277769a232bceced3dcabef85aad.

## 0.2.1 - 2026-12-29
- Fixed B01: on the skill page, the selection ball covered the last letter of the skill name, so Lag Swing 1 and 2 looked the same. The ball now sits beside the POW cost.
- Added playtest tools: `play_match.py`, player 2 input, reset and match commands.
- Disk SHA1 0c675fc1e9f01167c19d4c3d5f91bcac092aa169.

## 0.2.0 - 2026-12-29
- First English build: all 221 text records (story, menus, teams, 99 player names, skills, match messages, map, credits, logo).
- Added a variable-width font for the story and proportional player names and map labels; fixed English menu font.
- Redrew the title logo.
- Added build, verify, patch, headless play and scene tools; see `debug_tools.md` and `technical_notes.md`.
- Japanese save data is not compatible. Real hardware and manual disk swaps are untested.
- Disk SHA1 70c39efda6d758a936c705484db02149831db28f.

## 0.1.0 - 2026-12-29
- Project initialized from retro-trans/Elminage-II guides: BASE_RULES.md, AGENTS.md, debug_tools_guide.md.
- Game: Kattobi! Douji (Japan), Pack-In-Video, 1989-10-20, PAC-KTD, Famicom Disk System.
- Verified disk image: Kattobi! Douji (Japan).fds, 131,000 bytes, header *NINTENDO-HVC*, CRC32 8a54ce0b (matches Planet Emulation checksum), MD5 a5936bab5a16c9efd4dc5058c2be5889, SHA1 cd8338b2adce9579a1876950ac1a2f275764efb3.

