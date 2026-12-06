# Horário de operação das atrações no núcleo Python

O jogador pode simular a manutenção de uma atração sem removê-la do mapa.
Use `Park.set_ride_open(position, opened)` para fechar ou reabrir uma atração
construída. A operação não avança o dia nem cobra taxa; repetir o mesmo estado
não altera o resultado.

- Fechada: não atende visitantes nem gera receita, mas mantém a manutenção.
- Reaberta: volta a atender se ligada à entrada, até sua capacidade.
- Posição inválida, vazia ou estado que não seja booleano: rejeitar sem
  alterar o parque.
- Prévia e execução devem concordar para o mesmo estado.

A entrega abrange o núcleo Python. Ela não adiciona um comando no jogo Unity.
