"""Testes do módulo do livro de magias que não precisam do jogo nem do crunch."""

import json
import os
import unittest

from PIL import Image, ImageDraw, ImageFont

from sorcery_legivel import livro

FONTE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "fontes", "atkinson", "AtkinsonHyperlegible-Regular.ttf")


class TestCache(unittest.TestCase):
    def setUp(self):
        self.op = livro.OpcoesLivro(fonte=FONTE)

    def test_chave_muda_com_cada_entrada(self):
        base = livro.chave_cache(b"pagina", "texto", self.op, "fonte")
        self.assertEqual(base, livro.chave_cache(b"pagina", "texto", self.op, "fonte"))
        self.assertNotEqual(base, livro.chave_cache(b"outra", "texto", self.op, "fonte"))
        self.assertNotEqual(base, livro.chave_cache(b"pagina", "outro", self.op, "fonte"))
        self.assertNotEqual(base, livro.chave_cache(b"pagina", "texto", self.op, "outra"))
        op2 = livro.OpcoesLivro(fonte=FONTE, peso=3)
        self.assertNotEqual(base, livro.chave_cache(b"pagina", "texto", op2, "fonte"))


class TestPaginas(unittest.TestCase):
    def test_nomes_e_textos(self):
        js = json.dumps({"pages": [{"name": "preface"}, {"name": "ZAP", "description": "Raio."}]}).encode()
        textos = livro.textos_das_paginas(js)
        self.assertEqual(textos, {1: "Raio."})
        nomes = ["spellbook-01-left.ktx", "spellbook-01-right-unavailable-counter.ktx",
                 "spellbook-00-left.ktx", "spellbook-01-left.img", "spellbook-icon.ktx"]
        self.assertEqual(livro.paginas_do_pacote(nomes, textos),
                         [("spellbook-01-left.ktx", 1), ("spellbook-01-right-unavailable-counter.ktx", 1)])

    def test_quebra_de_linha_respeita_largura(self):
        fonte = ImageFont.truetype(FONTE, 40)
        d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        linhas = livro._quebrar("uma frase longa que precisa quebrar em várias linhas", fonte, 300, d)
        self.assertGreater(len(linhas), 1)
        self.assertTrue(all(d.textlength(l, font=fonte) <= 300 for l in linhas if " " in l))


if __name__ == "__main__":
    unittest.main()
