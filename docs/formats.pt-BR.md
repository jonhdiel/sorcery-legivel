# Formatos de arquivo do Sorcery! (versão Steam)

**Idiomas:** [English](formats.md) | Português (Brasil)

O que está aqui foi descoberto analisando os arquivos instalados. Não há documentação
oficial. Todos os números são little-endian.

## Visão geral da instalação

O Sorcery! do Steam é a versão de iOS convertida para Windows (Objective-C nativo com
`objc2.dll` e `foundation.dll`, OpenGL ES via ANGLE sobre Direct3D 11). **Não é Unity**, então
ferramentas como BepInEx não se aplicam.

| Arquivo | Conteúdo |
|---|---|
| `common.obb` | recursos compartilhados: fontes, texturas, sons, shaders, JSON |
| `s1.obb`, `s2.obb` | recursos de cada parte (mapas, sons, lutas) |
| `s1_stub.obb` ... `s4_stub.obb` | história (`SorceryN.inkcontent`) e configurações de cada parte |

## Pacote `AP_Pack!` (.obb)

```
offset  tipo     campo
0       8 bytes  "AP_Pack!"
8       u32      tamanho total do arquivo
12      u32      posição do índice
16      ...      dados dos arquivos, cada um alinhado em 16 bytes
...     ...      nomes dos arquivos, UTF-8, colados sem separador
idx     ...      índice, até o fim do arquivo: 20 bytes por arquivo
```

Entrada do índice:

```
u32 posição do nome   u32 tamanho do nome
u32 posição dos dados u32 tamanho guardado   u32 tamanho real (descomprimido)
```

Quando os dois tamanhos são **diferentes**, os dados estão comprimidos com zlib (começam com
`78 DA`) e o jogo descomprime ao carregar. Quando são **iguais**, o arquivo está guardado
como é. Os `.font` e os `.json` maiores são comprimidos; imagens (`.ktx`, `.png`) não.

> Na primeira versão do mod, o `.font` foi gravado comprimido mas com os dois tamanhos
> iguais. O jogo leu os bytes comprimidos como se fossem a fonte e fechou com
> `AP_Font_Data.m:72 Check failed: 0 == memcmp(_header->magic, "fontex02", 8)`.
> Por isso o `instalar` relê o pacote novo antes de colocar no jogo.

Para trocar arquivos, o mod remonta o pacote na mesma ordem, arquivo por arquivo, colocando
os novos no lugar dos antigos e reescrevendo os nomes e o índice. Sem trocas, o resultado
tem exatamente o mesmo conteúdo do original.

### Limite de memória (jogo 32 bits)

O executável é 32 bits (`windows 32-bit release` no log) e mapeia os `.obb` na memória ao
carregar. Numa versão de teste, o `common.obb` foi a 784 MB (páginas do livro em PNG) e o
jogo passou a falhar ao abrir o pacote da parte em andamento:

```
GameState: loading inkle/Sorcery/sorcerySaveState2.json.1084.gz... Done
Failed to load expansion file: s2.obb error: Exec format error
Failed to load part 2 resources (s2.obb)
```

Sem os recursos da parte, o jogo não continua o save e oferece começar do zero (o save em
si continua intacto). O mod recusa pacotes que cresçam mais de 32 MB.

## Fonte `fontex02` (.font + .ktx)

Cada fonte tem dois arquivos com o mesmo nome:

- `Nome.font`: descritor (abaixo), guardado comprimido com zlib.
- `Nome.ktx`: apesar da extensão, é um **PNG** em tons de cinza 1024×1024 com as letras
  brancas sobre fundo preto. O jogo usa o valor do pixel como opacidade e pinta na cor do
  texto. É um mapa de cobertura comum, não um campo de distância (SDF).

### Cabeçalho (32 bytes)

```
0   8s   "fontex02"
8   u16  G: número de glifos
10  u16  L: número de ligaduras
12  u16  K: número de pares de kerning
14  u16  ascendente (unidades da fonte)
16  i16  descendente (negativo)
18  u16  espaço entre linhas
20  u16  unidades por em (2048 na Baskerville, 1000 na Helvetica)
22  u16  tamanho do atlas (1024)
24  f32  escala: pixels do atlas por unidade da fonte
28  u32  zero
```

Tamanho total = `32 + 20·G + 12·L + 12·K`, conferido em todas as 10 fontes do jogo.

### Glifo (20 bytes)

```
u32  código Unicode
u16  avanço
i16  x0, y0, x1, y1   caixa do desenho em unidades, y para baixo (y0 < 0 acima da linha de base)
u16  x, y             canto superior esquerdo no atlas, em pixels
u16  preenchimento    lixo de memória (quase sempre 0x5C37); ignorado
```

O retângulo no atlas é `(x, y)` até `(x + (x1-x0)·escala, y + (y1-y0)·escala)`, sem
margem extra. Conferido pixel a pixel: entre as letras há 8 px vazios.

### Ligadura (12 bytes)

```
u32 primeiro caractere   u32 segundo   u16 resultado   u16 zero
```

Exemplo: `f` + `i` → `U+FB01` (ﬁ). Pode haver encadeamento (`ﬀ` + `i` → `ﬃ`).

### Kerning (12 bytes)

```
u32 esquerda   u32 direita   i16 ajuste (unidades)   u16 preenchimento
```

### Símbolos próprios do jogo

As fontes Baskerville incluem desenhos que não são letras, guardados em códigos pouco
usados: alfabeto Deseret (`U+10409`, `U+1040B`, `U+10411`, `U+10422`, `U+10424`),
tibetano (`U+0F49`, `U+0F65`, `U+0F6B`) e `∃`, `⊢`. São usados nas runas de magia. O mod
copia esses desenhos do atlas original.

## Fontes do jogo

| Arquivo | Uso provável |
|---|---|
| Baskerville, -Italic, -Bold, -BoldItalic | texto da história, opções de escolha |
| Helvetica, -Bold, -Oblique | interface |
| Journal | anotações (diário, mapa) |
| ShangriLaNF | títulos |
| Zapfino | caligrafia decorativa |

## Texturas (.ktx + .img)

Apesar da extensão, os `.ktx` não são KTX. O jogo identifica o conteúdo pelos primeiros
bytes:

| Início | Formato | Onde |
|---|---|---|
| `48 78` ("Hx") | **Crunch** (`.crn` do [crunch](https://github.com/BinomialLLC/crunch)), DXT1 ou DXT5 com mipmaps; o log mostra `Loading CRN: size 1024x2048, format 2, mipmaps 12` | quase todas as imagens (814) |
| `89 50 4E 47` | **PNG** | as 10 fontes (tons de cinza) e algumas ilustrações da parte 2 (RGBA) |

Cabeçalho Crunch (big-endian): `u16 "Hx"`, …, `u16 largura` em 12, `u16 altura` em 14,
`u8 níveis` em 16, `u8 faces` em 17, `u8 formato` em 18 (0 = DXT1, 2 = DXT5).

Ao lado de cada textura de imagem há um `.img` de 20 bytes, cinco `u32`:
`3, largura útil, altura útil, largura útil, altura útil`. É o tamanho de exibição, que pode
ser menor que a textura (ex.: página do livro `3, 1280, 1850, …` para uma textura 1024×2048).
É o mesmo para texturas Crunch e PNG, então trocar o conteúdo do `.ktx` não exige mexer
no `.img`.

## Livro de magias

- `spellBook.json`: lista `pages` com 56 páginas. As de magia têm `name`, `summary`,
  `description`, `cost`, `required`, `counterspell` e `imageSide`.
- `spellbook-NN-left.ktx` / `-right.ktx`: imagem da página `NN` (índice em `pages`) quando ela
  cai à esquerda ou à direita do livro (o layout é espelhado).
- Variantes com o mesmo texto de descrição:
  `-unavailable` (falta o item necessário: "Requires …" em vermelho vivo),
  `-counter` (com a linha "Counters XYZ"), e `-unavailable-counter`.
- São 340 imagens de magias, 1024×2048, Crunch DXT5 com 12 mipmaps. O título, o custo, a
  ilustração e a descrição já estão desenhados na imagem; não há texto desenhado na hora.
- O log registra a página aberta: `Current spellbook entry: RES (page 50)`.

Como o mod reescreve a descrição (`sorcery_legivel/livro.py`):

1. Decodifica a página (`texture2ddecoder`).
2. Vê se a página é clara (quase todas) ou escura (SSS e FOG, com texto claro) pela
   luminosidade mediana do papel na área do texto.
3. Marca como tinta os pixels bem mais escuros que o papel em volta (mediana 41×41), ou bem
   mais claros, se a página for escura.
4. Sobe a partir da moldura de baixo juntando as linhas de texto, até um título em vermelho
   ("Requires…", "STAMINA") ou um espaço vertical maior que 45 px.
5. Apaga o parágrafo com inpainting (OpenCV, Telea) e escreve a descrição de
   `spellBook.json` (quase preta, ou quase branca na página escura), mantendo a última linha
   no mesmo lugar. O texto pode subir no espaço livre acima, até 30 px antes do primeiro
   título colorido e no máximo 220 px.
6. Comprime com o crunch (`-DXT5 -quality 128`): o arquivo fica do tamanho do original
   (cerca de 410 KB). Em PNG seriam 1,6 MB por página.

Se a detecção não parecer confiável numa página, ela fica como está. Na versão atual, todas
as 340 páginas são reconhecidas.

## O que ainda não se sabe

- A **cor do texto** (cinza na história, lilás nas opções) não está nos arquivos de
  conteúdo. Deve estar no código do executável, então um "modo escuro" de verdade
  precisaria mexer no executável ou usar um filtro de tela (como ReShade ou os filtros de
  cor do Windows).
