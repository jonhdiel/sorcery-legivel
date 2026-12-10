# Sorcery! Legível

**Languages:** English | [Português (Brasil)](README.pt-BR.md)

An accessibility mod for **Sorcery!** by inkle (Steam version), for players with low vision.
It works with *Sorcery!* (parts 1 and 2), *Sorcery! 3* and *Sorcery! 4*.

The game uses a thin Baskerville typeface, in light gray on white paper, and shrinks the pages
on screen. The mod replaces that text with
[Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/), a typeface designed for
low vision, with thicker and darker strokes.

*"Legível" is Portuguese for "legible".*

## Modules

The mod is split into modules. Both are applied by default.

| Module | What it changes |
|---|---|
| `fontes` (fonts) | Story text on the parchments, choice options, map flags and counters (stamina, gold). Replaces the Baskerville regular, italic, bold and bold italic fonts. The spell runes keep their original drawings. |
| `livro` (book) | Spell descriptions in the spellbook. The spellbook pages are images with the text already drawn in: the mod erases the description, rebuilds the paper and writes the same text in the new typeface, darker and larger when there is room. Pages with dark paper and light text (SSS, FOG) get near-white text. |

To apply only one module, use `--modulos`:

```bat
instalar.bat --modulos fontes          :: fonts only, spellbook untouched
instalar.bat --modulos livro           :: spellbook only
```

## How to use

You need Windows and [Python 3](https://www.python.org/downloads/).

1. **Close the game.**
2. Double-click **`instalar.bat`** ("install"). It finds every Sorcery! game installed in your
   Steam libraries and applies the mod to each one.
3. Open the game.

**The first time**, `instalar.bat` sets up the Python environment, downloads the `crunch`
texture compressor (see below) and generates the 340 spellbook pages. This takes **about 8
minutes**, using half of your CPU cores at low priority, so you can keep using the computer.
The finished pages are kept: later installs, including on the other games, take seconds.

If generation is interrupted (window closed, computer turned off), just run it again: it
**continues where it stopped**. A page is only redone if it failed or if something that affects
it changed (typeface, options, the game itself or the mod version).

To go back to the original: close the game and double-click **`restaurar.bat`** ("restore").
You can also, in Steam, right-click the game and choose *Properties → Installed Files →
Verify integrity of game files*.

If Steam updates the game, the mod is removed. Just run `instalar.bat` again.

The mod never touches your saves.

## Options

Run from a terminal in the project folder, passing options to `instalar.bat`:

```bat
instalar.bat --tamanho 115            :: letters 15% larger (fonts module only)
instalar.bat --peso 4                 :: thicker strokes (default 2; 0 = thin)
instalar.bat --negrito                :: use the bold typeface for normal text and the spellbook
instalar.bat --espaco 2               :: extra space between letters (% of the size)
instalar.bat --familia C:\fonts\Verdana   :: another typeface (see below)
```

To try options without touching the game, use **`previa.bat`** ("preview") with the same
options. It writes "antes" (before) and "depois" (after) images to the `previa/` folder,
simulating the real size on screen. To preview only some spellbook pages, use
`--livro-paginas 25,53` (the spell's index in `spellBook.json`).

### Using another typeface

Create a folder with four `.ttf` or `.otf` files whose names end with the style:
`Name-Regular.ttf`, `Name-Italic.ttf`, `Name-Bold.ttf`, `Name-BoldItalic.ttf`. Then pass the
folder with `--familia`. Characters missing from the typeface come from Windows' Segoe UI.

## Command line

```bat
.venv\Scripts\python -m sorcery_legivel jogos       :: list installed Sorcery! games
.venv\Scripts\python -m sorcery_legivel info        :: current state and fonts of each game
.venv\Scripts\python -m sorcery_legivel previa      :: before/after images
.venv\Scripts\python -m sorcery_legivel instalar    :: apply to the game
.venv\Scripts\python -m sorcery_legivel restaurar   :: restore the original
```

Without `--jogo`, commands apply to every Sorcery! game found in your Steam libraries (`jogos`
lists them). For a single game, pass its folder **before** the command:

```bat
.venv\Scripts\python -m sorcery_legivel --jogo "D:\SteamLibrary\steamapps\common\Sorcery! 3" instalar
```

The tool's messages are currently in Portuguese.

## How it works

The game keeps its content in `.obb` packages in its own format ("AP_Pack"). The mod reads the
original `common.obb`, generates each module's new files and builds a new `common.obb` that is
identical to the original except for the replaced files. Before putting it in the game, it
reads the new package back the way the game does and checks its size.

- **Fonts:** each font is a `.font` descriptor ("fontex02") plus an image with every glyph.
  The mod draws the new typeface's glyphs and generates both files.
- **Spellbook:** the pages are Crunch (DXT5) textures. The mod decodes them, rewrites the
  description and compresses them again with the official
  [crunch](https://github.com/BinomialLLC/crunch) (public domain), downloaded on first use into
  `ferramentas/crunch/` and verified by SHA-256.

**Size limit:** the game is 32-bit and maps the `.obb` files into memory. If `common.obb` grows
too much, the game can no longer load a part's content and offers to start over instead of
opening your save. That is why the mod refuses to install if the package would be more than
32 MB larger than the original (with both modules it is 0.7 MB larger).

All three games ship the same `common.obb`, byte for byte, and get exactly the same modified
file.

File format details: [docs/formats.md](docs/formats.md).

### Local files (not in git)

| Folder | Contents |
|---|---|
| `backup/<game>/` | each game's original `common.obb` (about 210 MB each) and install state |
| `cache/livro/` | spellbook pages already generated (about 140 MB) |
| `ferramentas/crunch/` | the crunch compressor, downloaded on first use |
| `previa/` | preview images |

## Project layout

```
sorcery_legivel/
  appack.py   read and write the .obb packages
  fontex.py   read and write the .font fonts
  gerador.py  build glyph atlas + .font from a .ttf        (fonts module)
  livro.py    rewrite the spellbook pages                   (book module)
  previa.py   simulate rendered text, for comparison
  cli.py      commands and module list
fontes/atkinson/   Atkinson Hyperlegible (SIL OFL license, see OFL.txt)
tests/             tests with synthetic files
docs/              file format documentation
```

Tests: `.venv\Scripts\python -m unittest discover tests`

## Known issues

See [CHANGELOG.md](CHANGELOG.md).

## Licenses

- This project's code: MIT (see [LICENSE](LICENSE)).
- Atkinson Hyperlegible: © 2020 Braille Institute of America, SIL Open Font License 1.1.
- crunch: public domain (BinomialLLC). Not distributed here: it is downloaded on first run.
- Sorcery! belongs to inkle. This project distributes no game files: everything is generated
  on the machine of someone who already owns the game.
