"""Linha de comando do Sorcery! Legível.

    python -m sorcery_legivel previa     # gera imagens de comparação em ./previa
    python -m sorcery_legivel instalar   # aplica no jogo (faz backup antes)
    python -m sorcery_legivel restaurar  # volta os arquivos originais
    python -m sorcery_legivel info       # mostra o estado
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import sys

from PIL import Image

from . import appack, fontex, gerador, previa

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOGO_PADRAO = r"C:\Program Files (x86)\Steam\steamapps\common\Sorcery!"
PACOTE = "common.obb"
PASTA_BACKUP = os.path.join(RAIZ, "backup")
ARQ_ESTADO = os.path.join(PASTA_BACKUP, "estado.json")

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


def _estado() -> dict:
    if os.path.exists(ARQ_ESTADO):
        with open(ARQ_ESTADO, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _salvar_estado(estado: dict):
    os.makedirs(PASTA_BACKUP, exist_ok=True)
    with open(ARQ_ESTADO, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2)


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


def _origem_pacote(args) -> str:
    """Caminho de um common.obb original (o backup, se o jogo já estiver modificado)."""
    no_jogo = os.path.join(args.jogo, PACOTE)
    backup = os.path.join(PASTA_BACKUP, PACOTE)
    est = _estado()
    if est.get("instalado_sha256") and os.path.exists(no_jogo) and _sha256(no_jogo) == est["instalado_sha256"]:
        return backup
    return no_jogo


def _gerar_tudo(origem: str, args) -> dict[str, bytes]:
    trocar = {"Regular": "Bold", "Italic": "BoldItalic"} if args.negrito else {}
    substituicoes = {}
    with appack.Pacote(origem) as pac:
        for nome, estilo in FONTES_ALVO.items():
            estilo = trocar.get(estilo, estilo)
            original = fontex.ler(pac.ler(nome + ".font"))
            atlas = Image.open(io.BytesIO(pac.ler(nome + ".ktx"))).convert("L")
            ttf = _arquivo_familia(args.familia, estilo)
            dados_font, png, copiados = gerador.gerar(original, atlas, ttf, _reservas(estilo), _opcoes(args))
            if copiados and args.detalhes:
                print(f"  {nome}: {len(copiados)} símbolos do jogo mantidos do original")
            substituicoes[nome + ".font"] = appack.ArquivoNovo(dados_font, comprimir=True)
            substituicoes[nome + ".ktx"] = appack.ArquivoNovo(png)
            print(f"  {nome} <- {os.path.basename(ttf)}")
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
                    Image.open(io.BytesIO(dados)).verify()
            elif a.ler_bruto(nome) != b.ler_bruto(nome):
                raise RuntimeError(f"{nome}: arquivo original alterado")
    print("pacote conferido.")


def cmd_info(args):
    no_jogo = os.path.join(args.jogo, PACOTE)
    print("jogo:", args.jogo)
    if not os.path.exists(no_jogo):
        print("  common.obb não encontrado")
        return
    est = _estado()
    sha = _sha256(no_jogo)
    if sha == est.get("instalado_sha256"):
        print("  estado: MOD INSTALADO", est.get("config"))
    elif sha == est.get("original_sha256"):
        print("  estado: original (com backup)")
    else:
        print("  estado: original (sem backup ainda)")
    with appack.Pacote(no_jogo) as pac:
        for n in sorted(x for x in pac.nomes() if x.endswith(".font")):
            f = fontex.ler(pac.ler(n))
            print(f"  {n:30} {len(f.glifos)} letras, {len(f.kerning)} pares de kerning")


def cmd_previa(args):
    origem = _origem_pacote(args)
    pasta = os.path.join(RAIZ, "previa")
    os.makedirs(pasta, exist_ok=True)
    novas = _gerar_tudo(origem, args)
    with appack.Pacote(origem) as pac:
        for nome, cor in (("Baskerville", (110, 110, 110)), ("Baskerville-Italic", (150, 150, 200))):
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


def cmd_instalar(args):
    no_jogo = os.path.join(args.jogo, PACOTE)
    if not os.path.exists(no_jogo):
        raise SystemExit(f"não achei {no_jogo}; use --jogo para indicar a pasta do jogo")
    os.makedirs(PASTA_BACKUP, exist_ok=True)
    backup = os.path.join(PASTA_BACKUP, PACOTE)
    est = _estado()
    sha_atual = _sha256(no_jogo)
    if sha_atual != est.get("instalado_sha256"):
        # o arquivo do jogo é original (primeira vez, ou o Steam atualizou/restaurou): guarda backup
        print("fazendo backup do original...")
        appack.copiar(no_jogo, backup)
        est = {"original_sha256": sha_atual}
        _salvar_estado(est)
    elif not os.path.exists(backup):
        raise SystemExit("o jogo está modificado e o backup sumiu; use 'Verificar integridade' no Steam")

    print("gerando fontes...")
    substituicoes = _gerar_tudo(backup, args)
    temporario = no_jogo + ".novo"
    print("montando o pacote...")
    appack.escrever_pacote(backup, temporario, substituicoes)
    try:
        _conferir(backup, temporario, substituicoes)
    except Exception:
        os.remove(temporario)
        raise
    try:
        os.replace(temporario, no_jogo)
    except PermissionError:
        os.remove(temporario)
        raise SystemExit("não consegui substituir o arquivo: feche o jogo e tente de novo")
    est["instalado_sha256"] = _sha256(no_jogo)
    est["config"] = {"familia": os.path.basename(os.path.normpath(args.familia)), "tamanho": args.tamanho,
                     "peso": args.peso, "espaco": args.espaco, "negrito": args.negrito}
    _salvar_estado(est)
    print("pronto! abra o jogo.")


def cmd_restaurar(args):
    no_jogo = os.path.join(args.jogo, PACOTE)
    backup = os.path.join(PASTA_BACKUP, PACOTE)
    est = _estado()
    if not os.path.exists(backup):
        raise SystemExit("não há backup; se precisar, use 'Verificar integridade dos arquivos' no Steam")
    if _sha256(backup) != est.get("original_sha256"):
        raise SystemExit("o backup não confere com o original registrado; use 'Verificar integridade' no Steam")
    try:
        appack.copiar(backup, no_jogo)
    except PermissionError:
        raise SystemExit("não consegui substituir o arquivo: feche o jogo e tente de novo")
    est.pop("instalado_sha256", None)
    est.pop("config", None)
    _salvar_estado(est)
    print("arquivos originais restaurados.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="sorcery_legivel", description="Troca as fontes do Sorcery! por fontes mais legíveis.")
    p.add_argument("--jogo", default=JOGO_PADRAO, help="pasta do jogo")
    sub = p.add_subparsers(dest="comando", required=True)

    def opcoes_fonte(sp):
        sp.add_argument("--familia", default=os.path.join(RAIZ, "fontes", "atkinson"),
                        help="pasta com os arquivos *-Regular/Italic/Bold/BoldItalic.ttf")
        sp.add_argument("--tamanho", type=float, default=100, help="tamanho em %% (100 = igual ao original)")
        sp.add_argument("--peso", type=int, default=2, help="engrossar o traço, em pixels do atlas (0 = sem; padrão 2)")
        sp.add_argument("--espaco", type=float, default=0, help="espaço extra entre letras, em %% do em")
        sp.add_argument("--negrito", action="store_true", help="usar a versão negrito no texto normal")
        sp.add_argument("--detalhes", action="store_true", help="mostrar mais informações")

    sub.add_parser("info").set_defaults(func=cmd_info)
    sp = sub.add_parser("previa"); opcoes_fonte(sp)
    sp.add_argument("--px", type=float, default=22, help="tamanho simulado na tela (pixels por em)")
    sp.set_defaults(func=cmd_previa)
    sp = sub.add_parser("instalar"); opcoes_fonte(sp); sp.set_defaults(func=cmd_instalar)
    sub.add_parser("restaurar").set_defaults(func=cmd_restaurar)

    args = p.parse_args(argv)
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    args.func(args)


if __name__ == "__main__":
    main()
