"""Gera um par .font + atlas (PNG) no formato do jogo a partir de um arquivo .ttf/.otf."""

from __future__ import annotations

import io
from dataclasses import dataclass

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .fontex import Fonte, Glifo

UNIDADES_EM = 2048
TAMANHO_ATLAS = 1024
MARGEM = 8          # espaço entre letras no atlas, igual ao original
PX_POR_EM_INICIAL = 120


@dataclass
class Opcoes:
    tamanho: float = 1.0   # 1.0 = mesmo tamanho; 1.2 = 20% maior
    peso: int = 0          # engrossar o traço: pixels de dilatação no atlas (0 = sem)
    espaco_extra: float = 0.0  # espaço extra entre letras, em fração do em


class _FonteFT:
    """Uma fonte TrueType aberta em um tamanho em pixels, com lista de caracteres."""

    def __init__(self, caminho: str, px: int):
        self.caminho = caminho
        self.pil = ImageFont.truetype(caminho, px)
        tt = TTFont(caminho, lazy=True)
        self.cmap = set(tt.getBestCmap().keys())
        self.upem = tt["head"].unitsPerEm
        hhea = tt["hhea"]
        self.asc = hhea.ascent
        self.desc = hhea.descent
        self.gap = hhea.lineGap
        tt.close()

    def tem(self, cp: int) -> bool:
        return cp in self.cmap


def _desenhar(fonte: ImageFont.FreeTypeFont, ch: str, peso: int):
    """Desenha um caractere. Devolve (imagem recortada, x0_px, y0_px, avanço_px) ou None se vazio.

    x0/y0 são a posição do canto superior esquerdo da imagem em relação à origem
    (linha de base), em pixels, com y para baixo.
    """
    esq, topo, dir_, base = fonte.getbbox(ch, anchor="ls")
    avanco = fonte.getlength(ch)
    if dir_ <= esq or base <= topo:
        return None, 0, 0, avanco
    m = 4 + peso
    larg, alt = dir_ - esq + 2 * m, base - topo + 2 * m
    img = Image.new("L", (larg, alt), 0)
    ox, oy = m - esq, m - topo
    ImageDraw.Draw(img).text((ox, oy), ch, font=fonte, fill=255, anchor="ls")
    if peso > 0:  # a margem m já tem espaço para a dilatação
        img = img.filter(ImageFilter.MaxFilter(2 * peso + 1))
    caixa = img.getbbox()
    if not caixa:
        return None, 0, 0, avanco
    recorte = img.crop(caixa)
    return recorte, caixa[0] - ox, caixa[1] - oy, avanco + peso


def _engrossar(img: Image.Image, peso: int) -> Image.Image:
    """Engrossa o traço dilatando a máscara `peso` pixels para cada lado."""
    m = peso
    maior = Image.new("L", (img.width + 2 * m, img.height + 2 * m), 0)
    maior.paste(img, (m, m))
    return maior.filter(ImageFilter.MaxFilter(2 * peso + 1))


def _empacotar(tamanhos: list[tuple[int, int]], lado: int):
    """Empacotamento em prateleiras. Devolve lista de posições ou None se não couber."""
    ordem = sorted(range(len(tamanhos)), key=lambda i: -tamanhos[i][1])
    pos = [None] * len(tamanhos)
    x = y = MARGEM
    alt_prateleira = 0
    for i in ordem:
        w, h = tamanhos[i]
        if x + w + MARGEM > lado:
            x = MARGEM
            y += alt_prateleira + MARGEM
            alt_prateleira = 0
        if y + h + MARGEM > lado:
            return None
        pos[i] = (x, y)
        x += w + MARGEM
        alt_prateleira = max(alt_prateleira, h)
    return pos


def gerar(original: Fonte, atlas_original: Image.Image, ttf: str, reserva: list[str],
          opcoes: Opcoes) -> tuple[bytes, bytes, list[int]]:
    """Gera (bytes do .font, bytes do PNG do atlas, códigos copiados do atlas original).

    Usa os mesmos códigos Unicode da fonte original. Caracteres que faltam na fonte
    principal vêm da primeira fonte de `reserva` que os tiver; os que não existem em
    nenhuma (símbolos próprios do jogo) são copiados do atlas original.
    """
    px = PX_POR_EM_INICIAL
    while px >= 40:
        resultado = _tentar(original, atlas_original, ttf, reserva, opcoes, px)
        if resultado is not None:
            return resultado
        px = int(px * 0.93)
    raise RuntimeError("the glyphs do not fit in the atlas")


def _tentar(original: Fonte, atlas_original: Image.Image, ttf: str, reserva: list[str],
            opcoes: Opcoes, px: int):
    principal = _FonteFT(ttf, px)
    reservas = [_FonteFT(r, px) for r in reserva]
    # unidades da fonte nova por pixel desenhado, já com o fator de tamanho
    u = UNIDADES_EM / px * opcoes.tamanho
    escala = 1.0 / u  # pixels do atlas por unidade

    desenhos = []
    copiados = []
    for g in original.glifos:
        cp = g.codigo
        fonte = next((f for f in [principal, *reservas] if f.tem(cp)), None)
        if fonte is None:
            # Símbolos próprios do jogo (runas de magia ficam em códigos como Deseret
            # e tibetano) e caracteres de controle: copia o desenho do atlas original.
            k = px / original.unidades_em  # pixels novos por unidade original
            img = None
            desloc = 0
            if g.x1 > g.x0 and g.y1 > g.y0:
                so = original.escala
                caixa = (g.atlas_x, g.atlas_y,
                         g.atlas_x + (g.x1 - g.x0) * so, g.atlas_y + (g.y1 - g.y0) * so)
                tam = (max(1, round((g.x1 - g.x0) * k)), max(1, round((g.y1 - g.y0) * k)))
                img = atlas_original.resize(tam, Image.Resampling.LANCZOS, box=caixa)
                if opcoes.peso > 0:
                    img = _engrossar(img, opcoes.peso)
                    desloc = opcoes.peso
                copiados.append(cp)
            desenhos.append((cp, img, g.x0 * k - desloc, g.y0 * k - desloc, g.avanco * k))
            continue
        img, x0, y0, av = _desenhar(fonte.pil, chr(cp), opcoes.peso)
        av += opcoes.espaco_extra * px
        desenhos.append((cp, img, x0, y0, av))

    tamanhos = [(d[1].width, d[1].height) if d[1] else (0, 0) for d in desenhos]
    posicoes = _empacotar(tamanhos, TAMANHO_ATLAS)
    if posicoes is None:
        return None

    atlas = Image.new("L", (TAMANHO_ATLAS, TAMANHO_ATLAS), 0)
    glifos = []
    for (cp, img, x0, y0, av), pos in zip(desenhos, posicoes):
        gl = Glifo(cp, max(0, round(av * u)))
        if img is not None:
            atlas.paste(img, pos)
            gl.x0 = round(x0 * u)
            gl.y0 = round(y0 * u)
            gl.x1 = gl.x0 + round(img.width * u)
            gl.y1 = gl.y0 + round(img.height * u)
            gl.atlas_x, gl.atlas_y = pos
        glifos.append(gl)

    nova = Fonte(
        ascendente=round(principal.asc / principal.upem * UNIDADES_EM * opcoes.tamanho),
        descendente=round(principal.desc / principal.upem * UNIDADES_EM * opcoes.tamanho),
        espaco_linhas=round(principal.gap / principal.upem * UNIDADES_EM * opcoes.tamanho),
        unidades_em=UNIDADES_EM,
        tamanho_atlas=TAMANHO_ATLAS,
        escala=escala,
        glifos=glifos,
    )

    # kerning: recalcula os mesmos pares da fonte original com a fonte nova
    existentes = {g.codigo for g in glifos}
    for a, b, _ in original.kerning:
        if a in existentes and b in existentes and principal.tem(a) and principal.tem(b):
            par = principal.pil.getlength(chr(a) + chr(b))
            sep = principal.pil.getlength(chr(a)) + principal.pil.getlength(chr(b))
            ajuste = round((par - sep) * u)
            if ajuste:
                nova.kerning.append((a, b, max(-32768, min(32767, ajuste))))

    from .fontex import escrever
    buf = io.BytesIO()
    atlas.save(buf, "PNG", optimize=True)
    return escrever(nova), buf.getvalue(), copiados
