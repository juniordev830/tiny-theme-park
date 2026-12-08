# Ordem de atendimento entre atrações

No núcleo Python, para o mesmo layout, estado e número de visitantes,
a previsão e o resultado do dia não devem depender da ordem de construção.

- Visite as atrações em ordem de leitura do mapa: linha (y) e depois coluna (x).
- Só atrações abertas e conectadas atendem, até a capacidade e o número de
  visitantes restantes. Todas as atrações ainda pagam manutenção.
- A previsão não altera o dia nem o saldo. Avançar um dia aplica a mesma
  previsão. Nenhuma regra da Unity muda.
