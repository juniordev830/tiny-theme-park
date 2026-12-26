# Ordem de atendimento entre atrações

No núcleo Python, para o mesmo layout, estado e número de visitantes,
a previsão e o resultado do dia não devem depender da ordem de construção.

- Visite as atrações em ordem de leitura do mapa: linha (y) e depois coluna (x).
- Só atrações abertas e conectadas atendem, até a capacidade e o número de
  visitantes restantes. Todas as atrações ainda pagam manutenção.
- A previsão não altera o dia nem o saldo. Avançar um dia aplica a mesma
  previsão. Nenhuma regra da Unity muda.

- O diagnóstico diário deve explicitar capacidade, atendidos, receita,
  manutenção e saldo líquido por atração, além dos totais e visitantes não
  atendidos. Uma atração aberta e acessível permanece disponível mesmo com
  demanda esgotada; uma fechada tem precedência sobre desconectada.
- O diagnóstico é somente leitura, inclusive a partir de um snapshot, e
  compartilha o cálculo da prévia diária sem mudar o formato desta.
