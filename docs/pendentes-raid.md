# Pendentes do protótipo do raid

Estado no fim da ronda 2 do workflow. O design está em `docs/design-raid.md`; a especificação em `docs/especificacao-fase2.md`, bloco v8 (a secção V8.15 lista os pontos em aberto). Jogabilidade e conteúdo fecharam como "precisa de trabalho".

## Importantes

- **Equilíbrio:** há uma sequência fixa, jogada sem ler nada, que dá "contido com perdas" com dano 1 contra os 4 perfis em todos os drafts (T1 passar; T2 ver clientes e ver NAS; T3 mudar as palavras-passe do NAS; T4 ver o PC da contabilidade e tirar-lhe o cabo; T5 passar). A regra EQ8 não a apanha. Correção: a EQ8 passa a cobrir qualquer sequência fixa, e o cenário é reequilibrado para que nenhum plano cubra as duas famílias de atacante.
- **Aprendizagem:** contra o perfil `antena_wps`, com a conta de admin e sem o registo do router, a jogada que ganha (desligar o WPS no turno 2) não tem evidência que a justifique. Correção: uma investigação "ver configuração do router" que mostre o WPS ligado, ou o alerta de falhas de WPS sem o registo.
- **Facto:** no caminho `antena_wps` com filtro de MAC, o registo do router diz que o intruso entrou às 10:39:58, mas o NAS mostra o mesmo endereço às 10:24 e a apagar cópias às 10:32. A nota de intel também diz que o MAC do inventário entrou "com o mesmo PIN", que o intruso não tinha.

## Menores

- **Ritmo:** uma vitória informada acaba no turno 2 com 3 ações, cerca de 4 a 6 minutos por raid (meta do design: 10 a 15).
- **Draft:** o registo do router e o inventário de MAC nunca mudam o melhor desfecho possível; a conta de admin é obrigatória contra a família do vizinho. O draft fica resolvido ao fim de poucos raids.
- **Evidência:** algumas linhas de log desaparecem entre variantes; a evidência do `antena_psk` mostra a sessão SMB no turno 1, antes do passo acontecer.
- **Redação:** `ELAPSED 03:05` são 3 minutos e 5 segundos; FTP em texto simples e injeção de teclas não são explicados em nenhuma nota; a regra do MAC administrado localmente não fala do bit unicast.
- **UI:** os estados dos equipamentos não envelhecem ("limpo" quando já está comprometido); a dica "1-5 a agir" esconde a tecla `a`; um segundo Enter no ecrã final salta a primeira pergunta do inquérito; "Falha exposta" aparece a vermelho num "contido" limpo; em 80x24 a nota de intel fica cortada.
- **CLI:** `--resumo-registo` escreve "Ainda não há eventos no registo" por cima da tabela dos raids quando só há eventos de raid.
- **README:** a linha de `--raid PERFIL` não diz os nomes dos perfis (`antena_wps`, `antena_psk`, `tecnico_usb`, `tecnico_porta`).

## Testes

- Mutantes sobreviventes: a poda invertida em `find_plan` (M19) e `markup=False` nos ecrãs do raid (U6).
- Nada testa que um jogador que lê as evidências, sem conhecer o perfil, consegue conter cada família. Hoje consegue (antena: 5 de 15 drafts; técnico: 2 de 15), mas uma edição do conteúdo pode estragá-lo sem aviso.

## Fora do raid

- Runner: o processo do código do jogador só é morto pelo pai; se o jogo for morto por um sinal, fica órfão. Voltou a acontecer nas corridas de testes desta ronda (7 processos). Sugestão: `start_new_session` com `killpg`, ou `RLIMIT_CPU`.
- A lista de checks duplicada no exercício de código do boss de zona continua por corrigir.

## Não verificado

- O raid num Windows Terminal real, e tempos de um jogador humano.
- Que versão do BlueZ acrescentou `bluetoothctl devices Connected`; se mudar a palavra-passe WPA2 desliga sempre os clientes de imediato.
