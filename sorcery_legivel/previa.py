"""Simula como um texto aparece no jogo com uma fonte fontex02 + atlas, para comparar sem abrir o jogo.

É uma aproximação: o jogo desenha cada letra como um retângulo com a textura do
atlas reduzida; aqui fazemos o mesmo com reamostragem de imagem.
"""

from __future__ import annotations

from PIL import Image

from .fontex import Fonte

TEXTO_EXEMPLO = (
    "You dig into the rags and clothing. They must have formed someone’s bedding, "
    "as they could never have been clothing — strips and odd squares of cloth of all "
    "different kinds. They have probably been scavenged from what people threw down "
    "the drains into the sewers."
)


def _quebrar_linhas(fonte: Fonte, texto: str, largura_un: float):
    por_cp = {g.codigo: g for g in fonte.glifos}
    kern = {(a, b): v for a, b, v in fonte.kerning}

    def largura(palavra):
        total = 0
        ant = None
        for ch in palavra:
            g = por_cp.get(ord(ch))
            if g:
                total += g.avanco + kern.get((ant, g.codigo), 0)
            ant = ord(ch)
        return total

    espaco = por_cp.get(32).avanco if 32 in por_cp else fonte.unidades_em // 4
    linhas, atual, larg_atual = [], [], 0
    for palavra in texto.split():
        lp = largura(palavra)
        if atual and larg_atual + espaco + lp > largura_un:
            linhas.append(" ".join(atual))
            atual, larg_atual = [], 0
        larg_atual += (espaco if atual else 0) + lp
        atual.append(palavra)
    if atual:
        linhas.append(" ".join(atual))
    return linhas


def desenhar(fonte: Fonte, atlas: Image.Image, texto: str = TEXTO_EXEMPLO, px_em: float = 22,
             largura: int = 760, cor=(110, 110, 110), fundo=(246, 244, 238), margem: int = 24) -> Image.Image:
    """Desenha `texto` em uma imagem, com `px_em` pixels por em (tamanho da fonte na tela)."""
    k = px_em / fonte.unidades_em  # pixels de tela por unidade
    linhas = _quebrar_linhas(fonte, texto, (largura - 2 * margem) / k)
    altura_linha = (fonte.ascendente - fonte.descendente + fonte.espaco_linhas) * k
    altura = int(2 * margem + altura_linha * len(linhas)) + 1
    img = Image.new("RGB", (largura, altura), fundo)
    tinta = Image.new("RGB", (largura, altura), cor)
    mascara = Image.new("L", (largura, altura), 0)
    por_cp = {g.codigo: g for g in fonte.glifos}
    kern = {(a, b): v for a, b, v in fonte.kerning}
    s = fonte.escala
    for n, linha in enumerate(linhas):
        x = margem / k
        base = margem / k + fonte.ascendente + n * altura_linha / k
        ant = None
        for ch in linha:
            g = por_cp.get(ord(ch))
            if g is None:
                continue
            x += kern.get((ant, g.codigo), 0)
            if g.x1 > g.x0 and g.y1 > g.y0:
                ax0, ay0 = g.atlas_x, g.atlas_y
                ax1 = ax0 + (g.x1 - g.x0) * s
                ay1 = ay0 + (g.y1 - g.y0) * s
                destino_x0, destino_y0 = (x + g.x0) * k, (base + g.y0) * k
                destino_x1, destino_y1 = (x + g.x1) * k, (base + g.y1) * k
                w = max(1, round(destino_x1) - round(destino_x0))
                h = max(1, round(destino_y1) - round(destino_y0))
                pedaco = atlas.resize((w, h), Image.Resampling.BOX, box=(ax0, ay0, ax1, ay1))
                regiao = (round(destino_x0), round(destino_y0))
                atual = mascara.crop((*regiao, regiao[0] + w, regiao[1] + h))
                mascara.paste(Image.fromarray(_max(atual, pedaco)), regiao)
            x += g.avanco
            ant = g.codigo
    img.paste(tinta, (0, 0), mascara)
    return img


def _max(a: Image.Image, b: Image.Image):
    import numpy as np
    return np.maximum(np.asarray(a), np.asarray(b))
