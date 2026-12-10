"""Reescreve a descrição das magias nas páginas do livro de magias.

As páginas do livro são imagens prontas (spellbook-NN-left/right[-counter][-unavailable].ktx,
1024x2048, comprimidas em Crunch) com o texto já desenhado em Baskerville fina. Trocar a
fonte do jogo não as afeta. Para cada página:

  1. decodifica a imagem Crunch (DXT5);
  2. acha o parágrafo da descrição: as linhas de texto escuro logo acima da moldura de
     baixo, até um título em vermelho ("Requires...", "STAMINA") ou um espaço grande;
  3. apaga esse texto, reconstruindo o papel por inpainting;
  4. escreve a mesma descrição (de spellBook.json) com a fonte nova, mais escura;
  5. guarda como PNG. O próprio jogo usa PNG dentro de .ktx em outras imagens, com o
     mesmo .img ao lado, então o .img não muda.

Se a detecção não parecer confiável numa página, ela fica como está.
"""

from __future__ import annotations

import io
import json
import re
import struct
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import cv2
import numpy as np
import texture2ddecoder
from PIL import Image, ImageDraw, ImageFont

PADRAO_PAGINA = re.compile(r"^spellbook-(\d\d)-(left|right)(-unavailable)?(-counter)?\.ktx$")

# região onde fica o texto, em pixels da imagem 1024x2048
X_ESQ, X_DIR = 125, 900
Y_MIN, Y_MAX = 1250, 1880
LIMIAR_TINTA = 45        # quão mais escuro que o papel em volta conta como tinta
MIN_TINTA_LINHA = 40     # pixels de tinta para a linha (de pixels) contar como texto
ESPACO_FIM = 45          # espaço vertical que separa o parágrafo do que vem acima
COR_TEXTO = (30, 24, 20)


@dataclass
class OpcoesLivro:
    fonte: str                  # .ttf usado no texto
    peso: int = 1               # contorno extra, em pixels da página
    entrelinha: float = 1.28
    tamanho_max: int = 60       # px


def decodificar(dados: bytes) -> Image.Image:
    if dados[:2] != b"Hx":
        return Image.open(io.BytesIO(dados)).convert("RGB")
    largura, altura = struct.unpack_from(">HH", dados, 12)
    formato = dados[18]
    bruto = texture2ddecoder.unpack_crunch(dados)
    if formato == 0:
        px = texture2ddecoder.decode_bc1(bruto, largura, altura)
    elif formato == 2:
        px = texture2ddecoder.decode_bc3(bruto, largura, altura)
    else:
        raise ValueError(f"formato Crunch {formato} não suportado")
    return Image.frombytes("RGBA", (largura, altura), px, "raw", "BGRA").convert("RGB")


def _faixas(tinta: np.ndarray) -> list[tuple[int, int]]:
    """Faixas horizontais (y0, y1) com texto, dentro da região de busca."""
    linhas = tinta[Y_MIN:Y_MAX, X_ESQ:X_DIR].sum(axis=1) > MIN_TINTA_LINHA
    faixas, y = [], 0
    while y < len(linhas):
        if linhas[y]:
            ini = y
            while y < len(linhas) and linhas[y]:
                y += 1
            faixas.append((ini + Y_MIN, y + Y_MIN))
        y += 1
    juntas: list[tuple[int, int]] = []
    for f in faixas:
        if juntas and f[0] - juntas[-1][1] < 6:
            juntas[-1] = (juntas[-1][0], f[1])
        else:
            juntas.append(f)
    return [f for f in juntas if f[1] - f[0] > 12]


@dataclass
class Paragrafo:
    caixa: tuple[int, int, int, int]
    linhas: int
    espaco_acima: int   # quanto o texto novo pode subir sem encostar no que vem acima
    tinta: np.ndarray


def achar_paragrafo(img: Image.Image) -> Paragrafo | None:
    a = np.asarray(img).astype(np.int16)
    lum = a.mean(axis=2)
    fundo = cv2.medianBlur(lum.astype(np.uint8), 41).astype(np.int16)
    tinta = (fundo - lum) > LIMIAR_TINTA
    sat = a.max(axis=2) - a.min(axis=2)
    faixas = _faixas(tinta)
    par: list[tuple[int, int]] = []
    acima = None
    for f in reversed(faixas):
        t = tinta[f[0]:f[1], X_ESQ:X_DIR]
        vermelho = (sat[f[0]:f[1], X_ESQ:X_DIR][t] > 90).mean() if t.any() else 0
        if vermelho > 0.3 or (par and par[-1][0] - f[1] > ESPACO_FIM):
            acima = f
            break
        par.append(f)
    if len(par) < 1:
        return None
    par.reverse()
    topo, base = par[0][0], par[-1][1]
    cols = np.nonzero(tinta[topo:base, X_ESQ:X_DIR].any(axis=0))[0]
    caixa = (X_ESQ + int(cols.min()), topo, X_ESQ + int(cols.max()), base)
    limite_topo = (acima[1] + 30) if acima else Y_MIN
    return Paragrafo(caixa, len(par), max(0, topo - limite_topo), tinta)


def apagar(img: Image.Image, p: Paragrafo) -> Image.Image:
    x0, y0, x1, y1 = p.caixa
    m = np.zeros(p.tinta.shape, np.uint8)
    ys, ye, xs, xe = y0 - 16, min(y1 + 14, Y_MAX), x0 - 6, x1 + 8
    m[ys:ye, xs:xe] = p.tinta[ys:ye, xs:xe]
    m = cv2.dilate(m * 255, np.ones((5, 5), np.uint8))
    bgr = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
    return Image.fromarray(cv2.cvtColor(cv2.inpaint(bgr, m, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB))


def _quebrar(texto: str, fonte, largura: float, d: ImageDraw.ImageDraw) -> list[str]:
    linhas = []
    for bloco in texto.split("\n"):
        atual = ""
        for palavra in bloco.split():
            teste = f"{atual} {palavra}".strip()
            if not atual or d.textlength(teste, font=fonte) <= largura:
                atual = teste
            else:
                linhas.append(atual)
                atual = palavra
        linhas.append(atual)
    return linhas


def escrever(img: Image.Image, p: Paragrafo, texto: str, op: OpcoesLivro) -> int:
    """Escreve `texto` no lugar do parágrafo; devolve o tamanho de fonte usado (px)."""
    x0, y0, x1, y1 = p.caixa
    altura_disp = (y1 - y0) + p.espaco_acima
    d = ImageDraw.Draw(img)
    for px in range(op.tamanho_max, 18, -1):
        fonte = ImageFont.truetype(op.fonte, px)
        linhas = _quebrar(texto, fonte, x1 - x0 - op.peso * 2, d)
        passo = round(px * op.entrelinha)
        if (len(linhas) - 1) * passo + px <= altura_disp:
            break
    base_y = y1 - (len(linhas) - 1) * passo  # última linha no mesmo lugar do original
    for i, linha in enumerate(linhas):
        d.text((x0 + op.peso, base_y + i * passo), linha, font=fonte, fill=COR_TEXTO, anchor="ls",
               stroke_width=op.peso, stroke_fill=COR_TEXTO)
    return px


def processar_pagina(nome: str, dados: bytes, texto: str, op: OpcoesLivro) -> tuple[str, bytes | None, str]:
    """Devolve (nome, PNG novo ou None se pulada, mensagem)."""
    img = decodificar(dados)
    if img.size != (1024, 2048):
        return nome, None, f"tamanho inesperado {img.size}"
    p = achar_paragrafo(img)
    if p is None:
        return nome, None, "parágrafo não encontrado"
    x0, y0, x1, y1 = p.caixa
    if not (1 <= p.linhas <= 10) or x1 - x0 < 450 or y1 < 1780:
        return nome, None, f"detecção duvidosa ({p.linhas} linhas, caixa {p.caixa})"
    nova = apagar(img, p)
    px = escrever(nova, p, texto, op)
    buf = io.BytesIO()
    nova.convert("RGBA").save(buf, "PNG", compress_level=6)
    return nome, buf.getvalue(), f"{p.linhas} linhas -> fonte {px}px"


def textos_das_paginas(spellbook_json: bytes) -> dict[int, str]:
    """Índice da página -> texto da descrição."""
    paginas = json.loads(spellbook_json)["pages"]
    return {i: p["description"] for i, p in enumerate(paginas) if p.get("description")}


def paginas_do_pacote(nomes: list[str], textos: dict[int, str], so: set[int] | None = None) -> list[tuple[str, int]]:
    saida = []
    for n in nomes:
        m = PADRAO_PAGINA.match(n)
        if m and int(m.group(1)) in textos and (so is None or int(m.group(1)) in so):
            saida.append((n, int(m.group(1))))
    return saida


def _trabalho(args):
    return processar_pagina(*args)


def gerar(pacote, op: OpcoesLivro, so: set[int] | None = None, mostrar=print) -> dict[str, bytes]:
    """Gera as páginas novas a partir de um appack.Pacote aberto (o original)."""
    textos = textos_das_paginas(pacote.ler("spellBook.json"))
    lista = paginas_do_pacote(pacote.nomes(), textos, so)
    tarefas = [(n, pacote.ler(n), textos[i], op) for n, i in lista]
    novas, puladas = {}, []
    with ProcessPoolExecutor() as ex:
        for k, (nome, png, msg) in enumerate(ex.map(_trabalho, tarefas, chunksize=4), 1):
            if png is None:
                puladas.append(f"{nome}: {msg}")
            else:
                novas[nome] = png
            if k % 20 == 0 or k == len(tarefas):
                mostrar(f"   livro de magias: {k}/{len(tarefas)} páginas")
    for p in puladas:
        mostrar(f"   mantida original: {p}")
    return novas
