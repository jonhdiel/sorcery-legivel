# Histórico de versões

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
