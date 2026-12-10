# Histórico de versões

## Próxima versão

- Suporte a *Sorcery! 3* e *Sorcery! 4*: os comandos encontram sozinhos todos os Sorcery!
  nas bibliotecas do Steam e aplicam em cada um. O comando `jogos` lista os encontrados.
- Backup separado por jogo em `backup/<nome do jogo>/`. O backup da 1.0 é movido
  automaticamente para `backup/Sorcery!/`.
- `restaurar` não faz nada em jogos onde o mod nunca foi instalado.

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
