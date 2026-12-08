# Mapa textual do parque

O mapa ajuda a conferir o layout e identificar caminhos que não chegam à entrada.

- `Park.render_map()` mostra uma linha por linha da grade, a partir de y=0.
- Símbolos: `E` entrada, `+` caminho conectado, `-` caminho isolado, `A` atração aberta, `F` atração fechada e `.` terreno vazio.
- O mapa acompanha alterações sem mudar o parque, o dia ou o saldo.
- `python core.py --map` mostra a grade da demonstração. Sem opções, permanece a saída anterior.
