# Formatos de arquivo do Sorcery! (versão Steam)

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

Para trocar arquivos, o mod copia toda a área de dados original, adiciona os arquivos novos
no fim e reescreve os nomes e o índice. Os dados antigos dos arquivos trocados continuam no
pacote, sem uso.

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

## O que ainda não se sabe

- A **cor do texto** (cinza na história, lilás nas opções) não está nos arquivos de
  conteúdo. Deve estar no código do executável, então um "modo escuro" de verdade
  precisaria mexer no executável ou usar um filtro de tela (como ReShade ou os filtros de
  cor do Windows).
