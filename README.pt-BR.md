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
| `fontes` | Texto da história nos pergaminhos, opções de escolha, bandeiras do mapa e contadores (vida, ouro). Troca as fontes Baskerville normal, itálico, negrito e negrito itálico. As runas das magias continuam com o desenho original. |
| `livro` | Descrições das magias no livro de magias. As páginas do livro são imagens com o texto já desenhado: o mod apaga a descrição, reconstrói o papel e escreve o mesmo texto com a fonte nova, mais escura e maior quando há espaço. |

Para aplicar só um módulo, use `--modulos`:

```bat
instalar.bat --modulos fontes          :: só as fontes, sem mexer no livro
instalar.bat --modulos livro           :: só o livro
```

## Como usar

Precisa de Windows e de [Python 3](https://www.python.org/downloads/).

1. **Feche o jogo.**
2. Dê dois cliques em **`instalar.bat`**. Ele encontra sozinho todos os Sorcery! instalados no
   Steam e aplica o mod em cada um.
3. Abra o jogo.

**Na primeira vez**, o `instalar.bat` prepara o ambiente Python, baixa o compressor de texturas
`crunch` (veja abaixo) e gera as 340 páginas do livro. Isso leva **uns 8 minutos**, usando metade
dos núcleos do processador em prioridade baixa, então dá para usar o computador enquanto isso.
As páginas prontas ficam guardadas: as próximas instalações, inclusive nos outros jogos, levam
segundos.

Se a geração for interrompida (janela fechada, computador desligado), é só rodar de novo: ela
**continua de onde parou**. Uma página só é refeita se tiver falhado ou se algo que a afeta
mudar (fonte, opções, o próprio jogo ou a versão do mod).

Para voltar ao original: feche o jogo e dê dois cliques em **`restaurar.bat`**. Outra opção é,
no Steam, clicar com o botão direito no jogo e ir em *Propriedades → Arquivos instalados →
Verificar integridade dos arquivos*.

Se o Steam atualizar o jogo, o mod some. É só rodar o `instalar.bat` de novo.

Os saves não são tocados pelo mod.

## Ajustes

Rode pelo terminal, na pasta do projeto, passando as opções para o `instalar.bat`:

```bat
instalar.bat --tamanho 115            :: letras 15% maiores (só módulo fontes)
instalar.bat --peso 4                 :: traço mais grosso (padrão 2; 0 = fino)
instalar.bat --negrito                :: usa a versão negrito da fonte no texto normal e no livro
instalar.bat --espaco 2               :: mais espaço entre as letras (% do tamanho)
instalar.bat --familia C:\fontes\Verdana   :: outra fonte (veja abaixo)
```

Para testar sem mexer no jogo, use o **`previa.bat`** com as mesmas opções. Ele cria imagens
de "antes" e "depois" na pasta `previa/`, simulando o tamanho real na tela. Para ver só
algumas páginas do livro, use `--livro-paginas 25,53` (número da magia em `spellBook.json`).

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
| `previa/` | imagens de comparação |

## Estrutura

```
sorcery_legivel/
  appack.py   leitura e escrita dos pacotes .obb
  fontex.py   leitura e escrita das fontes .font
  gerador.py  gera atlas + .font a partir de um .ttf      (módulo fontes)
  livro.py    reescreve as páginas do livro de magias      (módulo livro)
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
