# Registro de validação no Unity

Versão indicada em ProjectSettings/ProjectVersion.txt — **2022.3.62f1**.

Em 24/12/2026, o ambiente de revisão não dispunha do editor Unity. As verificações abaixo continuam pendentes. O teste em Tests/Program.cs cobre a sequência da economia sem carregar o cenário.

Em 01/01/2027, o teste de sessão em .NET passou a comparar a previsão do painel com o saldo esperado **antes** de cada avanço. Depois de cada minuto, verifica o saldo observado, as duas atrações e os minutos decorridos e restantes. Ele também verifica a cobrança única e o estado de uma sessão nova.

Para reproduzir a verificação do núcleo, execute na raiz do projeto com o SDK .NET 8.

```sh
dotnet run --project Tests/ParkEconomy.Tests.csproj --configuration Release
```

Esse teste chama o núcleo diretamente. A tabela de resultados do editor abaixo só deve ser preenchida após uma sessão no Unity.

## Sessão de teste

1. Abra uma cena 3D vazia, limpe o Console e inicie o Play Mode. Confira se aparece apenas um TinyThemeParkRuntime com uma SpinningAttraction. Confirme a câmera, a iluminação, o painel, 300 moedas e uma atração.
2. Dê foco à janela Game. Antes do primeiro avanço do relógio, pressione B e depois M. Confira os números da tabela. Repita M durante a campanha. Não deve haver nova cobrança nem reinício do contador.
3. Aguarde cinco minutos simulados. Cada minuto dura oito segundos com a escala de tempo normal. Confira os saldos se nenhuma outra ação ocorreu.
4. Saia do Play Mode e reinicie na mesma cena. Verifique a ausência de duplicação e o retorno ao estado inicial. Repita a sequência usando os botões do painel.
5. Registre a versão do editor, a plataforma, o resultado de cada sessão e eventuais exceções com o primeiro quadro do código do jogo. Anexe as evidências à issue #16.

| Momento | Atrações | Moedas | Minutos de campanha restantes |
|---|---:|---:|---:|
| Início | 1 | 300 | 0 |
| Construção | 2 | 170 | 0 |
| Marketing | 2 | 105 | 5 |
| Primeiro minuto | 2 | 124 | 4 |
| Segundo minuto | 2 | 170 | 3 |
| Terceiro minuto | 2 | 243 | 2 |
| Quarto minuto | 2 | 343 | 1 |
| Quinto minuto | 2 | 470 | 0 |

## Resultados do editor

| Verificação | Resultado |
|---|---|
| Inicialização, câmera, cena e Console | Pendente |
| Teclado B e M | Pendente |
| Botões e temporizador | Pendente |
| Reinício sem duplicação | Pendente |
