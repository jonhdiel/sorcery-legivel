# Sorcery! Legível

**Idiomas:** [English](README.md) | Português (Brasil)

Mod de acessibilidade para **Sorcery!** (inkle, versão do Steam), para quem tem baixa visão.
Funciona em *Sorcery!* (partes 1 e 2), *Sorcery! 3* e *Sorcery! 4*.

O jogo usa uma Baskerville fina, em cinza-claro sobre papel branco, e reduz as páginas na tela.
O mod troca esse texto pela [Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/),
uma fonte feita para baixa visão, com traço mais grosso e mais escuro.

## Módulos

O mod é dividido em módulos. Por padrão, os dois são aplicados.

| Módulo | O que muda |
|---|---|
| `fonts` | Texto da história nos pergaminhos, opções de escolha, bandeiras do mapa e contadores (vida, ouro). Troca as fontes Baskerville normal, itálico, negrito e negrito itálico. As runas das magias continuam com o desenho original. |
| `book` | Descrições das magias no livro de magias. As páginas do livro são imagens com o texto já desenhado: o mod apaga a descrição, reconstrói o papel e escreve o mesmo texto com a fonte nova, mais escura e maior quando há espaço. Páginas de papel escuro e texto claro (SSS, FOG) recebem texto quase branco. |

Para aplicar só um módulo, use `--modules`:

```bat
install.bat --modules fonts           :: só as fontes, sem mexer no livro
install.bat --modules book            :: só o livro
```

## Como usar

Precisa de Windows e de [Python 3](https://www.python.org/downloads/).

1. **Feche o jogo.**
2. Dê dois cliques em **`install.bat`**. Ele encontra sozinho todos os Sorcery! instalados no
   Steam e aplica o mod em cada um.
3. Abra o jogo.

**Na primeira vez**, o `install.bat` prepara o ambiente Python, baixa o compressor de texturas
`crunch` (veja abaixo) e gera as 340 páginas do livro. Isso leva **uns 8 minutos**, usando metade
dos núcleos do processador em prioridade baixa, então dá para usar o computador enquanto isso.
As páginas prontas ficam guardadas: as próximas instalações, inclusive nos outros jogos, levam
segundos.

Se a geração for interrompida (janela fechada, computador desligado), é só rodar de novo: ela
**continua de onde parou**. Uma página só é refeita se tiver falhado ou se algo que a afeta
mudar (fonte, opções, o próprio jogo ou a versão do mod).

Para voltar ao original: feche o jogo e dê dois cliques em **`restore.bat`**. Outra opção é,
no Steam, clicar com o botão direito no jogo e ir em *Propriedades → Arquivos instalados →
Verificar integridade dos arquivos*.

Se o Steam atualizar o jogo, o mod some. É só rodar o `install.bat` de novo.

Os saves não são tocados pelo mod.

## Ajustes

Rode pelo terminal, na pasta do projeto, passando as opções para o `install.bat`:

```bat
install.bat --size 115                :: letras 15% maiores (só módulo fonts)
install.bat --weight 4                :: traço mais grosso (padrão 2; 0 = fino)
install.bat --bold                    :: usa a versão negrito da fonte no texto normal e no livro
install.bat --spacing 2               :: mais espaço entre as letras (% do tamanho)
install.bat --family C:\fontes\Verdana :: outra fonte (veja abaixo)
```

Para testar sem mexer no jogo, use o **`preview.bat`** com as mesmas opções. Ele cria imagens
de antes ("before") e depois ("after") na pasta `preview/`, simulando o tamanho real na tela. Para ver só
algumas páginas do livro, use `--book-pages 25,53` (número da magia em `spellBook.json`).

### Usar outra fonte

Crie uma pasta com quatro arquivos `.ttf` ou `.otf`, com os nomes terminando no estilo:
`Nome-Regular.ttf`, `Nome-Italic.ttf`, `Nome-Bold.ttf`, `Nome-BoldItalic.ttf`. Depois passe a
pasta em `--family`. Caracteres que faltarem na fonte vêm da Segoe UI do Windows.

## Linha de comando

```bat
.venv\Scripts\python -m sorcery_legivel games       :: lista os Sorcery! instalados
.venv\Scripts\python -m sorcery_legivel info        :: estado atual e fontes de cada jogo
.venv\Scripts\python -m sorcery_legivel preview     :: imagens de comparação
.venv\Scripts\python -m sorcery_legivel install     :: aplica no jogo
.venv\Scripts\python -m sorcery_legivel restore     :: volta o original
```

Sem `--game`, os comandos valem para todos os Sorcery! encontrados nas bibliotecas do Steam
(`games` lista quais são). Para um jogo só, passe a pasta **antes** do comando:

```bat
.venv\Scripts\python -m sorcery_legivel --game "D:\SteamLibrary\steamapps\common\Sorcery! 3" install
```

Os comandos, as opções e as mensagens da ferramenta são em inglês.

## Como funciona

O jogo guarda o conteúdo em pacotes `.obb` num formato próprio ("AP_Pack"). O mod lê o
`common.obb` original, gera os arquivos novos de cada módulo e monta um `common.obb` novo, igual
ao original exceto pelos arquivos trocados. Antes de colocar no jogo, ele relê o pacote novo
como o jogo faria e confere o tamanho.

- **Fontes:** cada fonte é um descritor `.font` ("fontex02") mais uma imagem com todas as
  letras. O mod desenha as letras da fonte nova e gera os dois arquivos.
- **Livro:** as páginas são texturas Crunch (DXT5). O mod decodifica, reescreve a descrição e
  comprime de novo com o [crunch](https://github.com/BinomialLLC/crunch) oficial (domínio
  público), baixado na primeira vez para `ferramentas/crunch/` e conferido por SHA-256.

**Limite de tamanho:** o jogo é 32 bits e carrega os `.obb` na memória. Se o `common.obb`
crescer muito, o jogo não consegue carregar o conteúdo das partes e oferece começar do zero em
vez de abrir o save. Por isso o mod recusa instalar se o pacote ficar mais de 32 MB maior que o
original (com os dois módulos, ele fica 0,7 MB maior).

Os três jogos usam o mesmo `common.obb`, idêntico byte a byte, e recebem exatamente o mesmo
arquivo modificado.

Detalhes dos formatos: [docs/formats.pt-BR.md](docs/formats.pt-BR.md).

### Arquivos locais (fora do git)

| Pasta | Conteúdo |
|---|---|
| `backup/<jogo>/` | `common.obb` original de cada jogo (cerca de 210 MB cada) e o estado da instalação |
| `cache/livro/` | páginas do livro já geradas (cerca de 140 MB) |
| `ferramentas/crunch/` | compressor crunch, baixado na primeira vez |
| `preview/` | imagens de comparação |

## Estrutura

```
sorcery_legivel/
  appack.py   leitura e escrita dos pacotes .obb
  fontex.py   leitura e escrita das fontes .font
  gerador.py  gera atlas + .font a partir de um .ttf      (módulo fonts)
  livro.py    reescreve as páginas do livro de magias      (módulo book)
  previa.py   simula o texto renderizado, para comparar
  cli.py      comandos e lista de módulos
fontes/atkinson/   Atkinson Hyperlegible (licença SIL OFL, ver OFL.txt)
tests/             testes com arquivos sintéticos
docs/              documentação dos formatos
```

Testes: `.venv\Scripts\python -m unittest discover tests`

## Problemas conhecidos

Veja [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md).

## Licenças

- Código deste projeto: MIT (ver [LICENSE](LICENSE)).
- Atkinson Hyperlegible: © 2020 Braille Institute of America, SIL Open Font License 1.1.
- crunch: domínio público (BinomialLLC). Não é distribuído aqui: é baixado na primeira execução.
- Sorcery! é da inkle. Este projeto não distribui nenhum arquivo do jogo: tudo é gerado na
  máquina de quem já tem o jogo.
