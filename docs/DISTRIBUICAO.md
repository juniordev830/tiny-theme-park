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
