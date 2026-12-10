"""Leitura e escrita do formato de pacote "AP_Pack!" usado nos arquivos .obb do Sorcery!.

Formato (little-endian), descoberto por análise dos arquivos:

    0   8 bytes  assinatura b"AP_Pack!"
    8   u32      tamanho total do arquivo
    12  u32      posição do índice
    16  ...      dados dos arquivos (cada um começa alinhado em 16 bytes)
    ..  ...      nomes dos arquivos (UTF-8, sem terminador)
    idx ...      índice: uma entrada de 20 bytes por arquivo, até o fim do pacote
                 u32 posição do nome, u32 tamanho do nome,
                 u32 posição dos dados, u32 tamanho, u32 tamanho (repetido)

Arquivos de texto e .font costumam estar comprimidos com zlib dentro do pacote;
o jogo reconhece pelo cabeçalho zlib, então os dois tamanhos são iguais.
"""

from __future__ import annotations

import os
import shutil
import struct
import zlib
from dataclasses import dataclass

MAGIC = b"AP_Pack!"
ALINHAMENTO = 16


@dataclass
class Entrada:
    nome: str
    posicao: int
    tamanho: int
    tamanho2: int


class Pacote:
    """Um pacote AP_Pack aberto para leitura (sem carregar tudo na memória)."""

    def __init__(self, caminho: str):
        self.caminho = caminho
        self._f = open(caminho, "rb")
        cab = self._f.read(16)
        if cab[:8] != MAGIC:
            raise ValueError(f"{caminho} não é um pacote AP_Pack")
        self.tamanho_total, self.pos_indice = struct.unpack_from("<II", cab, 8)
        tamanho_real = os.path.getsize(caminho)
        if self.tamanho_total != tamanho_real:
            raise ValueError(f"{caminho}: tamanho no cabeçalho ({self.tamanho_total}) "
                             f"diferente do real ({tamanho_real})")
        self._f.seek(self.pos_indice)
        indice = self._f.read()
        brutas = [struct.unpack_from("<5I", indice, i) for i in range(0, len(indice) - 19, 20)]
        inicio_nomes = min(b[0] for b in brutas)
        fim_nomes = max(b[0] + b[1] for b in brutas)
        self._f.seek(inicio_nomes)
        nomes = self._f.read(fim_nomes - inicio_nomes)
        self.entradas: list[Entrada] = []
        for pn, tn, pd, t1, t2 in brutas:
            nome = nomes[pn - inicio_nomes: pn - inicio_nomes + tn].decode("utf-8")
            self.entradas.append(Entrada(nome, pd, t1, t2))
        self.inicio_nomes = inicio_nomes
        self.fim_dados = max(e.posicao + e.tamanho for e in self.entradas)
        if self.fim_dados > inicio_nomes:
            raise ValueError("estrutura inesperada: dados depois da tabela de nomes")
        self._por_nome = {e.nome: e for e in self.entradas}

    def close(self):
        self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def nomes(self) -> list[str]:
        return [e.nome for e in self.entradas]

    def __contains__(self, nome: str) -> bool:
        return nome in self._por_nome

    def ler_bruto(self, nome: str) -> bytes:
        e = self._por_nome[nome]
        self._f.seek(e.posicao)
        return self._f.read(e.tamanho)

    def ler(self, nome: str) -> bytes:
        """Lê um arquivo, descomprimindo zlib quando for o caso."""
        dados = self.ler_bruto(nome)
        if dados[:2] in (b"x\xda", b"x\x9c", b"x\x01", b"x^"):
            try:
                return zlib.decompress(dados)
            except zlib.error:
                pass
        return dados


def _alinhar(f):
    resto = f.tell() % ALINHAMENTO
    if resto:
        f.write(b"\0" * (ALINHAMENTO - resto))


def escrever_pacote(origem: str, destino: str, substituicoes: dict[str, bytes]):
    """Cria `destino` igual a `origem`, trocando o conteúdo dos arquivos em `substituicoes`.

    Os dados originais são copiados como estão; os arquivos novos vão no fim
    da área de dados e o índice passa a apontar para eles.
    """
    with Pacote(origem) as pac:
        faltando = [n for n in substituicoes if n not in pac]
        if faltando:
            raise KeyError(f"arquivos não existem no pacote: {faltando}")
        entradas = [Entrada(e.nome, e.posicao, e.tamanho, e.tamanho2) for e in pac.entradas]
        with open(destino, "wb") as out:
            out.write(b"\0" * 16)  # cabeçalho, preenchido no fim
            pac._f.seek(16)
            restante = pac.fim_dados - 16
            while restante > 0:
                bloco = pac._f.read(min(restante, 8 << 20))
                out.write(bloco)
                restante -= len(bloco)
            for e in entradas:
                if e.nome in substituicoes:
                    _alinhar(out)
                    e.posicao = out.tell()
                    e.tamanho = e.tamanho2 = len(substituicoes[e.nome])
                    out.write(substituicoes[e.nome])
            posicoes_nomes = []
            for e in entradas:
                nb = e.nome.encode("utf-8")
                posicoes_nomes.append((out.tell(), len(nb)))
                out.write(nb)
            _alinhar(out)
            pos_indice = out.tell()
            for e, (pn, tn) in zip(entradas, posicoes_nomes):
                out.write(struct.pack("<5I", pn, tn, e.posicao, e.tamanho, e.tamanho2))
            total = out.tell()
            out.seek(0)
            out.write(MAGIC + struct.pack("<II", total, pos_indice))


def copiar(origem: str, destino: str):
    shutil.copyfile(origem, destino)
