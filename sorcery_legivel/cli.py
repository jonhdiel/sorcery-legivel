"""Linha de comando do Sorcery! Legível.

    python -m sorcery_legivel previa     # gera imagens de comparação em ./previa
    python -m sorcery_legivel instalar   # aplica no jogo (faz backup antes)
    python -m sorcery_legivel restaurar  # volta os arquivos originais
    python -m sorcery_legivel info       # mostra o estado
    python -m sorcery_legivel jogos      # lista os Sorcery! instalados

Sem --jogo, os comandos valem para todos os Sorcery! encontrados no Steam
(a prévia usa o primeiro).
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import re
import shutil
import sys

from PIL import Image

from . import appack, fontex, gerador, livro, previa

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEAM_PADRAO = r"C:\Program Files (x86)\Steam"
PACOTE = "common.obb"
PASTA_BACKUPS = os.path.join(RAIZ, "backup")

# jogos já testados com o mod (nome da pasta no Steam)
JOGOS_TESTADOS = {"Sorcery!", "Sorcery! 3", "Sorcery! 4"}  # 3 e 4: mesmo common.obb do 1

# fonte do jogo -> estilo na família nova
FONTES_ALVO = {
    "Baskerville": "Regular",        # texto da história
    "Baskerville-Italic": "Italic",  # opções de escolha
    "Baskerville-Bold": "Bold",
    "Baskerville-BoldItalic": "BoldItalic",
}

RESERVA_WINDOWS = {
    "Regular": ["segoeui.ttf"],
    "Italic": ["segoeuii.ttf", "segoeui.ttf"],
    "Bold": ["segoeuib.ttf"],
    "BoldItalic": ["segoeuiz.ttf", "segoeuib.ttf"],
}


def _sha256(caminho: str) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(8 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _bibliotecas_steam() -> list[str]:
    """Pastas steamapps de todas as bibliotecas do Steam."""
    vdf = os.path.join(STEAM_PADRAO, "steamapps", "libraryfolders.vdf")
    pastas = [os.path.join(STEAM_PADRAO, "steamapps")]
    if os.path.exists(vdf):
        with open(vdf, encoding="utf-8", errors="replace") as f:
            for caminho in re.findall(r'"path"\s+"([^"]+)"', f.read()):
                pastas.append(os.path.join(caminho.replace("\\\\", "\\"), "steamapps"))
    vistos, unicos = set(), []
    for p in pastas:
        chave = os.path.normcase(os.path.normpath(p))
        if chave not in vistos and os.path.isdir(p):
            vistos.add(chave)
            unicos.append(p)
    return unicos


def jogos_instalados() -> list[str]:
    """Pastas dos jogos Sorcery! instalados (as que têm common.obb)."""
    jogos = []
    for biblioteca in _bibliotecas_steam():
        for pasta in sorted(glob.glob(os.path.join(biblioteca, "common", "Sorcery*"))):
            if os.path.exists(os.path.join(pasta, PACOTE)):
                jogos.append(pasta)
    return jogos


class Jogo:
    """Um jogo instalado e seus arquivos de backup/estado neste projeto."""

    def __init__(self, pasta: str):
        self.pasta = os.path.normpath(pasta)
        self.nome = os.path.basename(self.pasta)
        self.no_jogo = os.path.join(self.pasta, PACOTE)
        self.pasta_backup = os.path.join(PASTA_BACKUPS, self.nome)
        self.backup = os.path.join(self.pasta_backup, PACOTE)
        self.arq_estado = os.path.join(self.pasta_backup, "estado.json")

    @property
    def testado(self) -> bool:
        return self.nome in JOGOS_TESTADOS

    def estado(self) -> dict:
        if os.path.exists(self.arq_estado):
            with open(self.arq_estado, encoding="utf-8") as f:
                return json.load(f)
        return {}

    def salvar_estado(self, estado: dict):
        os.makedirs(self.pasta_backup, exist_ok=True)
        with open(self.arq_estado, "w", encoding="utf-8") as f:
            json.dump(estado, f, indent=2)


def _migrar_backup_antigo():
    """A versão 1.0 guardava um único backup direto em backup/; era sempre do Sorcery! 1."""
    antigo = os.path.join(PASTA_BACKUPS, "estado.json")
    if not os.path.exists(antigo):
        return
    destino = os.path.join(PASTA_BACKUPS, "Sorcery!")
    if os.path.exists(destino):
        return
    os.makedirs(destino)
    for nome in ("estado.json", PACOTE):
        if os.path.exists(os.path.join(PASTA_BACKUPS, nome)):
            shutil.move(os.path.join(PASTA_BACKUPS, nome), os.path.join(destino, nome))
    print(f"backup antigo movido para {destino}")


def _escolher_jogos(args) -> list[Jogo]:
    if args.jogo:
        return [Jogo(args.jogo)]
    pastas = jogos_instalados()
    if not pastas:
        raise SystemExit("não achei nenhum Sorcery! instalado no Steam; use --jogo para indicar a pasta")
    return [Jogo(p) for p in pastas]


def _arquivo_familia(pasta: str, estilo: str) -> str:
    candidatos = [c for c in glob.glob(os.path.join(pasta, "*.[ot]tf"))
                  if os.path.splitext(os.path.basename(c))[0].split("-")[-1].lower() == estilo.lower()]
    if not candidatos:
        raise SystemExit(f"não achei o estilo {estilo} em {pasta} (esperado um arquivo *-{estilo}.ttf)")
    return candidatos[0]


def _reservas(estilo: str) -> list[str]:
    pasta = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    return [os.path.join(pasta, n) for n in RESERVA_WINDOWS[estilo] if os.path.exists(os.path.join(pasta, n))]


def _opcoes(args) -> gerador.Opcoes:
    return gerador.Opcoes(tamanho=args.tamanho / 100, peso=args.peso, espaco_extra=args.espaco / 100)


def _origem_pacote(jogo: Jogo) -> str:
    """Caminho de um common.obb original (o backup, se o jogo já estiver modificado)."""
    est = jogo.estado()
    if est.get("instalado_sha256") and _sha256(jogo.no_jogo) == est["instalado_sha256"]:
        return jogo.backup
    return jogo.no_jogo


def _modulo_fontes(pac: appack.Pacote, args) -> dict[str, appack.ArquivoNovo]:
    """Troca as fontes Baskerville (história, opções, bandeiras) pela família escolhida."""
    trocar = {"Regular": "Bold", "Italic": "BoldItalic"} if args.negrito else {}
    saida = {}
    for nome, estilo in FONTES_ALVO.items():
        if nome + ".font" not in pac or nome + ".ktx" not in pac:
            print(f"  {nome}: não existe neste jogo, pulando")
            continue
        estilo = trocar.get(estilo, estilo)
        original = fontex.ler(pac.ler(nome + ".font"))
        atlas = Image.open(io.BytesIO(pac.ler(nome + ".ktx"))).convert("L")
        ttf = _arquivo_familia(args.familia, estilo)
        dados_font, png, copiados = gerador.gerar(original, atlas, ttf, _reservas(estilo), _opcoes(args))
        if copiados and args.detalhes:
            print(f"  {nome}: {len(copiados)} símbolos do jogo mantidos do original")
        saida[nome + ".font"] = appack.ArquivoNovo(dados_font, comprimir=True)
        saida[nome + ".ktx"] = appack.ArquivoNovo(png)
        print(f"  {nome} <- {os.path.basename(ttf)}")
    return saida


def _modulo_livro(pac: appack.Pacote, args) -> dict[str, appack.ArquivoNovo]:
    """Reescreve as descrições nas páginas do livro de magias."""
    if "spellBook.json" not in pac:
        print("  livro de magias não encontrado neste jogo, pulando")
        return {}
    so = {int(x) for x in args.livro_paginas.split(",")} if args.livro_paginas else None
    op = livro.OpcoesLivro(fonte=_arquivo_familia(args.familia, "Bold" if args.negrito else "Regular"))
    formato = "png" if args.comando == "previa" else "crn"
    return {nome: appack.ArquivoNovo(img) for nome, img in livro.gerar(pac, op, so, formato=formato).items()}


# Módulos do mod: cada um devolve os arquivos que troca no common.obb.
MODULOS = {
    "fontes": _modulo_fontes,
    "livro": _modulo_livro,
}


def _modulos(args) -> list[str]:
    escolhidos = [m.strip() for m in args.modulos.split(",") if m.strip()]
    desconhecidos = [m for m in escolhidos if m not in MODULOS]
    if desconhecidos or not escolhidos:
        raise SystemExit(f"módulo desconhecido: {desconhecidos}; use {', '.join(MODULOS)}")
    return escolhidos


def _gerar_tudo(origem: str, args) -> dict[str, appack.ArquivoNovo]:
    substituicoes = {}
    with appack.Pacote(origem) as pac:
        for nome in _modulos(args):
            print(f"   módulo {nome}:")
            substituicoes.update(MODULOS[nome](pac, args))
    if not substituicoes:
        raise SystemExit("nada a trocar neste jogo")
    return substituicoes


def _conferir(original: str, novo: str, substituicoes: dict[str, appack.ArquivoNovo]):
    """Relê o pacote novo como o jogo faria antes de instalar; levanta erro se algo não bater."""
    with appack.Pacote(original) as a, appack.Pacote(novo) as b:
        if a.nomes() != b.nomes():
            raise RuntimeError("lista de arquivos mudou")
        for nome in b.nomes():
            if nome in substituicoes:
                dados = b.ler(nome)
                if dados != substituicoes[nome].dados:
                    raise RuntimeError(f"{nome}: conteúdo não confere")
                if nome.endswith(".font"):
                    fontex.ler(dados)
                elif nome.endswith(".ktx"):
                    if dados[:2] == b"Hx":  # Crunch: decodifica de verdade
                        livro.decodificar(dados)
                    else:
                        Image.open(io.BytesIO(dados)).verify()
            elif a.ler_bruto(nome) != b.ler_bruto(nome):
                raise RuntimeError(f"{nome}: arquivo original alterado")
    print("  pacote conferido.")


# O jogo é 32 bits e mapeia os .obb na memória. Com o common.obb em 784 MB (páginas do livro
# em PNG), o s2.obb deixou de carregar ("Exec format error") e o jogo não abriu o save da
# parte 2. Por isso o pacote novo não pode crescer muito em relação ao original.
CRESCIMENTO_MAXIMO = 32 << 20  # bytes


def _conferir_tamanho(original: str, novo: str):
    extra = os.path.getsize(novo) - os.path.getsize(original)
    if extra > CRESCIMENTO_MAXIMO:
        raise SystemExit(f"o pacote novo ficaria {extra >> 20} MB maior que o original; o jogo (32 bits) pode "
                         f"não conseguir carregar as outras partes. Nada foi instalado.")


def _cabecalho(jogo: Jogo):
    aviso = "" if jogo.testado else "  [ainda não testado com o mod]"
    print(f"== {jogo.nome}{aviso}\n   {jogo.pasta}")


def cmd_jogos(args):
    pastas = jogos_instalados()
    if not pastas:
        print("nenhum Sorcery! encontrado nas bibliotecas do Steam")
    for p in pastas:
        _cabecalho(Jogo(p))


def cmd_info(args):
    for jogo in _escolher_jogos(args):
        _cabecalho(jogo)
        if not os.path.exists(jogo.no_jogo):
            print("   common.obb não encontrado")
            continue
        est = jogo.estado()
        sha = _sha256(jogo.no_jogo)
        if sha == est.get("instalado_sha256"):
            print("   estado: MOD INSTALADO", est.get("config"))
        elif sha == est.get("original_sha256"):
            print("   estado: original (com backup)")
        else:
            print("   estado: original (sem backup ainda)")
        with appack.Pacote(jogo.no_jogo) as pac:
            for n in sorted(x for x in pac.nomes() if x.endswith(".font")):
                f = fontex.ler(pac.ler(n))
                alvo = " <- trocada pelo mod" if n[:-5] in FONTES_ALVO else ""
                print(f"   {n:30} {len(f.glifos)} letras, {len(f.kerning)} pares de kerning{alvo}")


def cmd_previa(args):
    jogo = _escolher_jogos(args)[0]
    _cabecalho(jogo)
    origem = _origem_pacote(jogo)
    pasta = os.path.join(RAIZ, "previa")
    os.makedirs(pasta, exist_ok=True)
    novas = _gerar_tudo(origem, args)
    with appack.Pacote(origem) as pac:
        for nome, cor in (("Baskerville", (110, 110, 110)), ("Baskerville-Italic", (150, 150, 200))):
            if nome + ".font" not in novas:
                continue
            for rotulo, font_b, ktx in (
                ("antes", pac.ler(nome + ".font"), pac.ler(nome + ".ktx")),
                ("depois", novas[nome + ".font"].dados, novas[nome + ".ktx"].dados),
            ):
                f = fontex.ler(font_b)
                atlas = Image.open(io.BytesIO(ktx)).convert("L")
                img = previa.desenhar(f, atlas, px_em=args.px, cor=cor)
                destino = os.path.join(pasta, f"{nome}-{rotulo}.png")
                img.save(destino)
                if rotulo == "depois":
                    atlas.save(os.path.join(pasta, f"{nome}-atlas.png"))
                print("  ", destino)
        for nome, novo in novas.items():
            if nome.startswith("spellbook-"):
                antes = livro.decodificar(pac.ler(nome)).crop((90, 1200, 934, 1900))
                depois = Image.open(io.BytesIO(novo.dados)).convert("RGB").crop((90, 1200, 934, 1900))
                lado = Image.new("RGB", (antes.width * 2 + 10, antes.height), "white")
                lado.paste(antes, (0, 0)); lado.paste(depois, (antes.width + 10, 0))
                escala = 430 / 1024  # tamanho aproximado da página na tela
                lado = lado.resize((round(lado.width * escala), round(lado.height * escala)), Image.Resampling.LANCZOS)
                destino = os.path.join(pasta, nome.replace(".ktx", ".png"))
                lado.save(destino)
                print("  ", destino)


def _instalar(jogo: Jogo, args):
    _cabecalho(jogo)
    if not os.path.exists(jogo.no_jogo):
        raise SystemExit(f"não achei {jogo.no_jogo}; use --jogo para indicar a pasta do jogo")
    est = jogo.estado()
    sha_atual = _sha256(jogo.no_jogo)
    if sha_atual != est.get("instalado_sha256"):
        # o arquivo do jogo é original (primeira vez, ou o Steam atualizou/restaurou): guarda backup
        print("   fazendo backup do original...")
        os.makedirs(jogo.pasta_backup, exist_ok=True)
        appack.copiar(jogo.no_jogo, jogo.backup)
        est = {"original_sha256": sha_atual}
        jogo.salvar_estado(est)
    elif not os.path.exists(jogo.backup):
        raise SystemExit("o jogo está modificado e o backup sumiu; use 'Verificar integridade' no Steam")

    print("   gerando fontes...")
    substituicoes = _gerar_tudo(jogo.backup, args)
    temporario = jogo.no_jogo + ".novo"
    print("   montando o pacote...")
    appack.escrever_pacote(jogo.backup, temporario, substituicoes)
    try:
        _conferir(jogo.backup, temporario, substituicoes)
        _conferir_tamanho(jogo.backup, temporario)
    except BaseException:
        os.remove(temporario)
        raise
    try:
        os.replace(temporario, jogo.no_jogo)
    except PermissionError:
        os.remove(temporario)
        raise SystemExit("não consegui substituir o arquivo: feche o jogo e tente de novo")
    est["instalado_sha256"] = _sha256(jogo.no_jogo)
    est["config"] = {"familia": os.path.basename(os.path.normpath(args.familia)), "tamanho": args.tamanho,
                     "peso": args.peso, "espaco": args.espaco, "negrito": args.negrito,
                     "modulos": _modulos(args), "livro_paginas": args.livro_paginas}
    jogo.salvar_estado(est)
    print("   pronto!")


def cmd_instalar(args):
    for jogo in _escolher_jogos(args):
        _instalar(jogo, args)
    print("tudo instalado. pode abrir o jogo.")


def _restaurar(jogo: Jogo):
    _cabecalho(jogo)
    est = jogo.estado()
    if not os.path.exists(jogo.backup):
        print("   sem backup (o mod nunca foi instalado aqui); nada a fazer")
        return
    if os.path.exists(jogo.no_jogo) and _sha256(jogo.no_jogo) == est.get("original_sha256"):
        print("   já está original")
        return
    if _sha256(jogo.backup) != est.get("original_sha256"):
        raise SystemExit("o backup não confere com o original registrado; use 'Verificar integridade' no Steam")
    try:
        appack.copiar(jogo.backup, jogo.no_jogo)
    except PermissionError:
        raise SystemExit("não consegui substituir o arquivo: feche o jogo e tente de novo")
    est.pop("instalado_sha256", None)
    est.pop("config", None)
    jogo.salvar_estado(est)
    print("   arquivos originais restaurados.")


def cmd_restaurar(args):
    for jogo in _escolher_jogos(args):
        _restaurar(jogo)


def main(argv=None):
    p = argparse.ArgumentParser(prog="sorcery_legivel", description="Troca as fontes do Sorcery! por fontes mais legíveis.")
    p.add_argument("--jogo", help="pasta de um jogo (padrão: todos os Sorcery! instalados no Steam)")
    sub = p.add_subparsers(dest="comando", required=True)

    def opcoes_fonte(sp):
        sp.add_argument("--familia", default=os.path.join(RAIZ, "fontes", "atkinson"),
                        help="pasta com os arquivos *-Regular/Italic/Bold/BoldItalic.ttf")
        sp.add_argument("--tamanho", type=float, default=100, help="tamanho em %% (100 = igual ao original)")
        sp.add_argument("--peso", type=int, default=2, help="engrossar o traço, em pixels do atlas (0 = sem; padrão 2)")
        sp.add_argument("--espaco", type=float, default=0, help="espaço extra entre letras, em %% do em")
        sp.add_argument("--negrito", action="store_true", help="usar a versão negrito no texto normal")
        sp.add_argument("--detalhes", action="store_true", help="mostrar mais informações")
        sp.add_argument("--modulos", default=",".join(MODULOS),
                        help="o que aplicar, separado por vírgula: fontes (texto da história, opções, "
                             "bandeiras), livro (descrições do livro de magias). Padrão: todos")
        sp.add_argument("--livro-paginas", help="só estas páginas do livro (ex.: 25,53), para testar")

    sub.add_parser("jogos", help="lista os Sorcery! encontrados").set_defaults(func=cmd_jogos)
    sub.add_parser("info").set_defaults(func=cmd_info)
    sp = sub.add_parser("previa"); opcoes_fonte(sp)
    sp.add_argument("--px", type=float, default=22, help="tamanho simulado na tela (pixels por em)")
    sp.set_defaults(func=cmd_previa)
    sp = sub.add_parser("instalar"); opcoes_fonte(sp); sp.set_defaults(func=cmd_instalar)
    sub.add_parser("restaurar").set_defaults(func=cmd_restaurar)

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    args = p.parse_args(argv)
    _migrar_backup_antigo()
    args.func(args)


if __name__ == "__main__":
    main()
