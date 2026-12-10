# Sorcery! file formats (Steam version)

**Languages:** English | [Português (Brasil)](formats.pt-BR.md)

Everything here was found by analyzing the installed files. There is no official
documentation. All numbers are little-endian unless noted.

## Installation overview

The Steam version of Sorcery! is the iOS version ported to Windows (native Objective-C with
`objc2.dll` and `foundation.dll`, OpenGL ES through ANGLE on Direct3D 11). **It is not Unity**,
so tools like BepInEx do not apply.

| File | Contents |
|---|---|
| `common.obb` | shared resources: fonts, textures, sounds, shaders, JSON |
| `s1.obb`, `s2.obb` | per-part resources (maps, sounds, fights) |
| `s1_stub.obb` ... `s4_stub.obb` | story (`SorceryN.inkcontent`) and settings for each part |

## `AP_Pack!` package (.obb)

```
offset  type     field
0       8 bytes  "AP_Pack!"
8       u32      total file size
12      u32      index offset
16      ...      file data, each file aligned to 16 bytes
...     ...      file names, UTF-8, concatenated without separators
idx     ...      index, up to the end of the file: 20 bytes per file
```

Index entry:

```
u32 name offset   u32 name length
u32 data offset   u32 stored size   u32 real (uncompressed) size
```

When the two sizes **differ**, the data is zlib-compressed (starts with `78 DA`) and the game
decompresses it on load. When they are **equal**, the file is stored as is. `.font` files and
the larger `.json` files are compressed; images (`.ktx`, `.png`) are not.

> In the mod's first version, `.font` was written compressed but with both sizes equal. The
> game read the compressed bytes as if they were the font and crashed with
> `AP_Font_Data.m:72 Check failed: 0 == memcmp(_header->magic, "fontex02", 8)`.
> That is why `instalar` reads the new package back before putting it in the game.

To replace files, the mod rebuilds the package in the same order, file by file, putting the
new files in place of the old ones and rewriting the names and the index. With no
replacements, the result has exactly the same contents as the original.

### Memory limit (32-bit game)

The executable is 32-bit (`windows 32-bit release` in the log) and maps the `.obb` files into
memory on load. In a test build, `common.obb` reached 784 MB (spellbook pages as PNG) and the
game started failing to open the package of the part in progress:

```
GameState: loading inkle/Sorcery/sorcerySaveState2.json.1084.gz... Done
Failed to load expansion file: s2.obb error: Exec format error
Failed to load part 2 resources (s2.obb)
```

Without the part's resources, the game cannot continue the save and offers to start over (the
save itself stays intact). The mod refuses packages that grow by more than 32 MB.

## `fontex02` font (.font + .ktx)

Each font has two files with the same name:

- `Name.font`: descriptor (below), stored zlib-compressed.
- `Name.ktx`: despite the extension, a 1024×1024 grayscale **PNG** with white glyphs on black.
  The game uses the pixel value as opacity and paints it in the text color. It is a plain
  coverage map, not a signed distance field (SDF).

### Header (32 bytes)

```
0   8s   "fontex02"
8   u16  G: number of glyphs
10  u16  L: number of ligatures
12  u16  K: number of kerning pairs
14  u16  ascender (font units)
16  i16  descender (negative)
18  u16  line gap
20  u16  units per em (2048 for Baskerville, 1000 for Helvetica)
22  u16  atlas size (1024)
24  f32  scale: atlas pixels per font unit
28  u32  zero
```

Total size = `32 + 20·G + 12·L + 12·K`, checked against all 10 of the game's fonts.

### Glyph (20 bytes)

```
u32  Unicode code point
u16  advance
i16  x0, y0, x1, y1   glyph box in font units, y down (y0 < 0 is above the baseline)
u16  x, y             top-left corner in the atlas, in pixels
u16  padding          leftover memory (almost always 0x5C37); ignored
```

The atlas rectangle goes from `(x, y)` to `(x + (x1-x0)·scale, y + (y1-y0)·scale)`, with no
extra margin. Checked pixel by pixel: there are 8 empty pixels between glyphs.

### Ligature (12 bytes)

```
u32 first character   u32 second   u16 result   u16 zero
```

Example: `f` + `i` → `U+FB01` (ﬁ). Ligatures can chain (`ﬀ` + `i` → `ﬃ`).

### Kerning (12 bytes)

```
u32 left   u32 right   i16 adjustment (units)   u16 padding
```

### The game's own symbols

The Baskerville fonts include drawings that are not letters, stored at rarely used code
points: the Deseret alphabet (`U+10409`, `U+1040B`, `U+10411`, `U+10422`, `U+10424`), Tibetan
(`U+0F49`, `U+0F65`, `U+0F6B`) and `∃`, `⊢`. They are used for the spell runes. The mod copies
these drawings from the original atlas.

## The game's fonts

| File | Likely use |
|---|---|
| Baskerville, -Italic, -Bold, -BoldItalic | story text, choice options |
| Helvetica, -Bold, -Oblique | interface |
| Journal | notes (journal, map) |
| ShangriLaNF | titles |
| Zapfino | decorative calligraphy |

## Textures (.ktx + .img)

Despite the extension, the `.ktx` files are not KTX. The game identifies the contents by the
first bytes:

| Starts with | Format | Where |
|---|---|---|
| `48 78` ("Hx") | **Crunch** (`.crn` from [crunch](https://github.com/BinomialLLC/crunch)), DXT1 or DXT5 with mipmaps; the log shows `Loading CRN: size 1024x2048, format 2, mipmaps 12` | almost every image (814) |
| `89 50 4E 47` | **PNG** | the 10 fonts (grayscale) and some part 2 illustrations (RGBA) |

Crunch header (big-endian): `u16 "Hx"`, …, `u16 width` at 12, `u16 height` at 14,
`u8 levels` at 16, `u8 faces` at 17, `u8 format` at 18 (0 = DXT1, 2 = DXT5).

Next to each image texture there is a 20-byte `.img`, five `u32`:
`3, display width, display height, display width, display height`. It is the display size,
which can differ from the texture (e.g. spellbook page `3, 1280, 1850, …` for a 1024×2048
texture). It is the same for Crunch and PNG textures, so replacing a `.ktx`'s contents does
not require touching the `.img`.

## Spellbook

- `spellBook.json`: a `pages` list with 56 pages. Spell pages have `name`, `summary`,
  `description`, `cost`, `required`, `counterspell` and `imageSide`.
- `spellbook-NN-left.ktx` / `-right.ktx`: the image of page `NN` (index in `pages`) when it
  falls on the left or right of the book (the layout is mirrored).
- Variants with the same description text:
  `-unavailable` (the required item is missing: "Requires …" in bright red),
  `-counter` (with a "Counters XYZ" line), and `-unavailable-counter`.
- There are 340 spell images, 1024×2048, Crunch DXT5 with 12 mipmaps. The title, cost,
  illustration and description are already drawn into the image; no text is drawn at runtime.
- The log records the open page: `Current spellbook entry: RES (page 50)`.

How the mod rewrites the description (`sorcery_legivel/livro.py`):

1. Decodes the page (`texture2ddecoder`).
2. Decides whether the page is light (almost all) or dark (SSS and FOG, with light text) from
   the median brightness of the paper in the text area.
3. Marks as ink the pixels much darker than the surrounding paper (41×41 median), or much
   lighter if the page is dark.
4. Walks up from the bottom border collecting text lines, until a red heading
   ("Requires…", "STAMINA") or a vertical gap larger than 45 px.
5. Erases the paragraph with inpainting (OpenCV, Telea) and writes the description from
   `spellBook.json` (near-black, or near-white on a dark page), keeping the last line in the
   same place. The text can grow into the free space above, up to 30 px before the first
   colored heading and at most 220 px.
6. Compresses with crunch (`-DXT5 -quality 128`): the file ends up the size of the original
   (about 410 KB). As PNG it would be 1.6 MB per page.

If detection does not look reliable on a page, the page is left as is. In the current
version, all 340 pages are recognized.

## Still unknown

- The **text color** (gray in the story, lilac in the choices) is not in the content files. It
  is probably in the executable's code, so a real "dark mode" would need to patch the
  executable or use a screen filter (such as ReShade or Windows color filters).
