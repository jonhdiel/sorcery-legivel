"""Testes dos formatos, com arquivos sintéticos (não precisam do jogo instalado).

Rodar:  .venv\\Scripts\\python -m unittest discover tests
"""

import os
import struct
import tempfile
import unittest

from sorcery_legivel import appack, fontex


def _pacote_sintetico(caminho, arquivos: dict[str, bytes]):
    """Monta um AP_Pack mínimo com a mesma estrutura do jogo."""
    with open(caminho, "wb") as f:
        f.write(b"\0" * 16)
        entradas = []
        for nome, dados in arquivos.items():
            while f.tell() % 16:
                f.write(b"\0")
            entradas.append([nome, f.tell(), len(dados)])
            f.write(dados)
        for e in entradas:
            nb = e[0].encode()
            e.append(f.tell())
            f.write(nb)
        while f.tell() % 16:
            f.write(b"\0")
        idx = f.tell()
        for nome, pos, tam, pn in entradas:
            f.write(struct.pack("<5I", pn, len(nome.encode()), pos, tam, tam))
        total = f.tell()
        f.seek(0)
        f.write(b"AP_Pack!" + struct.pack("<II", total, idx))


class TestAppack(unittest.TestCase):
    def test_substituir_mantem_o_resto(self):
        with tempfile.TemporaryDirectory() as d:
            origem, destino = os.path.join(d, "a.obb"), os.path.join(d, "b.obb")
            arquivos = {"x.png": b"\x89PNG" + b"1" * 50, "pasta/y.json": b"{}", "z.font": b"z" * 7}
            _pacote_sintetico(origem, arquivos)
            fonte_nova = b"fontex02" + b"\0" * 500  # comprime bem
            appack.escrever_pacote(origem, destino, {
                "pasta/y.json": appack.ArquivoNovo(b'{"novo": true}'),
                "z.font": appack.ArquivoNovo(fonte_nova, comprimir=True),
            })
            with appack.Pacote(destino) as p:
                self.assertEqual(p.nomes(), list(arquivos))
                self.assertEqual(p.ler("x.png"), arquivos["x.png"])
                self.assertEqual(p.ler("pasta/y.json"), b'{"novo": true}')
                self.assertTrue(all(e.posicao % 16 == 0 for e in p.entradas))
                # comprimido: o jogo só descomprime quando os dois tamanhos diferem
                e = next(e for e in p.entradas if e.nome == "z.font")
                self.assertTrue(e.comprimido)
                self.assertEqual(e.tamanho_real, len(fonte_nova))
                self.assertEqual(p.ler("z.font"), fonte_nova)

    def test_nome_inexistente(self):
        with tempfile.TemporaryDirectory() as d:
            origem = os.path.join(d, "a.obb")
            _pacote_sintetico(origem, {"a": b"1"})
            with self.assertRaises(KeyError):
                appack.escrever_pacote(origem, os.path.join(d, "b.obb"), {"b": appack.ArquivoNovo(b"2")})


class TestFontex(unittest.TestCase):
    def test_ida_e_volta(self):
        f = fontex.Fonte(1839, -504, 0, 2048, 1024, 0.0625,  # valor exato em float32
                         glifos=[fontex.Glifo(65, 1387, 1, -1375, 1400, 0, 889, 499),
                                 fontex.Glifo(32, 512)],
                         ligaduras=[(102, 105, 0xFB01)],
                         kerning=[(65, 86, -120)])
        dados = fontex.escrever(f)
        self.assertEqual(len(dados), 32 + 2 * 20 + 12 + 12)
        self.assertEqual(fontex.ler(dados), f)

    def test_assinatura_errada(self):
        with self.assertRaises(ValueError):
            fontex.ler(b"naoefont" + b"\0" * 24)


if __name__ == "__main__":
    unittest.main()
