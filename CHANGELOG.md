# Changelog

**Languages:** English | [Português (Brasil)](CHANGELOG.pt-BR.md)

## 1.2.0 (2026-12-10)

The tool is now in English: commands, options, module names and messages. The old Portuguese
names no longer work.

| Before | Now |
|---|---|
| `instalar.bat`, `restaurar.bat`, `previa.bat` | `install.bat`, `restore.bat`, `preview.bat` |
| `instalar`, `restaurar`, `previa`, `jogos` | `install`, `restore`, `preview`, `games` |
| `--jogo` | `--game` |
| `--modulos fontes,livro` | `--modules fonts,book` |
| `--tamanho`, `--peso`, `--espaco`, `--negrito` | `--size`, `--weight`, `--spacing`, `--bold` |
| `--familia`, `--detalhes`, `--livro-paginas` | `--family`, `--details`, `--book-pages` |
| `previa/` folder | `preview/` folder |

- The generated `common.obb` is byte for byte the same as 1.1.1: games that already have
  1.1.1 installed do not need to reinstall. The page cache stays valid.
- An unknown module name is rejected before anything is done.

## 1.1.1 (2026-12-10)

- Spellbook: the pages of the **SSS** and **FOG** spells, which have dark paper and light
  text, are now rewritten too (near-white text). All 340 pages are recognized.
- The new text no longer grows over colored headings, even dark red on a dark page, and
  grows at most 220 px upwards.
- The other 332 pages come out identical to 1.1.0, so the page cache stays valid.
- Documentation in English (default) and Brazilian Portuguese.

## 1.1.0 (2026-12-10)

Tested in-game on Sorcery! (parts 1 and 2) and Sorcery! 3. *Sorcery! 3* and *Sorcery! 4* ship
the same `common.obb`, byte for byte, and get exactly the same modified file.

### New

- **Spellbook** (`livro` module): the spell descriptions, which are part of the page images,
  are rewritten in the new typeface, near-black and larger when there is room. 332 of the 340
  pages.
- **Modules:** `--modulos fontes,livro` chooses what to apply (default: both).
- **Sorcery! 3 and 4:** commands find every Sorcery! game in the Steam libraries and apply to
  each one. The `jogos` command lists them.
- **Resume:** finished pages are kept in `cache/livro/`. If generation is interrupted, the next
  run continues where it stopped; only what failed or changed is redone.
- Generation uses half of the CPU cores, one thread per compression and low priority.

### Fixes and safety

- The package is rebuilt without keeping the replaced data: with both modules `common.obb`
  is only 0.7 MB larger than the original.
- Install refuses packages that grow by more than 32 MB. In a test build, a 784 MB package
  made the game (32-bit) fail to load part 2 and offer to start over.
- Separate backup per game in `backup/<game name>/` (the 1.0 backup is moved automatically).
- `restaurar` does nothing on games where the mod was never installed.

### Known issues

- The **SSS** and **FOG** pages keep the original text (fixed in 1.1.1).
- The color of the story text and choices comes from the game's code and does not change.
- The new typeface's kerning (fine spacing between letter pairs) is not used yet.

## 1.0.0 (2026-12-10)

First release, tested on Sorcery! (parts 1 and 2, Steam).

- Replaces the Baskerville fonts (regular, italic, bold, bold italic) with Atkinson
  Hyperlegible, with thickened strokes (`--peso`, default 2).
- Options `--tamanho`, `--peso`, `--espaco`, `--negrito` and `--familia` (any .ttf/.otf
  typeface).
- Keeps the game's own symbols (spell runes) by copying them from the original atlas.
- Automatic backup, `restaurar` and package verification before installing.
- `previa` generates before/after images without touching the game.
- Shortcuts `instalar.bat`, `restaurar.bat` and `previa.bat`.

### Known issues

- The text color (gray on the parchment, lilac on the choices) comes from the game's code and
  does not change.
- Some map flags with long text have their last letter behind the pole (e.g. "RETREAT TO THE
  WELL"). The new text is narrower than the original, so this seems to come from the game
  itself.
- The new typeface's kerning (fine spacing between letter pairs) is not used yet.
