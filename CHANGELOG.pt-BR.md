# Histórico de versões

**Idiomas:** [English](CHANGELOG.md) | Português (Brasil)

## 1.2.0 (2026-12-10)

A ferramenta agora é em inglês: comandos, opções, nomes dos módulos e mensagens. Os nomes
antigos em português deixam de funcionar.

| Antes | Agora |
|---|---|
| `instalar.bat`, `restaurar.bat`, `previa.bat` | `install.bat`, `restore.bat`, `preview.bat` |
| `instalar`, `restaurar`, `previa`, `jogos` | `install`, `restore`, `preview`, `games` |
| `--jogo` | `--game` |
| `--modulos fontes,livro` | `--modules fonts,book` |
| `--tamanho`, `--peso`, `--espaco`, `--negrito` | `--size`, `--weight`, `--spacing`, `--bold` |
| `--familia`, `--detalhes`, `--livro-paginas` | `--family`, `--details`, `--book-pages` |
| pasta `previa/` | pasta `preview/` |

- O `common.obb` gerado é idêntico byte a byte ao da 1.1.1: quem já instalou a 1.1.1 não
  precisa reinstalar. O cache de páginas continua valendo.
- Um nome de módulo desconhecido é recusado antes de fazer qualquer coisa.

## 1.1.1 (2026-12-10)

- Livro de magias: as páginas das magias **SSS** e **FOG**, que são escuras com texto claro,
  agora também são reescritas (texto quase branco). Todas as 340 páginas são reconhecidas.
- O texto novo não sobe mais por cima de títulos coloridos, mesmo vermelho escuro em página
  escura, e sobe no máximo 220 px.
- As outras 332 páginas saem idênticas às da 1.1.0, então o cache continua valendo.
- Documentação em inglês (padrão) e português do Brasil.

## 1.1.0 (2026-12-10)

Testado no jogo no Sorcery! (partes 1 e 2) e no Sorcery! 3. *Sorcery! 3* e *Sorcery! 4* usam o mesmo `common.obb`,
idêntico byte a byte, e recebem exatamente o mesmo arquivo modificado.

### Novidades

- **Livro de magias** (módulo `livro`): as descrições das magias, que são parte das imagens
  das páginas, são reescritas com a fonte nova, quase pretas e maiores quando há espaço.
  332 das 340 páginas.
- **Módulos:** `--modulos fontes,livro` escolhe o que aplicar (padrão: os dois).
- **Sorcery! 3 e 4:** os comandos encontram sozinhos todos os Sorcery! nas bibliotecas do
  Steam e aplicam em cada um. O comando `jogos` lista os encontrados.
- **Retomada:** as páginas prontas ficam em `cache/livro/`. Se a geração for interrompida,
  a próxima execução continua de onde parou; só é refeito o que falhou ou mudou.
- Geração com metade dos núcleos, uma thread por compressão e prioridade baixa.

### Correções e segurança

- O pacote é remontado sem guardar os dados substituídos: com os dois módulos o
  `common.obb` fica só 0,7 MB maior que o original.
- O instalar recusa pacotes que cresçam mais de 32 MB. Numa versão de teste, um pacote de
  784 MB fez o jogo (32 bits) não carregar a parte 2 e oferecer começar do zero.
- Backup separado por jogo em `backup/<nome do jogo>/` (o da 1.0 é movido sozinho).
- `restaurar` não faz nada em jogos onde o mod nunca foi instalado.

### Problemas conhecidos

- As páginas das magias **SSS** e **FOG** continuam com o texto original (corrigido na 1.1.1).
- A cor do texto da história e das opções vem do código do jogo e não muda.
- O ajuste fino entre pares de letras (kerning) da fonte nova ainda não é aproveitado.

## 1.0.0 (2026-12-10)

Primeira versão, testada no Sorcery! (partes 1 e 2, Steam).

- Troca as fontes Baskerville (normal, itálico, negrito, negrito itálico) pela
  Atkinson Hyperlegible, com traço engrossado (`--peso`, padrão 2).
- Opções `--tamanho`, `--peso`, `--espaco`, `--negrito` e `--familia` (qualquer fonte .ttf/.otf).
- Mantém os símbolos próprios do jogo (runas de magia) copiando do atlas original.
- Backup automático, `restaurar` e conferência do pacote antes de instalar.
- `previa` gera imagens de antes/depois sem mexer no jogo.
- Atalhos `instalar.bat`, `restaurar.bat` e `previa.bat`.

### Problemas conhecidos

- A cor do texto (cinza no pergaminho, lilás nas opções) vem do código do jogo e não muda.
- Algumas bandeiras do mapa com textos longos ficam com a última letra atrás do mastro
  (por exemplo, "RETREAT TO THE WELL"). O texto novo é mais estreito que o original, então
  isso parece ser do próprio jogo.
- O ajuste fino entre pares de letras (kerning) da fonte nova ainda não é aproveitado.
