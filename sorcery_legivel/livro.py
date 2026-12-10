"""Reescreve a descrição das magias nas páginas do livro de magias.

As páginas do livro são imagens prontas (spellbook-NN-left/right[-counter][-unavailable].ktx,
1024x2048, comprimidas em Crunch) com o texto já desenhado em Baskerville fina. Trocar a
fonte do jogo não as afeta. Para cada página:

  1. decodifica a imagem Crunch (DXT5);
  2. acha o parágrafo da descrição: as linhas de texto escuro logo acima da moldura de
     baixo, até um título em vermelho ("Requires...", "STAMINA") ou um espaço grande;
  3. apaga esse texto, reconstruindo o papel por inpainting;
  4. escreve a mesma descrição (de spellBook.json) com a fonte nova, mais escura;
  5. comprime de volta em Crunch (DXT5, com mipmaps), como o original, usando o
     compressor oficial crunch (BinomialLLC, domínio público).

Precisa ser Crunch: em PNG cada página ocupa 4x mais, o common.obb passou de 784 MB e o
jogo (32 bits) não conseguiu mais carregar as outras partes.

Se a detecção não parecer confiável numa página, ela fica como está.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import struct
import subprocess
import tempfile
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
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
COR_TEXTO = (30, 24, 20)          # texto em página clara (quase todas)
COR_TEXTO_CLARO = (245, 241, 232)  # texto em página escura (SSS, FOG)
SAT_TITULO = 120                   # cor forte (títulos vermelhos), para limitar o texto novo
SAT_TITULO_ESCURA = 50             # idem em página escura (vermelho escuro sobre preto)
MAX_SUBIR = 220                    # o texto novo sobe no máximo isso acima do original (px)
LUM_PAGINA_ESCURA = 110            # papel mais escuro que isso: página escura com texto claro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_CACHE = os.path.join(RAIZ, "cache", "livro")
# Mude quando o jeito de gerar as páginas mudar: invalida o cache antigo.
VERSAO_GERADOR = "1"
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CRUNCH = os.path.join(RAIZ, "ferramentas", "crunch", "crunch_x64.exe")
CRUNCH_URL = "https://github.com/BinomialLLC/crunch/raw/master/bin/crunch_x64.exe"
CRUNCH_SHA256 = "2d64b7e089cc4e73ff1b3f14e14ef7211a1e22918dbe614205cb93c131fe9d44"


def garantir_crunch(mostrar=print) -> str:
    """Baixa o compressor crunch na primeira vez e confere a assinatura SHA-256."""
    if not os.path.exists(CRUNCH):
        mostrar("   baixando o compressor crunch (só na primeira vez)...")
        os.makedirs(os.path.dirname(CRUNCH), exist_ok=True)
        with urllib.request.urlopen(CRUNCH_URL, timeout=60) as r:
            dados = r.read()
        with open(CRUNCH + ".tmp", "wb") as f:
            f.write(dados)
        os.replace(CRUNCH + ".tmp", CRUNCH)
    with open(CRUNCH, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    if sha != CRUNCH_SHA256:
        raise SystemExit(f"o arquivo {CRUNCH} não confere (SHA-256 {sha[:12]}…); apague e rode de novo")
    return CRUNCH


def comprimir_crunch(img: Image.Image) -> bytes:
    """PNG -> .crn DXT5 com mipmaps, no mesmo formato das páginas originais."""
    with tempfile.TemporaryDirectory() as d:
        entrada, saida = os.path.join(d, "p.png"), os.path.join(d, "p.crn")
        img.convert("RGBA").save(entrada)
        # -helperThreads 0: um núcleo por crunch; o paralelismo é controlado em gerar()
        r = subprocess.run([CRUNCH, "-file", entrada, "-out", saida, "-fileformat", "crn", "-DXT5",
                            "-quality", "128", "-helperThreads", "0", "-noprogress", "-quiet"],
                           capture_output=True, text=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | BELOW_NORMAL_PRIORITY_CLASS)
        if r.returncode != 0 or not os.path.exists(saida):
            raise RuntimeError(f"crunch falhou: {r.stdout[-300:]} {r.stderr[-300:]}")
        with open(saida, "rb") as f:
            return f.read()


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
    escura: bool = False  # página escura com texto claro


def achar_paragrafo(img: Image.Image) -> Paragrafo | None:
    a = np.asarray(img).astype(np.int16)
    lum = a.mean(axis=2)
    fundo = cv2.medianBlur(lum.astype(np.uint8), 41).astype(np.int16)
    # A maioria das páginas é papel claro com texto escuro; algumas (SSS, FOG) são o contrário.
    escura = float(np.median(fundo[Y_MIN:Y_MAX, X_ESQ:X_DIR])) < LUM_PAGINA_ESCURA
    tinta = ((lum - fundo) if escura else (fundo - lum)) > LIMIAR_TINTA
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
    # O texto novo pode subir até a primeira linha acima com cor forte: títulos coloridos como
    # "Requires…" nem sempre contam como tinta (ex.: vermelho em página escura).
    # Em página escura, até um vermelho escuro (saturação menor) já é título.
    marca = (sat > (SAT_TITULO_ESCURA if escura else SAT_TITULO))[:, X_ESQ:X_DIR].sum(axis=1) > MIN_TINTA_LINHA
    y = topo - 1
    while y > limite_topo and not marca[y]:
        y -= 1
    if y > limite_topo:  # achou um título colorido antes do limite anterior
        limite_topo = y + 30
    espaco = min(max(0, topo - limite_topo), MAX_SUBIR)
    return Paragrafo(caixa, len(par), espaco, tinta, escura)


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
        cor = COR_TEXTO_CLARO if p.escura else COR_TEXTO
        d.text((x0 + op.peso, base_y + i * passo), linha, font=fonte, fill=cor, anchor="ls",
               stroke_width=op.peso, stroke_fill=cor)
    return px


def processar_pagina(nome: str, dados: bytes, texto: str, op: OpcoesLivro,
                     formato: str = "crn") -> tuple[str, bytes | None, str]:
    """Devolve (nome, imagem nova [CRN ou PNG] ou None se pulada, mensagem)."""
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
    if formato == "png":  # só para a prévia
        buf = io.BytesIO()
        nova.save(buf, "PNG")
        return nome, buf.getvalue(), f"{p.linhas} linhas -> fonte {px}px"
    crn = comprimir_crunch(nova)
    if crn[:2] != b"Hx" or struct.unpack_from(">HH", crn, 12) != (1024, 2048) or crn[18] != 2:
        return nome, None, "crunch gerou um arquivo inesperado"
    return nome, crn, f"{p.linhas} linhas -> fonte {px}px"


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


def _sha(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def chave_cache(dados_pagina: bytes, texto: str, op: OpcoesLivro, sha_fonte: str) -> str:
    """Identifica uma página gerada: muda se a página original, o texto, a fonte, as opções
    ou a versão do gerador mudarem."""
    partes = [VERSAO_GERADOR, CRUNCH_SHA256, _sha(dados_pagina), _sha(texto.encode("utf-8")), sha_fonte,
              json.dumps({"peso": op.peso, "entrelinha": op.entrelinha, "tamanho_max": op.tamanho_max})]
    return _sha("|".join(partes).encode())


def _caminho_cache(chave: str) -> str:
    return os.path.join(PASTA_CACHE, chave[:2], chave + ".crn")


def _ler_cache(chave: str) -> bytes | None:
    caminho = _caminho_cache(chave)
    if not os.path.exists(caminho):
        return None
    with open(caminho, "rb") as f:
        dados = f.read()
    if len(dados) < 64 or dados[:2] != b"Hx" or struct.unpack_from(">HH", dados, 12) != (1024, 2048):
        os.remove(caminho)  # arquivo estragado (ex.: interrompido no meio): gera de novo
        return None
    return dados


def _gravar_cache(chave: str, dados: bytes):
    caminho = _caminho_cache(chave)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = f"{caminho}.{os.getpid()}.tmp"
    with open(temporario, "wb") as f:
        f.write(dados)
    os.replace(temporario, caminho)  # atômico: ou a página inteira está no cache, ou não está


def _trabalho(nome, dados, texto, op, formato, chave):
    nome, img, msg = processar_pagina(nome, dados, texto, op, formato)
    if img is not None and chave:
        _gravar_cache(chave, img)  # grava já, para retomar se for interrompido
    return nome, img, msg


def _baixar_prioridade():
    """Deixa este processo (e os que ele criar) com prioridade abaixo do normal no Windows."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass


def gerar(pacote, op: OpcoesLivro, so: set[int] | None = None, mostrar=print,
          formato: str = "crn", nucleos: int | None = None) -> dict[str, bytes]:
    """Gera as páginas novas a partir de um appack.Pacote aberto (o original).

    No formato crn, cada página pronta vai para o cache assim que termina; numa nova
    execução, só são geradas as que faltam ou cujas entradas mudaram.
    """
    if formato == "crn":
        garantir_crunch(mostrar)
    with open(op.fonte, "rb") as f:
        sha_fonte = _sha(f.read())
    textos = textos_das_paginas(pacote.ler("spellBook.json"))
    lista = paginas_do_pacote(pacote.nomes(), textos, so)

    novas, puladas, tarefas = {}, [], []
    for nome, i in lista:
        dados = pacote.ler(nome)
        chave = chave_cache(dados, textos[i], op, sha_fonte) if formato == "crn" else None
        pronta = _ler_cache(chave) if chave else None
        if pronta is not None:
            novas[nome] = pronta
        else:
            tarefas.append((nome, dados, textos[i], op, formato, chave))

    total = len(lista)
    if novas:
        mostrar(f"   livro de magias: {len(novas)} de {total} páginas já prontas (cache)")
    if not tarefas:
        return novas

    nucleos = nucleos or max(1, (os.cpu_count() or 2) // 2)
    mostrar(f"   livro de magias: gerando {len(tarefas)} páginas com {nucleos} núcleos "
            f"(pode interromper: continua de onde parou)")
    _baixar_prioridade()
    feitas, erros = 0, []
    ex = ProcessPoolExecutor(max_workers=nucleos)
    try:
        futuros = [ex.submit(_trabalho, *t) for t in tarefas]
        for fut in as_completed(futuros):
            try:
                nome, img, msg = fut.result()
            except BrokenProcessPool:
                raise
            except Exception as e:  # falhou: não entra no cache, tenta de novo na próxima vez
                erros.append(str(e))
                continue
            feitas += 1
            if img is None:
                puladas.append(f"{nome}: {msg}")  # detecção: sempre dá o mesmo resultado
            else:
                novas[nome] = img
            if feitas % 10 == 0 or feitas == len(tarefas):
                mostrar(f"   livro de magias: {feitas}/{len(tarefas)} páginas geradas")
    except (KeyboardInterrupt, BrokenProcessPool):
        ex.shutdown(wait=False, cancel_futures=True)
        raise SystemExit("geração interrompida. As páginas prontas ficaram guardadas: "
                         "rode de novo para continuar de onde parou.")
    ex.shutdown()
    for p in puladas:
        mostrar(f"   mantida original: {p}")
    if erros:
        raise SystemExit(f"{len(erros)} páginas falharam (ex.: {erros[0][:200]}). Nada foi instalado; "
                         "rode de novo: só as que faltam serão geradas.")
    return novas
