# Pendentes da experiência da consola de SOC

Estado no fim da ronda 2 do workflow (níveis 1, 2 e boss 5 no formato de caso; nível 3 como controlo). A especificação está em `docs/especificacao-fase2.md`, bloco v7; a direção de design em `docs/design-consola-soc.md`. Os pendentes anteriores continuam em `docs/pendentes-fase2.md`.

## Corrigido depois do workflow

- Nível 1, missão: a instrução para WSL2 estava errada (`ipconfig /all` falha dentro do WSL sem `.exe`, e o `eth0` do `ip link` é uma placa virtual). Passa a mandar correr `ipconfig.exe /all`.
- F4 sem editor configurado: a mensagem passa a dar o comando `nano` pronto a copiar e a dizer para carregar em F5 a seguir.

## Importantes

- Boss de zona, exercício de código: a lista de checks aparece duas vezes (painel `#checks` e relatório completo). Em 80x24 empurra o enunciado para fora do ecrã, e as linhas quebradas perdem a indentação. Sugestão: o relatório mostra só os checks falhados, com indentação pendente.
- F4 sem editor: continua sem abrir nada. Sugestão: procurar um editor no PATH (`nano`, depois `vi`) quando não há variável definida. Precisa de especificação e de testes.
- Runner: o limite de tempo só é imposto pelo processo pai. Se o jogo ou uma corrida de testes for morto a meio, um ciclo infinito do jogador fica a correr sem dono (aconteceu nesta máquina com 7 processos). Sugestão: limite dentro do filho (`RLIMIT_CPU` onde existir, ou um vigia próprio).
- Runner: nada especifica nem testa que o filho corre isolado com `-I` (o mutante sobreviveu). O código do jogador consegue forjar o ficheiro de resultado; aceitar por escrito (um só jogador) ou fechar com um nonce.

## Metas de design que a experiência não cumpre

- O feedback a uma resposta errada passa das 45 palavras em 20 de 28 exercícios, porque "Respondeste" e "Resposta certa" repetem as opções já marcadas.
- A primeira decisão demora cerca de 17 a 18 s no nível 2 e no boss 5 (meta: 15 s).
- O XP na barra de estado não se mexe durante a lição.
- A pergunta do palpite aparece por cima do gancho.
- Escolha múltipla mais verdadeiro/falso: 62%, 50% e 67% (meta a prazo: 40%).

## Enviesamento das métricas

- `seconds_to_first_decision` conta a partir de `level_start`, por isso o gancho já lido no mapa não entra. Favorece os níveis de caso face ao nível 3.
- `next_within_30s` conta a abertura de qualquer outro nível, não só do seguinte.

## Conteúdo, menores

- Nível 1: a cifra de disco é avaliada antes de ser ensinada; o CPU nunca é praticado; o feedback do palpite denuncia o exercício 1; "Media Access Control address" é rejeitado; os minutos declarados (8) estão acima do tempo estimado.
- Nível 2: o texto do evil twin devia dizer que a cifra do WiFi não protege do dono do ponto de acesso, mas o HTTPS protege o conteúdo; a resposta curta sobre NFC devia aceitar "RFID"; infravermelhos e emparelhamento Bluetooth são avaliados antes de ensinados; o padrão do `nmcli` aceita `-f SSID` sem `SECURITY` e rejeita o sufixo válido `ifname wlan0`.
- Nível 5: o exercício 5 apresenta o modo de transição "WPA2 WPA3" como limpo, o que contradiz em parte o nível 2; a explicação do exercício 1 apresenta a volatilidade da RAM como proteção.

## UI, menores

- O resultado não explica a regra das estrelas nem mostra o melhor resultado numa repetição.
- Um boss falhado mostra "Erros 4/3"; a barra do boss diz "PEDIDO #005".
- "F1 referência" falta nas dicas dos exercícios de resposta curta e de ordenação.
- "Seguidas" volta a 0 ao retomar uma lição.
- Código: quando todos os valores obtidos são `None`, falta a dica de que a função não tem `return`.

## Testes

- Mutantes: 36 de 38 apanhados. Sobrevivem o isolamento `-I` (lacuna acima) e um em `rewards._finish` que é provavelmente equivalente.
- Os testes de texto exato em `tests/test_world1_v7.py` congelam a redação dos níveis 1, 2 e 5.

## Não verificado

- O aspeto num Windows Terminal ou numa sessão WSL2 reais (é para isso que serve `--teste-glifos`).
- Tempos de um jogador humano; todos os tempos são estimativas por contagem de palavras.
- O formato real das colunas do `nmcli`, e a missão com saída real de Windows e macOS.
- As ligações externas (não foram abertas).

## Documentos por atualizar se a experiência ficar

- `docs/requisitos.md` ainda diz "sem narrativa por agora" e que cada lição começa com cartões.
