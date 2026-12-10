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


def _pagina(fundo, cor_texto, cor_titulo, linhas=3):
    """Página sintética 1024x2048: título colorido e um parágrafo no pé da página."""
    img = Image.new("RGB", (1024, 2048), fundo)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONTE, 34)
    d.text((140, 1600), "Requires a Serpent Ring", font=ImageFont.truetype(FONTE, 44), fill=cor_titulo)
    for i in range(linhas):
        d.text((140, 1850 - (linhas - 1 - i) * 61), "This spell enables the caster to force information",
               font=f, fill=cor_texto, anchor="ls")
    return img


class TestDeteccao(unittest.TestCase):
    def _conferir(self, img, escura):
        p = livro.achar_paragrafo(img)
        self.assertIsNotNone(p)
        self.assertEqual(p.escura, escura)
        self.assertEqual(p.linhas, 3)
        # o texto novo não pode subir até o título (que termina por volta de y=1615)
        self.assertGreaterEqual(p.caixa[1] - p.espaco_acima, 1615)

    def test_pagina_clara(self):
        self._conferir(_pagina((235, 228, 210), (60, 50, 45), (150, 20, 20)), escura=False)

    def test_pagina_escura_titulo_vermelho_escuro(self):
        # como a SSS: fundo quase preto, texto claro, título vermelho escuro
        self._conferir(_pagina((25, 25, 28), (200, 200, 195), (110, 25, 25)), escura=True)


if __name__ == "__main__":
    unittest.main()
