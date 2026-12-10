# Sorcery! Legível

Mod de acessibilidade para **Sorcery!** (inkle, versão do Steam): *Sorcery!* (partes 1 e 2),
*Sorcery! 3* e *Sorcery! 4*. Troca as fontes finas do
jogo (Baskerville) por uma fonte feita para baixa visão, a
[Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/), com traço mais grosso e
tamanho ajustável.

| Antes | Depois |
|---|---|
| Baskerville fina, cinza-claro sobre papel branco | Atkinson Hyperlegible, traço engrossado |

Afeta o texto da história nos pergaminhos, as opções de escolha e os outros textos que usam
a família Baskerville (normal, itálico, negrito e negrito itálico). Os símbolos próprios do
jogo, como as runas das magias, são mantidos do original.

## Como usar

Precisa de Windows e de [Python 3](https://www.python.org/downloads/).

1. **Feche o jogo.**
2. Dê dois cliques em **`instalar.bat`**. Ele encontra sozinho todos os Sorcery! instalados no
   Steam e aplica o mod em cada um. Na primeira vez, ele prepara o ambiente (leva um minuto) e
   faz um backup do arquivo original de cada jogo.
3. Abra o jogo.

Para voltar ao original: feche o jogo e dê dois cliques em **`restaurar.bat`**. Outra opção é,
no Steam, clicar com o botão direito no jogo e ir em *Propriedades → Arquivos instalados →
Verificar integridade dos arquivos*.

Se o Steam atualizar o jogo, o mod some. É só rodar o `instalar.bat` de novo.

## Ajustes

Rode pelo terminal, na pasta do projeto, passando as opções para o `instalar.bat`:

```bat
instalar.bat --tamanho 115            :: letras 15% maiores
instalar.bat --peso 4                 :: traço mais grosso (padrão 2; 0 = fino)
instalar.bat --negrito                :: usa a versão negrito da fonte no texto normal
instalar.bat --espaco 2               :: mais espaço entre as letras (% do tamanho)
instalar.bat --familia C:\fontes\Verdana   :: outra fonte (veja abaixo)
```

Para testar sem mexer no jogo, use o **`previa.bat`** com as mesmas opções. Ele cria imagens
de "antes" e "depois" na pasta `previa/`, simulando o tamanho real na tela.

### Usar outra fonte

Crie uma pasta com quatro arquivos `.ttf` ou `.otf`, com os nomes terminando no estilo:
`Nome-Regular.ttf`, `Nome-Italic.ttf`, `Nome-Bold.ttf`, `Nome-BoldItalic.ttf`. Depois passe a
pasta em `--familia`. Caracteres que faltarem na fonte vêm da Segoe UI do Windows.

## Linha de comando

```bat
.venv\Scripts\python -m sorcery_legivel jogos       :: lista os Sorcery! instalados
.venv\Scripts\python -m sorcery_legivel info        :: estado atual e fontes de cada jogo
.venv\Scripts\python -m sorcery_legivel previa      :: imagens de comparação
.venv\Scripts\python -m sorcery_legivel instalar    :: aplica no jogo
.venv\Scripts\python -m sorcery_legivel restaurar   :: volta o original
```

Sem `--jogo`, os comandos valem para todos os Sorcery! encontrados nas bibliotecas do Steam
(`jogos` lista quais são). Para um jogo só, passe a pasta **antes** do comando:

```bat
.venv\Scripts\python -m sorcery_legivel --jogo "D:\SteamLibrary\steamapps\common\Sorcery! 3" instalar
```

## Como funciona

O jogo guarda o conteúdo em pacotes `.obb` num formato próprio ("AP_Pack"). Cada fonte é um
descritor `.font` ("fontex02") mais uma imagem com todas as letras. O mod gera esses dois
arquivos a partir da fonte nova e monta um `common.obb` novo, igual ao original exceto pelas
fontes trocadas. Os detalhes dos formatos estão em [docs/formatos.md](docs/formatos.md).

O backup do original fica em `backup/<nome do jogo>/` (cerca de 210 MB por jogo, fora do git).

Os três jogos usam o mesmo `common.obb`, idêntico byte a byte, então as fontes trocadas são
as mesmas em todos.

## Estrutura

```
sorcery_legivel/
  appack.py   leitura e escrita dos pacotes .obb
  fontex.py   leitura e escrita das fontes .font
  gerador.py  gera atlas + .font a partir de um .ttf
  previa.py   simula o texto renderizado, para comparar
  cli.py      comandos info / previa / instalar / restaurar
fontes/atkinson/   Atkinson Hyperlegible (licença SIL OFL, ver OFL.txt)
tests/             testes com arquivos sintéticos
docs/              documentação dos formatos
```

Testes: `.venv\Scripts\python -m unittest discover tests`

## Problemas conhecidos

Veja [CHANGELOG.md](CHANGELOG.md).

## Licenças

- Código deste projeto: MIT (ver [LICENSE](LICENSE)).
- Atkinson Hyperlegible: © 2020 Braille Institute of America, SIL Open Font License 1.1.
- Sorcery! é da inkle. Este projeto não distribui nenhum arquivo do jogo: tudo é gerado na
  máquina de quem já tem o jogo.
