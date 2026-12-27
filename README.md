# Tiny Theme Park

**Navegação** · [Protótipo visual em Unity](#protótipo-visual-em-unity) · [Núcleo Python e planejamento](#núcleo-python-e-planejamento) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

## Protótipo visual em Unity

**Status:** protótipo inicial em C# para **Unity 2022.3 LTS**, com cenário 3D criado automaticamente em Play Mode (sem modelos de terceiros). O núcleo de economia foi escrito sem dependências de Unity, permitindo testes automatizados.

### Abrir no Unity
1. Abra a pasta raiz no **Unity Hub** e escolha uma instalação compatível com Unity 2022.3 LTS.
2. Espere a importação dos scripts e abra ou crie uma cena 3D vazia.
3. Pressione **Play**. Um bootstrap com `RuntimeInitializeOnLoadMethod` gera o parque, câmera, árvores, caminhos, atrações e visitantes animados.

### Jogar
- O parque começa com 300 moedas e uma atração.
- O tempo de simulação avança um minuto a cada oito segundos.
- Visitantes e receitas aumentam de acordo com o número de atrações.
- Clique em **Construir atração** ou pressione **B** para expandir quando houver saldo.
- Pressione **M** ou clique em **Iniciar marketing** para promover o parque por cinco minutos simulados.
- O painel mostra moedas, visitantes, satisfação e custo de expansão.

Consulte o [roteiro de validação no editor](docs/VALIDACAO_UNITY.md) para conferir os controles, o saldo por minuto e a reinicialização.

### Testes do núcleo sem Unity
Instale .NET SDK 8 e execute:

```bash
dotnet run --project Tests/ParkEconomy.Tests.csproj --configuration Release
```

O workflow do GitHub Actions roda este teste de regras de economia. Ele **não** compila nem valida o jogo no editor Unity.

### Arquivos
- `Assets/Scripts/ParkBootstrap.cs`: construção 3D, movimentação visual e interação OnGUI.
- `Assets/Scripts/ParkEconomy.cs`: regras de preço, visitantes e dinheiro.
- `Tests/`: projeto de testes executável em .NET.

### Limites
Protótipo visual sem sistema de salvamento, mapa editável, navegação por caminhos, física detalhada, modelos finais, UI moderna ou build para distribuição. A cena é gerada em tempo de execução; a aparência precisa ser verificada no editor Unity antes de um release.


### Campanhas de marketing

Quando há moedas suficientes e nenhuma campanha ativa, é possível comprar uma promoção. O custo cresce com o número de atrações (`45 + 10 × atrações` moedas), e o efeito dura **cinco minutos simulados**. Durante esse período, cada minuto recebe quatro visitantes adicionais (até o limite de capacidade atual) e um bônus de satisfação. Uma campanha ativa não pode ser comprada novamente até expirar. Se o núcleo de economia for iniciado sem atrações, a campanha pode ser contratada antecipadamente, mas só traz visitantes depois que a primeira atração abre; o tempo da campanha continua correndo.

O núcleo `ParkEconomy.cs` permanece independente da Unity e possui testes sobre cobrança única, expiração, aumento de visitantes, felicidade e rejeição de compras sem saldo. O painel informa o custo ou o tempo restante. A execução visual da Unity ainda precisa de validação no editor para lançamento.

### Relatório financeiro por minuto

O painel apresenta o **saldo líquido do último minuto** (`LastMinuteNetRevenue`): receita bruta de visitantes menos custo de operação das atrações. O saldo total agora é calculado com aritmética de 64 bits e limitado ao maior inteiro suportado, evitando valores negativos por overflow quando a simulação cresce. Os cenários de limite e receita sem visitantes estão cobertos pelos testes do núcleo; não representam uma contabilidade de produção.

A previsão do próximo minuto mostra o saldo esperado com as atrações e a campanha atuais, sem avançar a simulação.

### Checkpoint do núcleo C#

O núcleo C# oferece uma representação textual versionada da economia por
`ExportSnapshot()` e recria uma sessão independente por `ParkEconomy.FromSnapshot(texto)`.
O saldo, as atrações, os visitantes, a satisfação, os minutos, o resultado
financeiro anterior e a duração restante da campanha são preservados.
Por exemplo, após exportar uma sessão durante uma campanha, é possível
restaurá-la e avançar os minutos sem cobrar a promoção novamente.
A entrada inválida é rejeitada antes de construir o estado restaurado.
O formato não inclui cena, controles ou arquivo salvo no Unity e não substitui
o JSON do Python. Veja [formato e limites](docs/DISTRIBUICAO.md#checkpoint-do-núcleo-c).

## Mapa de arquitetura

```mermaid
flowchart TD
    subgraph UNITY["Protótipo visual · Unity"]
        play(["Play Mode / entrada do jogador"])
        bootstrap("ParkBootstrap<br/>Assets/Scripts/ParkBootstrap.cs")
        scene("Cena e painel<br/>gerados em tempo de execução")
        play -->|"inicia e recebe controles"| bootstrap
        bootstrap -->|"monta a cena e renderiza OnGUI"| scene
    end
    subgraph ECON["Domínio · C# sem Unity"]
        economy("ParkEconomy<br/>Assets/Scripts/ParkEconomy.cs")
        dotnet("Testes de economia<br/>Tests/ParkEconomy.Tests.csproj")
        dotnet -->|"verificam as regras"| economy
        checkpoint("Checkpoint textual v1<br/>economia independente")
        economy -->|"exporta e restaura estado"| checkpoint
    end
    subgraph PY["Simulador independente · Python"]
        park("Park e Ride<br/>core.py")
        pytests("Testes de simulação<br/>tests/")
        snapshot("Snapshot JSON v1 local<br/>arquivo novo")
        forecast("Prévia fixa ou variável, avanço e diagnóstico por atração<br/>core.py")
        park -->|"salva ou restaura sob pedido"| snapshot
        park -->|"prevê cenários ou avança período fixo"| forecast
        pytests -->|"verificam a grade e o dia simulado"| park
    end
    bootstrap -->|"consulta e atualiza a economia"| economy

    classDef ui fill:#DCEAF8,stroke:#496785,color:#142638
    classDef model fill:#DCEEE5,stroke:#4C6B59,color:#163225
    classDef sim fill:#F1E8D7,stroke:#796446,color:#32271B
    class play,bootstrap,scene ui
    class economy,dotnet,checkpoint model
    class park,pytests,snapshot,forecast sim
```

- **Unity:** [bootstrap, interação e painel](Assets/Scripts/ParkBootstrap.cs) → [economia C#](Assets/Scripts/ParkEconomy.cs).
- **Testes C#:** [projeto de testes de economia](Tests/ParkEconomy.Tests.csproj), sem carregar o editor.
- **Python:** [simulação da grade e do dia](core.py), snapshots JSON e [testes](tests/), sem dependência da Unity.

O núcleo Python não alimenta o jogo Unity. Os testes automatizados desses dois núcleos não substituem a validação do Play Mode no editor indicado em [ProjectVersion.txt](ProjectSettings/ProjectVersion.txt).

## Núcleo Python e planejamento

### Primeira experiência proposta

O jogador recebe um terreno com área limitada e orçamento fictício. Pode colocar uma atração, abrir caminhos, acompanhar visitantes simulados e conferir receitas e manutenção durante um dia de jogo.

### Regras mínimas

- Toda atração tem custo de construção e operação.
- Construir não pode deixar orçamento negativo.
- Caminhos conectam a entrada às atrações; visitante não deve atravessar áreas não conectadas.
- A atração fechada não gera receita e continua sujeita às regras definidas de manutenção.
- O avanço do tempo deve produzir os mesmos resultados com seed fixa.

### Critérios de aceitação

1. Colocar uma atração reduz o orçamento pelo preço exato.
2. Um caminho desconectado não recebe visitantes.
3. A capacidade máxima de cada atração é respeitada.
4. O resumo diário apresenta entradas e custos sem duplicar lançamentos.
5. O jogador consegue reiniciar o cenário sem carregar dados de sessão anterior.

### Roteiro de implementação

- [x] Definir Unity para o protótipo visual e grade configurável de 3 a 50 células no núcleo Python independente.
- [x] Criar classes de parque, atração e orçamento com testes de domínio.
- [x] Implementar colocação de atrações e caminhos no Python; o layout visual ainda tem posições fixas.
- [x] Simular visitantes deterministicamente nos dois núcleos; o HUD foi implementado no código Unity, mas ainda não foi testado no editor.
- [ ] Validar a sessão visual, controles, desempenho e build Unity antes de publicar imagens como gameplay.

Multiplayer, monetização e física 3D complexa não fazem parte da primeira entrega.

### Testes do núcleo Python

Grade de construção, orçamento, conexão de caminhos, capacidade, receita e manutenção diária.

Use `park.preview_day(visitantes)` para prever atendimento, receita, manutenção e saldo sem avançar o dia nem alterar o parque. Para ver cenários alternativos, ajuste o mapa ou o número de visitantes e rode a prévia novamente. Use `park.run_day(visitantes)` para aplicar o mesmo cálculo e avançar um dia.

Para comparar cenários de jogo em um período, use `park.preview_period(visitantes, dias)` ou a CLI:

```bash
python core.py --forecast 7 --visitors 12
```

A saída JSON tem `days`, `first_day`, `last_day`, `served`, `revenue`, `maintenance` e `balance` (saldo projetado ao final). Aceita de 1 a 365 dias, considera o mesmo layout e número de visitantes por dia e conserva dívidas. A prévia não constrói atrações, não altera o dia ou saldo atual e não grava arquivos; aceita `--load` para consultar um snapshot, mas rejeita `--map` e `--save`. O modelo usa somente moedas fictícias do simulador Python, não a economia C# nem uma projeção econômica real.

Para comparar dias com demandas diferentes, use `park.preview_sequence([0, 5, 12])`
ou a CLI:

```bash
python core.py --forecast-sequence 0,5,12
```

Cada posição da sequência corresponde a um dia futuro, no máximo 365 dias.
A saída JSON contém `summary` com os totais do período, visitantes e não
atendidos, e `daily` com cada dia, demanda, atendidos, não atendidos,
receita, manutenção e saldo acumulado em moedas fictícias. A grade não
muda entre os dias; o saldo atual, o dia e o snapshot de origem permanecem
intactos. Pode usar `--load`, mas não `--visitors`, `--save` ou outro modo
de simulação. Este recurso pertence apenas ao modelo Python, não à Unity.

Para efetivar um cenário fixo no núcleo Python, use `park.advance_period(visitantes, dias)`
ou `--advance DAYS` (1 a 365). O mesmo relatório agregado é retornado e o dia
e saldo passam aos valores finais, sem alterar atrações ou caminhos. Use
`--save` para persistir a nova cópia; o destino deve ser inexistente e o
snapshot de origem fica intacto. Sem `--save`, o avanço existe apenas durante
a execução. Exemplo após criar o snapshot inicial:

```sh
python core.py --load snapshots/parque-dia1.json --advance 7 --visitors 12 --save snapshots/parque-dia8.json
```

A operação recusa combinações com `--forecast`, `--forecast-sequence`, `--diagnostics` e `--map`.
Argumentos inválidos não alteram o estado nem criam arquivos.

Para entender por que uma atração não traz receita antes de avançar o dia,
use `park.preview_diagnostics(visitantes)` ou:

```bash
python core.py --diagnostics --visitors 12
```

O JSON retorna `summary` (os mesmos totais da prévia diária), `unserved`
(visitantes não atendidos) e `rides` em ordem de leitura do mapa. Cada atração
mostra posição, capacidade, atendidos, receita, manutenção, saldo líquido
(`net`) e situação: `closed` (fechada, mesmo que também desconectada),
`disconnected` (aberta, mas sem caminho conectado), ou `available`
(aberta e acessível, inclusive quando não restam visitantes). Todas pagam
manutenção. O diagnóstico usa a mesma alocação que a simulação, aceita
`--load`, não altera a grade, o dia ou o saldo e não pode ser combinado com
`--map`, `--forecast` ou `--save`.

Quando faltam visitantes para encher todas as atrações, o núcleo Python atende por linha e depois por coluna, na ordem de leitura do mapa. Assim, parques com a mesma disposição e estado têm a mesma receita, mesmo quando as atrações foram construídas em ordens diferentes.

No núcleo Python, use `park.set_ride_open((2, 0), False)` para fechar temporariamente uma atração já construída nessa posição e `True` para reabrir. Uma atração fechada para de atender e gerar receita, mas mantém o custo de manutenção. A mudança não avança o dia e não acrescenta controles na Unity.

Para testar outro layout no núcleo Python, use `park.remove_path((1, 0))` e confira a prévia. A entrada permanece no mapa; uma atração desconectada deixa de atender, mas mantém a manutenção. Recoloque o caminho com `park.add_path((1, 0))` para restaurar o acesso.

O arquivo `core.py` contém a implementação executável em Python 3.11+ e `tests/test_core.py` cobre regras, entradas inválidas e repetibilidade. O núcleo Python roda de forma independente da versão visual.

Para executar a demonstração:

```bash
python core.py
```

Use `python core.py --map` para mostrar o mapa da demonstração sem avançar o
dia, ou `park.render_map()` para inspecionar um parque personalizado. A legenda:
`E` entrada, `+` caminho conectado, `-` caminho isolado, `A` atração aberta,
`F` atração fechada e `.` terreno vazio.

O núcleo Python também valida os dados da grade e das atrações antes de
simular ou desenhar: uma edição direta que deixe capacidade negativa ou
posição inválida não produz um relatório nem altera o dia ou o saldo.
A manutenção pode produzir dívida; esse saldo não é apagado quando salvo.

### Salvar e continuar no Python

```bash
mkdir -p snapshots
python core.py --save snapshots/parque-dia1.json
python core.py --load snapshots/parque-dia1.json --visitors 0 --save snapshots/parque-dia2.json
python core.py --load snapshots/parque-dia2.json --map
```

O diretório `snapshots/` está no .gitignore. Os arquivos originais não são modificados. `--save` exige destino novo;
`--load` valida todo o JSON local. Na API, use
`park.save_snapshot(caminho)` e `Park.load_snapshot(caminho)`.
O snapshot é somente do núcleo Python, não do jogo Unity. Veja
[formato, limites e recuperação](docs/DISTRIBUICAO.md#persistência-do-núcleo-python).

Para verificar o comportamento:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

O GitHub Actions executa a suíte em cada PR. A lista de tarefas do roteiro acima descreve o objetivo completo do jogo e não deve ser interpretada como pronto para publicação.

## Candidato de distribuição de fontes

O [guia de distribuição 0.1.0](docs/DISTRIBUICAO.md) documenta o ZIP
reproduzível, o manifesto, as dependências, a validação isolada e as
limitações de distribuição. Não é uma versão comercial do jogo; o editor
Unity e o build visual ainda não foram validados.

## Código e roteiro de estudo

Como prever o próximo minuto mantendo a simulação atual intacta? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).
