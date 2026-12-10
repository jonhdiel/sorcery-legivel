"""Leitura e escrita do formato de fonte "fontex02" do Sorcery!.

Cada fonte do jogo são dois arquivos no pacote:
  * <Nome>.font  descritor fontex02 (comprimido com zlib dentro do pacote)
  * <Nome>.ktx   atlas: um PNG em tons de cinza 1024x1024, letras brancas sobre preto
                 (apesar da extensão, é PNG)

Layout do .font (little-endian):

  Cabeçalho, 32 bytes
    0   8s   b"fontex02"
    8   u16  número de glifos (G)
    10  u16  número de ligaduras (L)
    12  u16  número de pares de kerning (K)
    14  u16  ascendente (unidades da fonte, positivo)
    16  i16  descendente (negativo)
    18  u16  espaço entre linhas (line gap)
    20  u16  unidades por em
    22  u16  tamanho do atlas em pixels
    24  f32  escala: pixels do atlas por unidade da fonte
    28  u32  (zero)

  G glifos, 20 bytes cada
    u32 código Unicode
    u16 avanço
    i16 x0, i16 y0, i16 x1, i16 y1   caixa do desenho, em unidades, y para baixo
                                     (y0 negativo = acima da linha de base)
    u16 x, u16 y                     canto superior esquerdo no atlas, em pixels;
                                     o tamanho no atlas é (x1-x0, y1-y0) * escala
    u16 preenchimento (lixo de memória; ignorado)

  L ligaduras, 12 bytes cada:  u32 primeiro, u32 segundo, u16 resultado, u16 zero
  K pares de kerning, 12 bytes cada:  u32 esquerda, u32 direita, i16 ajuste, u16 preenchimento
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

ASSINATURA = b"fontex02"


@dataclass
class Glifo:
    codigo: int
    avanco: int
    x0: int = 0
    y0: int = 0
    x1: int = 0
    y1: int = 0
    atlas_x: int = 0
    atlas_y: int = 0
    preenchimento: int = 0


@dataclass
class Fonte:
    ascendente: int
    descendente: int
    espaco_linhas: int
    unidades_em: int
    tamanho_atlas: int
    escala: float
    glifos: list[Glifo] = field(default_factory=list)
    ligaduras: list[tuple[int, int, int]] = field(default_factory=list)
    kerning: list[tuple[int, int, int]] = field(default_factory=list)

    def codigos(self) -> list[int]:
        return [g.codigo for g in self.glifos]


def ler(dados: bytes) -> Fonte:
    if dados[:8] != ASSINATURA:
        raise ValueError("não é um arquivo fontex02")
    (g, l, k, asc, desc, gap, upem, atlas, escala, _zero) = struct.unpack_from("<HHHHhHHHfI", dados, 8)
    esperado = 32 + g * 20 + l * 12 + k * 12
    if esperado != len(dados):
        raise ValueError(f"tamanho inesperado: {len(dados)} (esperado {esperado})")
    fonte = Fonte(asc, desc, gap, upem, atlas, escala)
    p = 32
    for _ in range(g):
        fonte.glifos.append(Glifo(*struct.unpack_from("<IHhhhhHHH", dados, p)))
        p += 20
    for _ in range(l):
        a, b, r, _z = struct.unpack_from("<IIHH", dados, p)
        fonte.ligaduras.append((a, b, r))
        p += 12
    for _ in range(k):
        a, b, v, _pad = struct.unpack_from("<IIhH", dados, p)
        fonte.kerning.append((a, b, v))
        p += 12
    return fonte


def escrever(fonte: Fonte) -> bytes:
    partes = [ASSINATURA, struct.pack(
        "<HHHHhHHHfI", len(fonte.glifos), len(fonte.ligaduras), len(fonte.kerning),
        fonte.ascendente, fonte.descendente, fonte.espaco_linhas, fonte.unidades_em,
        fonte.tamanho_atlas, fonte.escala, 0)]
    for gl in fonte.glifos:
        partes.append(struct.pack("<IHhhhhHHH", gl.codigo, gl.avanco, gl.x0, gl.y0, gl.x1, gl.y1,
                                  gl.atlas_x, gl.atlas_y, gl.preenchimento))
    for a, b, r in fonte.ligaduras:
        partes.append(struct.pack("<IIHH", a, b, r, 0))
    for a, b, v in fonte.kerning:
        partes.append(struct.pack("<IIhH", a, b, v, 0))
    return b"".join(partes)
