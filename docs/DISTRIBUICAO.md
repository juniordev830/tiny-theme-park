# Candidato de fontes 0.1.0

Este ZIP contém o protótipo, os dois núcleos independentes e seus testes. Não
é um instalador nem um jogo compilado para venda. Requer Python 3.11+ e
.NET SDK 8 para os testes dos núcleos. Para o protótipo 3D, requer o editor
Unity indicado no README; o editor e os módulos do motor não são incluídos.

Em checkout limpo, com Python instalado:

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/package_candidate.py tiny-theme-park-0.1.0.zip
```

O destino deve ser novo. O pacote tem uma lista explícita dos arquivos
versionados, datas fixas, permissões de arquivo e um manifesto SHA-256.
Duas gerações com as mesmas fontes precisam ser idênticas. Não inclui
bibliotecas instaladas, executáveis, dados de parques, chaves ou cache do
editor. A licença MIT do código acompanha o pacote; direitos/condições de
distribuição de um jogo Unity compilado não foram verificados. O projeto
inclui apenas código para primitivas do motor, não texturas ou músicas
externas. Não confunda o código-fonte com a licença do motor.

Extraia o ZIP em diretório novo, entre em `tiny-theme-park-0.1.0` e confira
os hashes de `SHA256SUMS`. Em Linux, por exemplo:

```sh
sha256sum -c SHA256SUMS
python -m unittest discover -s tests -p 'test_*.py' -v
dotnet run --project Tests/ParkEconomy.Tests.csproj --configuration Release
```

A CI repete a extração dos dois núcleos e testa a CLI. O .NET e o Python não
compilam o componente `ParkBootstrap`. O teste visual da issue #16 continua
pendente. Para reverter, retenha o ZIP anterior e seus hashes, abra em outra
pasta e preserve seus snapshots Python. Não há migração de saves Unity.

## Persistência do núcleo Python

O formato JSON v1 grava uma grade de 3 a 50 células por lado, saldo inicial,
saldo atual, dia, caminhos e atrações (posição, capacidade, preço,
manutenção e estado). A dívida de manutenção é preservada. O leitor exige
UTF-8, campos e tipos definidos e no máximo 1.000.000 bytes; rejeita JSON
corrompido, chaves ou posições duplicadas e sobreposições. A gravação cria
arquivo temporário privado, sincroniza dados e faz um link exclusivo para
o destino, sem sobrescrever um arquivo existente. Use diretório privado e
um filesystem que suporte hard links. Verifique permissões no Windows;
não é garantia contra perda de energia, administração hostil do diretório
ou autenticação de arquivos de terceiros. Os testes usam exclusivamente
parques fictícios e arquivos temporários.

## Checkpoint do núcleo C#

O formato canônico da economia C# é uma linha ASCII com oito campos,
separados por `|`: versão, moedas, atrações, visitantes, satisfação,
minutos decorridos, receita líquida do último minuto e minutos restantes
da campanha. Os números usam cultura invariável; a versão atual é 1.
A entrada não pode ultrapassar 128 caracteres e não aceita espaços, campos
extras, zeros à esquerda, sinais positivos ou valores fora dos limites do
domínio. A restauração cria outra instância, não altera a anterior.
Exemplo de sessão inicial:

```csharp
var park = new TinyThemePark.ParkEconomy();
park.TryLaunchCampaign();
park.SimulateMinute();
string checkpoint = park.ExportSnapshot();
var restored = TinyThemePark.ParkEconomy.FromSnapshot(checkpoint);
restored.SimulateMinute();
```

Os testes comparam o estado integral e previsões nos minutos posteriores
à restauração, inclusive com campanha ativa, expansão, estado inicial e
saldo saturado. O formato valida tipos e limites, não autentica a origem
nem comprova a história econômica de um checkpoint. Chame a API na mesma
thread da simulação; não há sincronização para alterações concorrentes.
Não existe gravação automática nem controle de restauração no editor
Unity; o checkpoint é somente da economia C# e não reconstrói a cena,
animações ou relógio fracionário. Não é compatível com o JSON Python.

O núcleo Python aceita `--advance DAYS` para simular 1 a 365 dias no layout fixo;
combine com `--load` e `--save` em arquivos distintos para preservar a origem.
O relatório e os testes de restauração do novo snapshot podem ser executados
a partir do ZIP de fontes, sem Unity.

A prévia variável `--forecast-sequence 0,5,12` também pode usar um snapshot
como origem; não avança nem grava a sessão. A sequência é incompatível com
`--save`, `--visitors` e os demais modos da CLI. O pacote conserva o formato
JSON v1 e permite conferir a previsão diária contra o avanço dia a dia,
sem dependência de Unity.
