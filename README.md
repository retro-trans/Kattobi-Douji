# Kattobi! Douji — translation project

An English translation of **Kattobi! Douji** (Famicom Disk System, Pack-In-Video, 1989), and the tools it is built with.
It supports the original Japanese disk, **PAC-KTD**.

It is a baseball card battle game: Douji Sarutobi, a ninja training in the way of baseball, recruits players from other schools to
win back a stolen scroll.

![The Yes/No choice in English](work/ui/story.png)

## Contribute

All the text is translated, but no human has proofread it yet, and the story has not been played from start to finish in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status).

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Kattobi-Douji/releases/tag/v0.8.0)**, the first public version. It covers:

- All 63 story messages, the credits, and the menus.
- 11 teams, 99 player names, 11 skills and 15 match messages.
- The map labels and a redrawn title logo.
- A variable-width English font for the story.

### Apply

The easiest way is [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest). Open **Automatic**, click
**Refresh catalog**, select your Japanese `.fds`, choose **Latest** and click **Patch**. Or patch it yourself:

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| Famicom Disk System | Original (PAC-KTD) | Japanese disk as a headerless two-side `.fds` | `Kattobi-Douji-English-v0.8.0.xdelta` |

Your `.fds` must match these values. The patch refuses any other image, including one that already holds a saved game or one with a
16-byte `FDS` header (131,016 bytes).

| | |
| --- | --- |
| Size | 131,000 bytes |
| CRC32 | `8a54ce0b` |
| MD5 | `a5936bab5a16c9efd4dc5058c2be5889` |
| SHA-1 | `cd8338b2adce9579a1876950ac1a2f275764efb3` |
| SHA-256 | `a202513a1324ae4d6158baafdd9b4fd4fe2223972b5c3309a452923d629e7cd2` |

Use Delta Patcher, or xdelta3 on the command line:

    xdelta3 -d -s "Kattobi! Douji (Japan).fds" Kattobi-Douji-English-v0.8.0.xdelta "Kattobi! Douji (English v0.8.0).fds"

The result must have the SHA-1 `24d25d8974cff6c6fc3f163170b2aad17d82e03e`.

**Start the English disk from a cold boot and use the game's own save.** Saves from the Japanese version are not compatible, because
the player names are stored differently. Emulator save states keep the old program in memory.

## Translate it

To fix a line, or to take the game into another language, edit
[work/translation/en/make_script_en.py](work/translation/en/make_script_en.py). It holds every line, by record ID.

Put your disk image at `work/output/Kattobi! Douji (Japan).fds`, then:

```sh
python tools/extract.py                             # export the Japanese text to work/source (stays on your computer)
#   edit work/translation/en/make_script_en.py
python work/translation/en/make_script_en.py        # write script.en.json
python tools/preview_story.py -v                    # show the wrapped story pages and any overflow
python tools/build.py                               # build the English disk in work/output
python tools/bps.py make "work/output/Kattobi! Douji (Japan).fds" "work/output/Kattobi! Douji (English v0.8.0).fds" "work/output/Kattobi! Douji (English v0.8.0).bps"
python tools/verify.py                              # read the disk back and check every record and the patch
```

Without any changes this builds the exact 0.8.0 disk above.

A story box holds three lines of 128 pixels, and the line breaks are chosen for you. Letters other than those in
[tools/font.py](tools/font.py) need to be drawn there first.

## What is here

| Path | Contents |
| --- | --- |
| [work/translation/en/](work/translation/en) | **start here**: the English text |
| [work/glossary/glossary.json](work/glossary/glossary.json) | names and terms |
| [work/ui/](work/ui) | labelled screenshots and coordinates of the interface |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, and shortcuts for testing scenes |
| [docs/technical_notes.md](docs/technical_notes.md) | how the text works, what changed on the disk, and the risks on a real console |
| [docs/coverage.md](docs/coverage.md) | translated and verified record counts |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | every build and what changed |
| [BASE_RULES.md](BASE_RULES.md), [debug_tools_guide.md](debug_tools_guide.md) | general rules for a project like this |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3.11 or newer and Pillow:

```sh
pip install pillow
```

The tools read the Japanese disk image and never change it. The playtest tools (`play.py`, `play_match.py`, `scene_sweep.py`,
`make_states.py`) also need [Mesen 2.1.1](https://github.com/SourMesen/Mesen2) in `work/emulator/mesen` and your own FDS BIOS.
You do not need them to build.

## Do not sell this

This translation is free. Do not sell it, and do not sell anything made with it: no pre-patched disks or images, no loaded cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game owned by its rights holders. This repository has no disk image, no BIOS and no Japanese
script. You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced and
then edited by machine passes. No official English names were found, so names are readings of the in-game text.

Box art scan: [libretro-thumbnails](https://github.com/libretro-thumbnails/Nintendo_-_Family_Computer_Disk_System).

## Status

| | |
| --- | --- |
| Translation | 221 of 221 text records, each confirmed in the built disk |
| Human proofreading | not started. The text has had machine passes for accuracy, editing and proofreading |
| Playtesting | partial, in Mesen 2.1.1 only |

**Played in English:** the first three recruitment matches (Fifth JH, Uemachi and Eisai), saving and loading, refusing and losing a
match, and two-player setup. Matches were played by a script that rewound to keep the best result. Every story scene, the ending
included, has been viewed, most of them by jumping to them in memory.

**Not played yet:** the matches after the third recruit, a full two-player match, most skills in use, swapping disk sides by hand, and
anything on a real console.
