# Cyberjogo: especificação da fase 2

> Documento histórico. As regras de passagem e de estrelas mudaram depois: valem as do README.

Versão 8 (o bloco "Protótipo do raid jogável (v8)" é normativo e, onde contradiz qualquer texto anterior, vale o **[v8]**; acrescenta um modo de jogo e não muda os níveis). Antes disso, versão 7 (o bloco "Experiência da consola de SOC (v7)" é normativo e, onde contradiz qualquer texto anterior, vale o **[v7]**; aplica-se a uma fatia vertical e deixa o resto como estava). Antes disso, versão 6 (os blocos "Alterações da segunda ronda de correções (v5)" e "Alterações da terceira ronda de correções (v6)" são normativos; onde o **[v6]** contradiz texto anterior, incluindo o bloco v5, vale o **[v6]**; as alterações da revisão da ronda 1 estão marcadas com **[v2]**, as da ronda 2 com **[v3]** e as da ronda de correções com **[v4]**). Onde um texto **[v4]** contradiz um texto anterior, vale o **[v4]**. Este documento é o contrato único da fase 2. Os testes e o código são escritos a partir dele, de forma independente. Em caso de dúvida vale o que aqui está; o que aqui não está não deve ser testado nem assumido. Os requisitos de origem estão em `docs/requisitos.md` (os IDs entre parênteses referem-se a esse documento).

## Alterações da ronda de correções (v4)

Resumo; o texto que vale está nas secções indicadas.

- Mundo 1 com 15 níveis em 3 zonas (lições 1 a 4, boss 5; lições 6 a 9, boss 10; lições 11 a 14, boss de mundo 15). Os antigos níveis 3, 7 e 9 foram partidos em dois e há uma lição nova de aquecimento de código (secção 10). XP do Mundo 1 completo: 800 (era 640).
- Estado guardado na versão 3. Um ficheiro da versão 2 (disposição de 10 níveis) é posto de lado, sem ser apagado (secção 6.2).
- Runner: cada resultado traz a chamada feita (`CheckResult.call`), as exceções trazem o número da linha no ficheiro do jogador, o formato do ficheiro de resultado dos checks passa a ser contrato, e `run_checks` nunca levanta `OSError` (secção 4).
- `grading.parse_order` aceita algarismos sem separadores; precisões a `normalise` (secção 3).
- `rewards.record_lesson` rejeita estrelas que não sejam inteiros; entregar um boss de mundo cumpre o objetivo da semana (secções 7 e 8).
- Ritmo semanal: `boss_week`, `idle` (pausa automática quando não há níveis por concluir), `add_world_boss`, `set_idle`, sem linha de reparação com 0 semanas seguidas, e a palavra "não cumprida" em vez de "falhada" (secções 8 e 9.3).
- Interface: `GameApp.save_state` (uma falha ao gravar já não rebenta o jogo), `GameApp.sync_week`, F5 num worker, `#target` e mensagens visíveis a 80x24, relatório com a chamada, aviso sobre `print()`, cartão anterior, aviso de retoma, aviso ao abrir outro nível com uma sessão a meio, ligações no resultado falhado e no inventário, teclas `+` e `-` no objetivo, confirmação antes de entregar um boss de mundo sem resposta (secção 9).
- Regras revogadas: os casos de algarismos não ASCII nos checks e a pista obrigatória sobre `isdigit()` (secção 10, [v3]); "nenhuma ligação quando não passa" (secção 9.4, [v2]); as teclas `a` e `d` do ecrã semanal (secção 9.3).
- Regras de arquitetura passam a ser testadas (secção 0).

## Alterações da segunda ronda de correções (v5)

Este bloco é normativo e, onde contrariar texto mais antigo, vale este. As linhas antigas que contrariava foram marcadas com **[v5]**.

**Secção 2, `content.load_levels`.** Uma entrada da pasta de conteúdo cujo nome acaba em `.toml` e que não pode ser lida (é uma pasta, não há permissão de leitura, outro `OSError`) dá `ContentError` com o caminho na mensagem, como qualquer outro erro de conteúdo. Nunca sai um `OSError` de `load_levels`.

**Secção 4, runner.** O ficheiro do jogador é executado com `__name__ == "jogador"`, por isso um bloco `if __name__ == "__main__":` do jogador não corre durante os testes (pode ter `input()` ou `print()` sem estragar a correção).

**Secção 6.2, `migrate`.** Num estado da versão 1, só as chaves da versão 1 são lidas: `schema_version`, `created_at`, `xp`, `levels` e `ledger` (as quatro últimas ficam iguais, como diz a secção 6.2). Chaves a mais (`weekly`, `inventory`, `session`, `world_bosses`, `active_title` ou outras) são ignoradas: o resultado é igual ao que se obteria sem elas. (Corrigido na revisão da ronda 2: uma redação anterior punha `ledger` entre as chaves ignoradas, o que contrariava a invariante do ledger.)

**Secção 9.2, mapa.** `enter` num nível bloqueado não abre nada e o resumo do mapa passa a conter `Bloqueado` e o número do nível que é preciso concluir primeiro (o primeiro nível ainda não passado). O aviso desaparece quando o realce muda. **[v6]** As setas param também nos níveis bloqueados, por isso o aviso alcança-se só com o teclado (bloco v6, secção 9.2); a legenda do mapa continua a explicar o símbolo `–`.

**Secção 9.4, saltar pela segunda vez (decisão: um exercício prático não pode prender o nível).** `f8` continua a valer só para `code` e `mission`.
- Primeiro salto de um exercício (o índice ainda não está em `missed`): como antes, entra em `missed` e vai para o fim da fila. O texto de `#feedback` contém `volta` e avisa que um segundo salto o dá por falhado.
- Segundo salto (o índice já está em `missed`, porque o exercício voltou, nesta sessão ou numa sessão retomada): o exercício sai da fila de vez (não é posto no fim), continua em `missed`, fase `"feedback"`, e o texto de `#feedback` contém `não volta`. A sessão é gravada como em qualquer feedback. A explicação e a solução continuam a não ser mostradas (COD-05).
- Quando a fila fica vazia o nível termina pelo caminho normal: a pontuação conta o exercício como falhado e a regra dos 70% decide. Vale também para os bosses de zona. LIC-04 mantém-se: o exercício falhado voltou a aparecer uma vez.
- Uma resposta errada nos tipos da fase 1 não muda: volta ao fim da fila até ser acertada.

**Secção 9.4, caixa `#paste`.**
- `#paste` tem `soft_wrap == True`: uma linha colada mais larga do que a caixa parte-se em várias, e nunca aparece a barra de deslocamento horizontal (`paste.show_horizontal_scrollbar == False`), que a 80x24 tapava a única linha de texto.
- A 80x24, numa missão com `patterns` cujo enunciado é curto (cabe com folga), a caixa mostra pelo menos 2 linhas de texto (`paste.size.height >= 2`) e o enunciado continua a caber (`scroll.max_scroll_y == 0`). A caixa pode encolher para 1 linha de texto quando o enunciado não coubesse de outro modo (regra antiga da linha de 64 caracteres mantém-se).
- A mensagem de validação falhada termina com a indicação de que `F2` dá uma pista, enquanto houver pistas por pedir (`hints_shown < len(hints)`); nesse caso `#feedback` contém `F2`.

**Secção 9.4, outros.**
- Enquanto `#feedback` não tem texto, não ocupa espaço (`display == False`); passa a `True` quando recebe texto. Assim um cartão que cabe não mostra `PgDn` por causa da margem de um widget vazio.
- Enquanto `checks_running` é `True`, `#feedback` contém `A correr` e já não contém o relatório da execução anterior (o relatório antigo estava desatualizado). O `#hint` continua a conter `A correr`.
- Resultado de um boss de zona passado à primeira: a linha do XP mostra a decomposição e contém `60 + 20`.

**Secção 9.5, boss de mundo.** Ao abrir o ecrã de um boss já entregue, o foco fica em `#grade` (`app.focused` é o widget `#grade`). Num boss ainda não entregue o foco fica como estava.

**Secção 10, conteúdo.**
- Tabela: o `roadmap` do nível 4 passa a `Python` (é o tópico do roadmap para esta lição). O título de cada nível do Mundo 1 tem no máximo 55 caracteres, para caber na linha do mapa a 80 colunas (o do nível 9 tem de ser encurtado; o tema mantém-se).
- 10.1: a pasta `solucoes/` só tem ficheiros de exercícios que existem: cada ficheiro chama-se `<id do nível>-exNN.py` para um `code` na posição NN (base 1) ou `<id>-exNN.txt` para uma missão com `patterns` nessa posição. Qualquer outro ficheiro é um erro (apanha os ficheiros da disposição antiga).
- 10.2, degraus antes do boss 10 (o `normalise_mac` deixava de ser o primeiro sítio onde aparecem `for` e métodos de texto):
  - Nível 6: um `code` com a função `count_ones(bits)`, que devolve quantos caracteres `"1"` há num texto como `"1011 0001"` (os espaços e os zeros não contam). É o primeiro exercício com um ciclo `for`; tem no máximo 6 checks e pelo menos 2 pistas, e uma das pistas contém `for`. Checks obrigatórios (argumento único, esperado): `"1011 0001"` dá 4, `""` dá 0, `"0000"` dá 0, `"1111 1111"` dá 8.
  - Nível 7 (**[v6]** o `byte_to_hex` passou para o nível 9 e o `is_hex_text` é o único `code` do nível 7; ver o bloco v6): além do `byte_to_hex`, um segundo `code` com a função `is_hex_text(text)`: `True` se o texto não for vazio e todos os caracteres forem dígitos hexadecimais, maiúsculos ou minúsculos; `False` caso contrário. Pratica `lower()`, `for`, `in` e a validação carácter a carácter que o boss 10 vai pedir. No máximo 8 checks; pelo menos 2 pistas, uma delas contém `lower`. Checks obrigatórios: `"1f"` True, `"1F"` True, `"1g"` False, `""` False, `"0x1f"` False, `"1 f"` False. O nível 7 fica com no máximo 7 exercícios ao todo (sai uma pergunta de escolha ou de verdadeiro/falso, para a duração não crescer). **[v6]** O limite passa a 6.
  - O cartão do nível 4 sobre o que os exercícios assumem diz onde aparecem: o `for` no nível 6, os métodos de texto no nível 7, tudo junto no boss 10.
- 10.2, checks a mais, para soluções erradas deixarem de passar (todos de argumento único):
  - Nível 4: o limite passa a 8 checks por `code`. `is_wireless`: `"hdmi"`, `"thunderbolt"` e `""` dão False.
  - Nível 7 (**[v6]** agora nível 9), `byte_to_hex`: 86 dá `"56"`, 129 dá `"81"`, 104 dá `"68"`.
  - Nível 10, `normalise_mac`, esperado `""`: `"00.1a.2b.3c.4d.5e"`, `"00:1a:2z:3c:4d:5e"`, `"00:1a:2b:zz:4d:5e"`, `"001a2b3c4d5e"`.
  - Nível 13, `is_valid_ipv4`, esperado False: `"1.2.300.4"`, `"1a.2.3.4"`, `"10.0.x0.1"`, `"::1"`.
- 10.3, nível 14: o diagnóstico passa a ter três testes, no cartão e no `reference`: 1) ping ao default gateway; 2) ping a um endereço IP público (por exemplo `1.1.1.1`), que testa a saída para a internet sem usar DNS; 3) `nslookup`. Só se conclui "DNS avariado" quando 1 e 2 respondem e 3 falha. O cartão que contém `ping` e `nslookup` contém também `1.1.1.1`, e o `reference` também. A pergunta "o ping responde e o nslookup falha" diz no enunciado que o ping a um IP público também responde. O `short` cuja resposta é `nslookup` aceita também `dig`, `host` e `Resolve-DnsName`.
- 10.3, respostas `short`: nível 6, a pergunta dos bytes de 1 KiB aceita também `1 024`, `1 024 bytes` e `1.024`; nível 13, a pergunta do NAT aceita também `tradução de endereços de rede` e `tradução de endereços`.
- 10.3, factos: nível 9, onde se manda ver o processo com mais CPU no macOS o comando é `top -o cpu` (o `top` do macOS ordena por pid; **[v6]** a missão de confirmação saiu do nível 9 e a regra passa a valer para o `reference`, ver o bloco v6); nível 11, o cartão do `df -h` diz que no macOS as unidades aparecem como `Gi`, `Mi`; nível 12, sai a frase sobre a venda do Teams à parte; nível 15, o enunciado diz como ler o resultado da cifra do disco em cada sistema (contém `crypto_LUKS`).

## Alterações da terceira ronda de correções (v6)

Este bloco é normativo e, onde contrariar texto mais antigo (incluindo o bloco v5), vale este. As linhas antigas que contraria foram marcadas com **[v6]**. A ronda aplica três decisões do utilizador e mais nada; os outros pendentes de `docs/pendentes-fase2.md` continuam abertos.

**Secção 4, runner: execução que se pode cancelar.**

```python
STATUSES = ("passed", "failed", "timeout", "error", "cancelled")

def run_checks(path: Path, exercise: Exercise, python: str | None = None,
               cancel: threading.Event | None = None) -> RunReport
```

- `cancel=None` (ou omitido): tudo como antes.
- `ValueError` para um exercício que não é `code` continua a vir primeiro, com ou sem `cancel`.
- Evento já posto quando a função é chamada (`cancel.is_set()`): devolve logo `status "cancelled"`, `results == ()` e `message` não vazia (no máximo 1000 caracteres), sem lançar o processo filho. O código do jogador não chega a correr.
- Evento posto durante a execução (de outra thread): o processo filho é terminado à força (`kill`, por isso vale mesmo que o código do jogador ignore `SIGTERM`) e `run_checks` regressa em menos de 2 segundos depois de o evento ser posto, qualquer que seja o `timeout` do exercício. O resultado é `status "cancelled"`, `results == ()`, `message` não vazia. Quando a função regressa, o processo filho já não existe.
- Nos dois casos valem as garantias de sempre: a pasta temporária é apagada, o ficheiro do jogador não é modificado, nenhuma exceção sai.
- Sem cancelamento, o tempo limite continua a valer como antes (`status "timeout"`, regresso em menos de `timeout + 3` segundos). Um evento que nunca é posto não muda nenhum resultado nem atrasa a execução de forma que se note (um `code` simples continua a regressar logo que os checks acabam).
- Se os checks acabarem antes de o cancelamento ser notado, pode sair o resultado normal em vez de `"cancelled"` (corrida; não testar).
- `RunReport.passed` é `False` para `"cancelled"`. `read_report` não muda e nunca devolve `"cancelled"`.
- Para esperar pelo processo com um limite, o runner pode usar `threading` e `time.monotonic` (não é o relógio de parede; as regras de arquitetura da secção 0 não mudam e continuam a proibir `time.time`).
- Continua fora do âmbito terminar processos que o código do jogador lance.

**Secção 9.2, mapa: as setas param nos níveis bloqueados.**

- `down` passa o realce para a linha de nível seguinte da lista, esteja o nível bloqueado ou não; `up` para a linha de nível anterior. Os cabeçalhos de mundo e de zona são sempre saltados e nunca ficam realçados. No último nível `down` não faz nada e no primeiro `up` não faz nada (o realce não dá a volta).
- Exemplo: estado novo, 15 níveis, realce no nível 1. `down` realça o nível 2 (bloqueado); mais três `down` realçam o nível 5 (bloqueado); o `down` seguinte realça o nível 6 (salta o cabeçalho `zone-2`). `up` a partir do nível 6 volta ao nível 5.
- `enter` com o realce num nível bloqueado: como no bloco v5. Não abre nada, nada é registado, e o resumo passa a conter `Bloqueado` e o número do primeiro nível ainda não passado. O aviso desaparece quando o realce muda (com as setas ou de outro modo). Assim o aviso alcança-se só com o teclado: setas até ao nível, `enter`.
- Um nível bloqueado nunca abre: nem com `enter`, nem com o rato.
- A superfície de teste da secção 9.2 não muda: a opção de um nível bloqueado continua desativada (`option.disabled == True`) e a de um nível disponível não. O realce inicial também não muda (primeiro nível disponível e ainda não concluído).
- O aviso de sessão a meio (`pending_level`) não muda: passar o realce para outro nível, bloqueado ou não, põe `pending_level = None`.
- A lista desloca-se para a linha realçada ficar no ecrã (aspeto; não testado). As outras teclas de movimento (`home`, `end`, `pageup`, `pagedown`) são livres e não são testadas.

**Secção 9.4, `f5` num exercício `code`: sair termina o processo do jogador.**

- Cada `f5` que corre os testes cria um `threading.Event` novo e chama `runner.run_checks(path, exercise, cancel=evento)`, com `cancel` passado por nome (os substitutos de `runner.run_checks` usados nos testes têm de aceitar esse argumento).
- O evento dessa execução é posto (`evento.set()`) logo que o ecrã deixa de esperar por ela: com `escape`, com `f8` nesse exercício, e quando o ecrã é desmontado por qualquer outra razão, incluindo sair do jogo com testes a correr (`ctrl+q`, `app.exit()`).
- Enquanto o jogador continua no exercício à espera do resultado, o evento não é posto; uma execução que acaba por si nunca é cancelada.
- O resultado de uma execução cancelada é deitado fora, como já era o de uma execução abandonada: nada é registado, `last_report` não muda, nada é mostrado e nada rebenta. Um relatório com `status "cancelled"` nunca aparece ao jogador.
- Consequência medida com o runner verdadeiro: com um ficheiro do jogador que nunca termina e um exercício com `timeout` de 30 segundos ou mais, depois de `f5` e `escape` o worker acaba em menos de 3 segundos (`await app.workers.wait_for_complete()` regressa dentro desse tempo); e sair do jogo com os testes a correr não deixa o terminal preso até ao tempo limite: a aplicação termina e o worker acaba em menos de 3 segundos.
- O `WorldBossScreen` não corre código do jogador e não muda.

**Secção 10, ritmo dos níveis 7 e 13.** A disposição de 15 níveis, os tipos, os ids e o XP não mudam; nenhum nível é partido.

- Nível 7 (Hexadecimal): fica com um só `code`, o `is_hex_text` (regras do bloco v5, sem alterações), e com 4 a 6 exercícios ao todo. O `byte_to_hex` sai, e com ele o que no nível 7 só servia para o ensinar (a linha do `reference` sobre `//`, `%` e `format`). A regra da secção 10.3 sobre o nível 7 (regra posicional e o `short` com um número binário de 8 bits) mantém-se.
- Nível 9: recebe o `byte_to_hex`, com a mesma função, o mesmo contrato e os mesmos checks obrigatórios (secção 10.2 e bloco v5: argumentos 0, 10, 16, 171, 255, 222, 156, 71, 35, 86, 129 e 104, com os valores esperados de sempre), pelo menos 2 pistas, nenhuma com a solução. É o último exercício do nível.
- Nível 9, práticos: fica com exatamente 2 exercícios práticos, a missão com `patterns` que já tinha (o comando `platform`) e o `code` `byte_to_hex`. A missão de confirmação (ver o processo com mais CPU) sai, para cumprir o máximo de 2 práticos por lição; o convite para abrir a lista de processos pode ficar como frase num cartão ou numa explicação (não testado). O nível 9 fica com 5 a 8 exercícios.
- Nível 9, cartões: ganha um cartão (fica com 3, no máximo 4) que ensina o que o `byte_to_hex` pede e que nenhum cartão anterior ensina: a divisão inteira `//`, o resto `%` e a indexação de um texto (por exemplo `"abc"[1]`), aplicados a um byte (quantas vezes cabe 16 e o que sobra). Esse cartão contém `//`, `%` e `16`, liga o tema ao diagnóstico de forma factualmente correta (por exemplo: os comandos de diagnóstico mostram valores em hexadecimal, como o MAC address da placa de rede) e cumpre as regras gerais (130 palavras, um conceito). O hexadecimal em si continua a ser ensinado no nível 7; o cartão novo pode recordá-lo numa frase.
- Nível 9, `reference`: contém `//` e `%` (a linha de Python que saiu do nível 7) e continua a conter `top -o cpu`. A regra v5 sobre o `top -o cpu` passa a ser: em qualquer texto do nível 9 que mande ordenar os processos por CPU no macOS, o comando é `top -o cpu`; o `reference` di-lo.
- O título do nível 9 não muda (máximo 55 caracteres) e o `roadmap` também não.
- Ficheiros de solução: `m01-n007-ex07.py` é apagado; o `byte_to_hex` passa a ter o ficheiro `m01-n009-exNN.py` com a sua posição nova (regra geral da secção 10.1).
- Ordem pedagógica: cada exercício vem depois do cartão que o ensina. O boss 5 continua sem hexadecimal; o boss 10 continua depois do nível 7, onde o hexadecimal é ensinado, e o seu `normalise_mac` não depende do `byte_to_hex`. Os textos de outros níveis que dizem onde cada coisa aparece continuam certos e só mudam se referirem o `byte_to_hex` ou `//` e `%` no nível 7.
- Nível 13, `is_valid_ipv4`: o enunciado é encurtado. Tem no máximo 120 palavras (`len(prompt.split())`) e no máximo 4 exemplos de chamada: o texto `is_valid_ipv4(` aparece no máximo 5 vezes (a apresentação da função e até 4 exemplos). Continua a dizer a regra completa (quatro partes separadas por pontos, cada parte só com algarismos e pelo menos um, valor entre 0 e 255), que para texto inválido a função devolve `False` sem lançar exceções, e que os testes não usam algarismos de outros alfabetos (contém `ASCII`). Os checks, as pistas e a explicação não mudam: os casos que saem do enunciado continuam nos checks, e o relatório do `f5` mostra a chamada de cada um que falhe.
- Estado guardado: não há migração. Um nível já concluído continua concluído. Uma sessão a meio dos níveis 7 ou 9 gravada com a disposição anterior é tratada pelas regras que já existem (índices fora do nível invalidam a sessão). O ficheiro que o jogador escreveu para o `byte_to_hex` no nível 7 fica na pasta do nível 7, sem ser apagado; o nível 9 cria um ficheiro novo.

**Revisão da ronda 1 (v6, marcada com [v6r]).** Estas linhas fazem parte do bloco v6 e, onde o completam ou contrariam, vale o que aqui está.

- **[v6r]** Secção 4, ordem das verificações em `run_checks`: primeiro o `ValueError` do exercício que não é `code`; logo a seguir o evento já posto, antes de qualquer outra coisa. Um ficheiro do jogador que não existe, com o evento já posto, dá `"cancelled"` e não `"error"`.
- **[v6r]** Secção 9.2, realce visível num nível bloqueado. O realce num nível bloqueado tem de se ver no ecrã: a linha realçada de um nível bloqueado desenha-se de forma diferente das linhas dos outros níveis bloqueados, e volta ao aspeto delas quando o realce sai de lá. Superfície de teste: seja `levels` o `OptionList` `#levels` e `i` o índice de uma opção que está no ecrã (cada opção ocupa uma linha); a linha desenhada é `levels.render_line(i - levels.scroll_offset.y)` e a sua cor de fundo é o conjunto dos `segment.style.bgcolor` dos segmentos com estilo. Regras: (a) com o realce num nível bloqueado, a cor de fundo dessa linha é diferente da cor de fundo da linha de outro nível bloqueado sem realce; (b) depois de o realce passar para outra linha, a linha que o tinha fica com a mesma cor de fundo das outras linhas bloqueadas sem realce; (c) o texto da linha não muda com o realce (continua a ser a linha do nível, com o símbolo `–`) e `option.disabled` continua `True`; (d) os cabeçalhos nunca ficam realçados nem mudam de aspeto. A cor concreta é livre (pode ser a do realce normal ou uma variante mais apagada). Vale a 80x24 e a 100x40, no mundo sintético e no verdadeiro.
- **[v6r]** Secção 9.2, rato: um clique na linha de um nível bloqueado não abre nenhum ecrã e não regista nada (`app.screen` continua a ser o `MapScreen`, `state["levels"]` não muda). Se o clique muda ou não o realce é livre.
- **[v6r]** Secção 9.4, o que conta como "o worker acaba": a própria chamada a `runner.run_checks` regressa em menos de 3 segundos depois de `escape`, de `f8`, de `ctrl+q` ou de `app.exit()`; não basta `app.workers.wait_for_complete()` regressar (o Textual dá o worker por cancelado mesmo com a thread ainda a correr).
- **[v6r]** Secção 9.4, `last_report` depois de `f8` com testes a correr: valem as regras que já existiam para o `f8` (secção 9.4); a única regra nova é que o relatório `"cancelled"` nunca chega a `last_report` nem ao ecrã.
- **[v6r]** Secção 10, nível 9, enunciado do `byte_to_hex`: é autónomo, porque uma lição retomada salta os cartões e não há tecla para os reler. Contém `//` e `%` com um exemplo de cada (por exemplo `171 // 16 dá 10` e `171 % 16 dá 11`) e um exemplo de indexação de um texto (contém `[`), e não remete para os cartões (não contém a palavra `cartão`). Continua a não conter a solução (não contém `def byte_to_hex`, `format(` nem uma chamada à função `hex(` do Python; o `hex(` que faz parte do próprio nome, como em `byte_to_hex(10)`, não conta: só conta um `hex(` que não venha logo a seguir a uma letra, um algarismo ou `_`). Os checks, o contrato e a posição não mudam.
- **[v6r]** Secção 10, nível 9, não testado: no `reference`, a linha de Python fica no fim, depois das linhas dos comandos de diagnóstico; o nome do check do 222 escreve os dígitos entre aspas (`Os dígitos "d" e "e"`), para o `e` não se confundir com a conjunção; o convite para abrir a lista de processos diz o comando de cada sistema e liga-o à baseline.
- **[v6r]** Secção 10, nível 13, enunciado do `is_valid_ipv4`: volta a dizer que as partes com zeros à esquerda não são testadas (contém `zeros à esquerda`), porque a regra do enunciado, lida à letra, aceita `"01.2.3.4"` e programas rigorosos recusam-no. Os limites de 120 palavras e de 5 ocorrências de `is_valid_ipv4(` mantêm-se, e a regra completa também (o enunciado contém `quatro`).
- **[v6r]** Continuam fora desta ronda, por decisão de âmbito (ficam em `docs/pendentes-fase2.md`): os checks e as pistas do `is_hex_text` do nível 7, os checks em falta do `is_valid_ipv4`, o CGNAT e o DHCP no nível 13, e as teclas `home`, `end`, `pageup` e `pagedown` do mapa.

## Experiência da consola de SOC (v7)

**[v7]**

Este bloco é normativo e, onde contrariar texto mais antigo (incluindo os blocos v4, v5 e v6 e as secções 0 a 11), vale este. Aplica a direção de `docs/design-consola-soc.md` a uma fatia vertical: os níveis 1 e 2 e o boss de zona do nível 5 passam a um formato novo (`case`); o nível 3 e todos os outros ficam no formato de sempre (`classic`), sem alterações de conteúdo, e servem de controlo. O que este bloco não diz não muda. As subsecções chamam-se V7.1 a V7.17 (a V7.17 tem as correções da revisão da ronda 1 e prevalece sobre as outras).

### V7.1 Âmbito, princípios e regras revogadas

- Não mudam: as regras de pontuação (70% à primeira, segunda estrela aos 90%), o XP, o loot, o ritmo semanal, o `schema_version` (continua 3) e o formato de `state["session"]`. Não há recompensas aleatórias, vidas, temporizadores, sequências diárias nem notificações (REC-04).
- Não há migração de estado: os ids dos níveis não mudam e um nível concluído continua concluído. Uma sessão a meio dos níveis 1, 2 ou 5 gravada com a disposição anterior é tratada pelas regras que já existem (índices fora do nível invalidam a sessão; os outros são retomados como estão). O palpite de abertura, a sequência de acertos e as respostas às três perguntas não são guardados no estado.
- Regras revogadas: "os níveis 1 e 2 não mudam em nada" (secção 10.1 e tabela da secção 10); "sem narrativa" (secção 0); num nível `case`, LIC-01 ("a lição começa com cartões") é substituído por V7.10 (os cartões passam a referência); `EXERCISE_TYPES` ganha `"shell"`; num nível `case`, as ligações (LIC-06) saem do ecrã de resultado e passam para o ecrã de referência (continuam no inventário).
- Ficção, na segunda pessoa e sem cenas nem diálogos: o jogador é o estagiário novo de uma pequena empresa de segurança; cada lição `case` é um pedido (ticket) e o boss é uma auditoria.
- Dependências entre módulos (substitui a lista da secção 0 só nestes pontos): módulos novos `art` (importa só `model`) e `events` (não importa nada do jogo); `content` passa a poder importar `model` e `art`. `art` e `events` entram nas regras de arquitetura testadas (não importam `textual` nem `rich`, não leem o relógio). `events.append` e `events.read` fazem I/O; `art` não faz nenhum.
- Ficheiros novos: `cyberjogo/art.py`, `cyberjogo/events.py`, `cyberjogo/ui/theme.py`, `cyberjogo/ui/case.py`, `cyberjogo/ui/glyphs.py`.
- Contagem de palavras em todo este bloco: `content.word_count(text) == len(text.split())`.

### V7.2 `model.py`

Tudo o que existe mantém-se; os campos novos ficam no fim de cada dataclass, por esta ordem, todos com valor por omissão.

```python
EXERCISE_TYPES = ("choice", "truefalse", "short", "order", "code", "mission", "shell")
LEVEL_FORMATS = ("classic", "case")
DIAGRAM_KINDS = ("boxes", "chain", "bars")
SHELL_EXPECTS = ("command", "answer")

@dataclass(frozen=True)
class Diagram:
    kind: str                        # um de DIAGRAM_KINDS
    labels: tuple[str, ...]
    notes: tuple[str, ...] = ()      # boxes e bars: um texto por label (ou vazio)
    values: tuple[int, ...] = ()     # bars: um inteiro por label
    arrows: bool = True              # boxes: setas entre caixas seguidas
    caption: str = ""

@dataclass(frozen=True)
class Command:                       # uma linha do terminal simulado
    input: str
    output: str = ""

@dataclass(frozen=True)
class Guess:                         # palpite de abertura, não conta para a nota
    prompt: str
    options: tuple[str, ...]
    consequences: tuple[str, ...]    # uma por opção
    teach: str
    diagram: Diagram | None = None
```

- `Exercise`, a seguir a `confirm`: `teach: str = ""`, `diagram: Diagram | None = None`, `evidence: str = ""`, `host: str = ""`, `commands: tuple[Command, ...] = ()`, `expect: str = ""`, `result: str = ""`. O tipo `shell` usa também `answers` e `patterns`.
- `Boss`, a seguir a `flag`: `emblem: tuple[str, ...] = ()`.
- `Level`, a seguir a `boss`: `format: str = "classic"`, `ticket: int = 0`, `hook: str = ""`, `minutes: int = 0`, `teaser: str = ""`, `guess: Guess | None = None`.

Num nível `case`, `level.exercises` continua a ser a lista dos exercícios que contam para a nota, pela ordem do ficheiro, e `level.cards` são os cartões de referência. Os índices de `queue`, `missed`, `workspace.code_file` e dos ficheiros de solução (secção 2.4) são posições em `level.exercises`, como sempre.

### V7.3 Formato do conteúdo e `content.py`

Um nível declara o formato com o campo de topo `format`: `"classic"` (valor por omissão quando falta) ou `"case"`. Qualquer outro valor é `ContentError`. Um `world_boss` não pode ser `case`.

`minutes` (inteiro de 1 a 60, duração estimada) é opcional em qualquer formato; ausente fica 0.

Num nível `classic`, a presença de `ticket`, `hook`, `teaser` ou `guess` no nível, de `teach`, `diagram` ou `evidence` num exercício, de `emblem` no `boss`, ou de um exercício `shell`, é `ContentError`. Tudo o resto num nível `classic` é validado exatamente como antes.

Exemplo de um nível `case` (os campos de sempre mantêm-se: `id`, `world`, `number`, `title`, `kind`, `roadmap`, `reference` nas lições, `[[links]]`, `[[cards]]`, `[boss]`):

```toml
format = "case"
ticket = 1
hook = "A polícia apreendeu o portátil de um suspeito. Está ligado e desbloqueado, em cima da mesa. O agente no local telefona e pergunta o que deve fazer."
minutes = 8
teaser = "Uma linha sobre este pedido, mostrada no resultado do nível anterior."

[guess]
prompt = "O agente pergunta: desligo-o para o levar?"
options = ["Sim, desliga já", "Não, primeiro copia-se a memória"]
consequences = ["Ao desligar, o que estava em memória perde-se.", "Certo instinto: a memória só existe com o computador ligado."]
teach = "A RAM é volátil: perde o conteúdo sem energia. O disco é persistente."
[guess.diagram]
kind = "boxes"
labels = ["RAM", "Disco"]
notes = ["volátil", "persistente"]
arrows = false

[[exercises]]
type = "order"
prompt = "Põe por ordem os passos do arranque."
items = ["...", "..."]
explanation = "O firmware corre primeiro."
teach = "Quem controla o firmware controla tudo o que arranca depois."
[exercises.diagram]
kind = "chain"
labels = ["Botão de ligar", "Firmware", "Bootloader", "Sistema operativo"]

[[exercises]]
type = "shell"
prompt = "Que rede não tem cifra? Escreve o nome (SSID)."
host = "analista@soc:~$"
expect = "answer"
answers = ["CafeLivre"]
[[exercises.commands]]
input = "nmcli -f SSID,SECURITY device wifi list"
output = """
SSID       SECURITY
Escritorio WPA2
CafeLivre  --
"""
```

Regras de um nível `case` (cada violação é um `ContentError` cuja mensagem contém o caminho do ficheiro e o nome do campo entre plicas, por exemplo `'hook'`; nos limites de palavras contém também o número encontrado e o limite). Como `--validar` chama `load_levels`, é `--validar` que as faz cumprir.

| Campo | Regra |
| --- | --- |
| `ticket` | obrigatório, inteiro maior ou igual a 1; não se repete entre níveis `case` |
| `hook` | obrigatório, 20 a 30 palavras |
| `minutes` | obrigatório num nível `case` |
| `teaser` | opcional, no máximo 20 palavras |
| `[guess]` | obrigatório (lições e boss de zona) |
| `guess.prompt` | 1 a 30 palavras; `hook` e `guess.prompt` juntos têm no máximo 45 palavras |
| `guess.options` | 2 a 4 textos não vazios |
| `guess.consequences` | tantos textos como opções; cada um com 1 a 25 palavras |
| `guess.teach` | 1 a 45 palavras; para cada opção, consequência mais `teach` têm no máximo 45 palavras |
| `guess.diagram` | opcional (tabela de diagrama, abaixo) |
| exercício `teach` | opcional; `explanation` e `teach` juntos têm no máximo 45 palavras |
| exercício `explanation` | obrigatório e não vazio nos níveis `case` |
| exercício `diagram` | opcional; é mostrado depois da decisão |
| exercício `evidence` | opcional; texto monoespaçado mostrado antes da decisão; no máximo 12 linhas de no máximo 72 caracteres; não conta para os limites de palavras; não é permitido num `shell` |
| `prompt` | no máximo 40 palavras em `choice`, `truefalse`, `short`, `order` e `shell`; 90 em `mission`; 150 em `code` |
| `choice` | no máximo 4 opções |
| `boss.emblem` | obrigatório num `zone_boss` `case` (regras em V7.5) |
| `zone_boss` `case` | tem exatamente um exercício `code`, e é o último |

Constantes públicas em `content`: `HOOK_MIN_WORDS = 20`, `HOOK_MAX_WORDS = 30`, `TEACH_MAX_WORDS = 45`, `CASE_PROMPT_MAX_WORDS = 40`.

Tabela de diagrama (`[guess.diagram]` ou `[exercises.diagram]`):

- `kind`: um de `DIAGRAM_KINDS`. `labels`: 2 a 6 textos não vazios. `caption`: opcional.
- `boxes`: `notes` opcional (se existir, tantos textos como `labels`; podem ser vazios); `arrows` opcional (booleano, por omissão `true`). No máximo 4 caixas.
- `chain`: só `labels` (e `caption`).
- `bars`: `values` obrigatório, tantos inteiros de 1 a 1000 como `labels`; `notes` opcional como em `boxes`.
- Campos que não pertencem ao `kind` (por exemplo `values` num `chain`) são `ContentError`.
- Nenhum texto de um diagrama tem mudanças de linha, tabulações, caracteres de largura dupla (`unicodedata.east_asian_width` igual a `W` ou `F`) nem caracteres combinatórios.
- O diagrama tem de caber: `content` chama `art.diagram_lines(diagram)` e transforma o `ValueError` em `ContentError`.

Exercício `shell` (só em níveis `case`):

- `prompt` (o que se pede), `explanation`, e opcionalmente `teach` e `diagram`.
- `host`: opcional; uma linha de 1 a 24 caracteres; por omissão `analista@soc:~$`.
- `[[exercises.commands]]`: 1 a 4 tabelas com `input` (texto não vazio, uma linha) e `output` (texto, pode faltar ou ser vazio). É o guião que aparece já corrido. Cada linha mostrada (`host`, espaço, `input`; e cada linha de `output`) tem no máximo 72 caracteres; ao todo no máximo 14 linhas.
- `expect`: `"command"` (o jogador escreve o comando seguinte) ou `"answer"` (responde a uma pergunta sobre a saída).
- `answers`: obrigatório, pelo menos 1 texto; o primeiro é o que o jogo mostra como resposta certa.
- `patterns`: opcional, expressões regulares válidas (mesma validação das missões).
- `result`: opcional; saída mostrada depois de uma resposta certa (mesmos limites de largura; no máximo 8 linhas).
- Não tem `hints`, `target` nem `confirm`, e não é um exercício prático (não conta para o máximo de 2 práticos; não tem ficheiro de solução).

API: `parse_exercise(data, where, case=False)` e `parse_level(data, where)` (assinatura igual; lê `format`). `word_count(text) -> int`. `load_levels` verifica também que os `ticket` não se repetem.

### V7.4 `grading.py`

- `grade(exercise, answer)` para `shell`: `answer` é o texto escrito. Certo se `normalise(answer)` for igual a `normalise(a)` para algum `a` de `answers`; ou se houver `patterns` e todos forem encontrados (`re.search` com `re.IGNORECASE`) em `" ".join(answer.split())`. Texto vazio ou só com espaços, ou um valor que não é texto: errado.
- `correct_answer_text(exercise)` para `shell`: `answers[0]`.
- O resto não muda.

### V7.5 `cyberjogo/art.py`: diagramas e arte gerados por código

Funções puras que devolvem linhas de texto. Nenhum agente de conteúdo desenha molduras à mão: o TOML descreve, o código desenha. Cada carácter usado ocupa uma coluna.

```python
MAX_WIDTH = 72
BAR_WIDTH = 24

def boxes_lines(labels, notes=(), arrows=True) -> tuple[str, ...]
def chain_lines(labels) -> tuple[str, ...]
def bars_lines(labels, values, notes=()) -> tuple[str, ...]
def diagram_lines(diagram: Diagram) -> tuple[str, ...]
def progress_bar(done: int, total: int, width: int) -> str
def track_line(misses: int, limit: int) -> str
def emblem_lines(rows) -> tuple[str, ...]
def glyph_sample() -> tuple[str, ...]
```

`boxes_lines`. Caixas lado a lado. A largura interior de cada caixa é `max(len(label), len(note)) + 2`. Linhas: topo `┌` + `─` vezes a largura + `┐`; linha do label `│` + `label.center(largura)` + `│`; com `notes` (pelo menos um não vazio), uma linha igual com `note.center(largura)`; fundo `└…┘`. Entre caixas seguidas há sempre 5 colunas: na linha do label ` ──▶ ` se `arrows`, e 5 espaços nas outras linhas (e na do label sem `arrows`). Todas as linhas têm o mesmo comprimento. Exemplo exato de `boxes_lines(("RAM", "Disco"))`:

```text
┌─────┐     ┌───────┐
│ RAM │ ──▶ │ Disco │
└─────┘     └───────┘
```

Alinhamento (testado para vários tamanhos de texto, com e sem `notes`): em cada coluna onde o topo tem `┌` o fundo tem `└` e as linhas do meio têm `│`; o mesmo para `┐`, `┘` e `│`.

`chain_lines`. Cadeia vertical, `2n - 1` linhas: a linha de cada passo é `f"{n:>2} ● {label}"` (n a contar de 1) e entre dois passos há a linha `"   ▼"`. O `●` e o `▼` ficam todos na coluna de índice 3. Sem espaços no fim das linhas.

`bars_lines`. Uma linha por label: o label alinhado à esquerda na largura do maior, dois espaços, a barra, e, se houver nota não vazia, a barra preenchida com espaços até `BAR_WIDTH`, dois espaços e a nota. A barra tem `max(1, round(value * BAR_WIDTH / max(values)))` caracteres `█`. Todas as barras começam na mesma coluna; o maior valor dá uma barra de `BAR_WIDTH`. Sem espaços no fim das linhas.

`diagram_lines`. Escolhe a função pelo `kind`, com os campos do `Diagram`, e acrescenta `caption` como última linha quando não é vazio. Levanta `ValueError` se alguma linha tiver mais de `MAX_WIDTH` caracteres, se o `kind` for desconhecido ou se as contagens de `notes` ou `values` não baterem com `labels`.

`progress_bar`. `width` caracteres: `width * done // total` vezes `█` e o resto `░`. `ValueError` se `total < 1`, `width < 1` ou `done` fora de `0..total`. Só fica cheia com `done == total`.

`track_line`. Pista do intruso num boss: `limit + 2` casas ligadas por `─` (comprimento `2 * (limit + 2) - 1`). Seja `p = min(misses, limit + 1)`. As casas de índice 0 a `limit` são `×` se o índice for menor que `p`, `▲` se for igual a `p`, `·` se for maior; a última casa é `◆` (o alvo), ou `▲` quando `p == limit + 1`. Exemplos com `limit = 3`: `track_line(0, 3) == "▲─·─·─·─◆"`, `track_line(2, 3) == "×─×─▲─·─◆"`, `track_line(4, 3) == "×─×─×─×─▲"`, e `track_line(9, 3)` é igual a `track_line(4, 3)`. `ValueError` se `misses < 0` ou `limit < 0`.

`emblem_lines`. `rows` é uma sequência de textos só com `#` e `.`, todos com o mesmo comprimento (1 a 16), em número par (2 a 8). Cada par de linhas dá uma linha de texto com meios blocos: (`#`, `#`) dá `█`, (`#`, `.`) dá `▀`, (`.`, `#`) dá `▄`, (`.`, `.`) dá um espaço. As linhas ficam com o comprimento original (os espaços do fim mantêm-se). `ValueError` se `rows` não cumprir estas regras; `content` usa esta função para validar `boss.emblem` e transforma o `ValueError` em `ContentError`.

`glyph_sample`. Linhas para o ecrã de teste de caracteres. Contém pelo menos uma vez cada um destes caracteres: `┌ ─ ┐ │ └ ┘ ╭ ╮ ╰ ╯ █ ▓ ▒ ░ ▀ ▄ ▌ ▐ ▶ ▼ ● ◉ ○ ◆ ◇ ▲ × · ✔ ✘ ★ ☆`, e inclui, tal como as funções os devolvem, um exemplo de `boxes_lines`, de `chain_lines`, de `bars_lines`, de `progress_bar`, de `track_line` e de `emblem_lines`. Nenhuma linha passa de `MAX_WIDTH`.

### V7.6 `cyberjogo/events.py` e `workspace.events_file`: registo de eventos

Um ficheiro local, só de acrescentar, ao lado do ficheiro de estado: `workspace.events_file(state_path) == state_path.parent / "eventos.jsonl"`. Uma linha JSON por evento. Nada sai da máquina e o registo não tem dados pessoais: não guarda respostas escritas, texto colado, caminhos nem nomes. O jogo nunca lê o registo para decidir nada (só o comando de resumo o lê).

```python
KINDS = ("app_start", "level_start", "screen", "decision", "level_end", "level_leave", "survey")
FIELDS = ("format", "resumed", "name", "index", "type", "correct", "scored", "skipped",
          "option", "passed", "score", "first_try", "total", "question", "value")
SURVEY_QUESTIONS = (("continuar", "Queria continuar?"), ("esforco", "Esforço?"), ("aprendi", "Aprendi algo?"))
IDLE_CAP_SECONDS = 300
CONTINUE_SECONDS = 30

def make_event(now: datetime, kind: str, level_id: str | None = None, **fields) -> dict
def append(path: Path, event: dict) -> None
def read(path: Path) -> list[dict]
def summarise(events: list[dict]) -> list[dict]
def format_summary(rows: list[dict], titles: dict | None = None) -> str
```

- `make_event` devolve `{"ts": now.isoformat(timespec="milliseconds"), "kind": kind, "level": level_id, **fields}`. `ValueError` se `kind` não estiver em `KINDS`, se algum nome de campo não estiver em `FIELDS`, ou se algum valor não for `None`, `bool`, `int`, `float` ou um texto de 1 a 20 caracteres só com letras minúsculas ASCII, algarismos e `_` (é isto que impede texto livre de entrar no registo).
- `append` abre o ficheiro em modo de acrescentar e escreve uma linha (`json.dumps(event, ensure_ascii=False, sort_keys=True)` e `"\n"`), em UTF-8. Cria o ficheiro se não existir, mas não cria a pasta (o arranque do jogo já a criou; os testes antigos não ganham pastas novas). Nunca reescreve nem trunca o que lá está. Um `OSError` (incluindo a pasta em falta) sai para quem chamou.
- `read` devolve os eventos pela ordem do ficheiro. Ficheiro inexistente ou ilegível: `[]`. Ignora as linhas que não sejam um objeto JSON com `ts` (texto aceite por `datetime.fromisoformat`) e `kind` (texto).

Quando cada evento é escrito (pelos ecrãs, através de `GameApp.record_event`, V7.8):

| `kind` | Quando | Campos |
| --- | --- | --- |
| `app_start` | a aplicação arranca | nenhum; `level` é `None` |
| `level_start` | abre-se um `LessonScreen` ou `CaseScreen` | `format`, `resumed` |
| `screen` | o ecrã mostra uma coisa nova | `name`: `card`, `guess`, `question`, `feedback`, `survey`, `result` ou `reference`; `index`: posição do cartão, do exercício ou da pergunta final (ausente em `guess`, `result` e `reference`) |
| `decision` | o jogador decide: palpite, resposta, exercício prático resolvido ou saltado | `index` (posição do exercício; -1 no palpite), `type` (tipo do exercício, ou `guess`), `scored` (`False` só no palpite), `correct` (`None` no palpite), `skipped`; no palpite também `option` |
| `level_end` | o resultado é registado (`rewards.record_*`) | `passed`, `score`, `first_try`, `total` |
| `level_leave` | `escape` antes de o nível terminar | nenhum |
| `survey` | uma das três perguntas finais é respondida | `question` (`continuar`, `esforco`, `aprendi`), `value` (1 a 5) |

Um `f5` que não passa, uma pista pedida ou o editor aberto não são decisões e não são registados. O boss de mundo não escreve eventos.

`summarise` (função pura). Definições:

- Uma tentativa de um nível começa num `level_start` e junta os eventos seguintes desse nível até ao próximo `level_start` (de qualquer nível), ao próximo `app_start`, ou ao fim do registo. O troço jogado de uma tentativa vai do `level_start` até ao primeiro `level_end` ou `level_leave` da tentativa (inclusive), ou até ao último evento da tentativa se não houver nenhum.
- A duração de um troço é a soma dos intervalos entre eventos seguidos do troço, cada um limitado a `IDLE_CAP_SECONDS` (um intervalo negativo conta 0).

Devolve uma linha (dicionário) por nível com pelo menos um `level_start`, pela ordem do primeiro `level_start`, com as chaves:

- `level`: o id. `format`: o do último `level_start`. `attempts`: número de tentativas.
- `seconds_to_first_decision`: na primeira tentativa com `resumed` falso que tenha uma `decision`, os segundos entre o `level_start` e essa primeira `decision` (sem limite); `None` se não houver.
- `decisions`: número de eventos `decision` nos troços jogados. `total_seconds`: soma das durações dos troços jogados.
- `decisions_per_minute`: `decisions / (total_seconds / 60)`; `None` se `total_seconds` for 0.
- `passed`: `True` se algum `level_end` tiver `passed` verdadeiro.
- `next_within_30s`: seja R o instante do primeiro evento `screen` com `name == "result"` que venha depois de um `level_end` com `passed` verdadeiro na mesma tentativa. `True` se o primeiro `level_start` do registo depois de R for de outro nível, não houver nenhum `app_start` entre os dois, e a diferença for no máximo `CONTINUE_SECONDS`; `False` se R existir e isso não acontecer; `None` se R não existir.
- `survey`: dicionário com a última resposta a cada pergunta respondida (pode ser vazio).

Os segundos são arredondados a 1 casa decimal e `decisions_per_minute` a 2.

`format_summary` devolve texto para o terminal, em português, com uma linha de cabeçalho e uma linha por nível: o id (e o título, se vier em `titles`), o formato, as tentativas, os segundos até à primeira decisão, as decisões por minuto, o tempo total, `sim`, `não` ou `-` para o nível seguinte em 30 segundos, e as três respostas (ou `-`). Um valor `None` aparece como `-`. Sem linhas, devolve uma frase que contém `Ainda não há`. Sem travessões.

### V7.7 `cli.py`

Argumentos novos (os de sempre mantêm-se):

- `--teste-glifos`: abre o ecrã de teste de caracteres (`cyberjogo.ui.glyphs.GlyphApp().run()`) e devolve 0. É verificado antes de tudo o resto: não lê o conteúdo nem o estado.
- `--resumo-registo`: carrega o conteúdo (erro de conteúdo: como sempre, código 2), lê `events.read(workspace.events_file(args.estado))`, imprime `events.format_summary(events.summarise(...), títulos por id)` e devolve 0. Não abre a interface, não importa o Textual, não cria nem altera nenhum ficheiro.
- `--sem-animacao`: arranca o jogo com `app.animations = False`.
- `--validar` não muda de saída; passa a fazer cumprir V7.3 porque `load_levels` o faz.

O jogo é construído como antes (`GameApp(levels, state, args.estado, warning)`), e as opções são postas como atributos antes de `run()`.

### V7.8 `GameApp` e `ui/theme.py`

Atributos e métodos novos de `GameApp` (a assinatura do construtor não muda):

- `events_path: Path`, igual a `workspace.events_file(state_path)`.
- `animations: bool`, por omissão `True`. `survey_enabled: bool`, por omissão `True`. Os testes antigos correm com os dois a `False` (ver V7.16).
- `record_event(kind, level_id=None, **fields) -> None`: `events.append(self.events_path, events.make_event(self.clock(), kind, level_id, **fields))`, chamados através do módulo. Um `OSError` é engolido (o registo nunca estraga o jogo nem mostra avisos). Ao arrancar (`on_mount`), a aplicação regista `app_start`.
- `screen_for(level) -> Screen`: `WorldBossScreen(level)` para `world_boss`; `CaseScreen(level)` quando `level.format == "case"`; `LessonScreen(level)` nos outros casos. O mapa abre os níveis por aqui.
- `open_next(level) -> bool`: se existir um nível a seguir a `level` em `self.levels` e estiver desbloqueado (`progress.is_unlocked`), troca o ecrã atual por `screen_for(seguinte)` (`switch_screen`) e devolve `True`; caso contrário não faz nada e devolve `False`.

`cyberjogo/ui/theme.py` (não importa outros módulos da interface):

```python
PALETTE = {"safe": "#......", "current": "#......", "threat": "#......", "frame": "#......", "text": "#......"}
LABELS = {"safe": "seguro", "current": "atual", "threat": "ameaça", "frame": "moldura", "text": "texto"}
def style(name: str, bold: bool = False) -> str   # estilo Rich para uma cor da paleta
```

- Exatamente estas 5 chaves, com 5 valores `#rrggbb` diferentes. Significado: `safe` é seguro ou feito; `current` é o que está em curso ou escolhido; `threat` é ameaça ou erro; `frame` são molduras e texto secundário; `text` é o texto normal. `style` levanta `KeyError` para um nome desconhecido.
- A casca nova só usa estas cores: `ui/case.py` e `ui/glyphs.py` não têm cores literais (nenhum `#rrggbb` e nenhuma das palavras `red`, `green`, `yellow`, `blue`, `magenta`, `cyan` dentro de um texto); obtêm-nas de `theme`. `ui/lesson.py` (formato antigo) fica como está.
- Painel com moldura e título: um widget com borda (`styles.border_top[0]` diferente de `""`, `"none"` e `"hidden"`) e `border_title` não vazio.

### V7.9 `MapScreen`

Toda a superfície das secções 9.2 e dos blocos v5 e v6 se mantém (`#summary`, `summary`, `#levels` com os mesmos ids, opções desativadas, cabeçalhos, realce, avisos, `pending_level`). Acrescenta-se:

- Caminho de nós. A linha de cada nível começa por um nó, seguido de um espaço e da linha de sempre: lição concluída `●`, lição disponível `◉`, lição bloqueada `○`; boss (de zona ou de mundo) concluído `◆`, por concluir `◇`. Os símbolos de estado de sempre (`★`, `✔`, `▶`, `–`), o número, o título e o tipo continuam na linha. A linha continua a caber em 76 colunas.
- Painel do pedido: `#ticket` (`Static`, com moldura e `border_title` não vazio), entre a lista e o rodapé, e o atributo `ticket: str` com o mesmo texto simples. Mostra o nível realçado e é atualizado sempre que o realce muda.
  - Nível `case`: contém `PEDIDO #NNN` (`ticket` com 3 algarismos), o tipo (Lição ou Boss), `cerca de N min` e o `hook`.
  - Nível `classic`: contém o número e o título do nível e o tipo; contém `cerca de N min` só se `minutes > 0`; nunca contém `PEDIDO`.
  - Nível bloqueado: contém também `Bloqueado`.
- `enter` abre `self.app.screen_for(level)`.
- A 80x24, com o resumo de um estado novo, `#ticket` e `#levels` estão os dois no ecrã, `#levels` mostra pelo menos 5 linhas e `#ticket` ocupa no máximo 7.

### V7.10 `LessonScreen` (formato `classic`): registo e perguntas finais

O ecrã do formato antigo não muda de aspeto nem de teclas. Ganha só a medição, igual à do formato novo, para os dois se poderem comparar:

- Regista os eventos de V7.6: `level_start` ao abrir (`format = level.format`, `resumed` conforme houve sessão retomada), `screen` ao mostrar cada cartão, pergunta, feedback e o resultado, `decision` em cada `resolve`, `level_end` no fim, `level_leave` no `escape` dado nas fases `"card"`, `"question"` ou `"feedback"`.
- Fase nova `"survey"`, só quando `self.app.survey_enabled` é verdadeiro. Acontece depois de o resultado ser registado e gravado (tudo o que `finish` já fazia: `rewards.record_*`, `sync_week`, `clear_session`, `save_state`, e `outcome` preenchido) e antes da fase `"done"`. Mostra, uma de cada vez, as três perguntas de `events.SURVEY_QUESTIONS`, com a escala `1 = nada, 5 = muito`.
  - Atributos: `survey_index: int` (0, 1 ou 2: a pergunta mostrada) e `survey_answers: dict` (pergunta para valor).
  - Teclas `1` a `5`: guarda a resposta em `survey_answers`, regista o evento `survey` e passa à pergunta seguinte; depois da terceira, fase `"done"` com o resultado de sempre.
  - `enter`: salta a pergunta mostrada sem registar nada. `escape`: volta ao mapa, como em qualquer fase (o resultado já está gravado).
  - O texto do ecrã contém a pergunta mostrada. Nada disto altera o estado guardado.
- Com `survey_enabled` falso, o fluxo é exatamente o de antes (do último feedback passa-se a `"done"`).
- Na fase `"done"`, `enter` continua a voltar ao mapa (o formato antigo não abre o nível seguinte).

### V7.11 `CaseScreen(level)` em `ui/case.py`: níveis `case`

`CaseScreen` é uma subclasse de `LessonScreen` e não importa `ui/app.py`. Herda, sem alterações de comportamento, tudo o que a secção 9.4 e os blocos v5 e v6 dizem dos exercícios `code` e `mission` (`f2`, `f4`, `f5`, `f8`, `#paste`, `#target`, `code_path`, `last_report`, `hints_shown`, `checks_running`, cancelamento, segundo salto), a gravação a meio (`save_session` em cada feedback de um exercício que conta), a retoma, o cálculo final (`score`, `rewards.record_*`, `outcome`), o registo de eventos e as perguntas finais de V7.10. Muda o seguinte.

Fases: `"guess"`, `"question"`, `"feedback"`, `"survey"`, `"done"`. Nunca passa por `"card"`.

Widgets novos (além dos herdados; `#options` nunca é mostrado):

- `#status` (`Static`, uma linha no topo): contém `PEDIDO #NNN`, a barra `art.progress_bar(progress_done, progress_total, 20)`, o texto `{progress_done}/{progress_total}`, `XP {state["xp"]}` e `Seguidas {streak}`. Na primeira pergunta de uma sessão retomada contém também `A retomar`.
- `#scroll` passa a ser um painel com moldura e `border_title` com o título do nível. Dentro dele, por esta ordem: `#title`, `#evidence`, `#body`, `#choices`, `#checks`, `#feedback`, `#art` (todos `Static`; cada um só é mostrado quando tem texto).
- `#encounter` (`Static`): só nos bosses (V7.12); numa lição tem `display == False`.

Atributos novos: `guess_choice: int | None`; `guess_done: bool`; `choice_marks: tuple[str, ...]`; `streak: int`; `progress_done: int`; `progress_total: int`.

- `progress_total == len(level.exercises) + 1`; `progress_done == (1 se guess_done) + len(level.exercises) - len(queue)`.
- `streak`: número de exercícios seguidos acertados à primeira nesta abertura do ecrã. Sobe 1 quando um exercício que não está em `missed` é acertado; volta a 0 num erro ou num salto; não muda quando se acerta um exercício que já estava em `missed`. Começa em 0 (também ao retomar), não é guardado e não dá recompensa nenhuma.

Abertura sem sessão a meio: fase `"guess"`. `#body` contém o `hook`, `#title` contém `guess.prompt`, `#choices` lista as opções do palpite pela ordem do ficheiro, numeradas a partir de 1. Uma tecla de `1` ao número de opções escolhe logo, sem `enter`: `guess_choice` fica com o índice, `guess_done = True`, fase `"feedback"`, `#feedback` contém a consequência dessa opção e `guess.teach`, `#art` contém as linhas de `art.diagram_lines(guess.diagram)` se houver diagrama, e `#choices` continua visível com a opção escolhida assinalada (`choice_marks[guess_choice] == "chosen"`, as outras `""`). O palpite não conta para a nota: `queue` e `missed` não mudam, nada é gravado no estado (nem sessão, nem ficheiro de progresso); só é registado o evento `decision`. `enter` passa à primeira pergunta.

Abertura com sessão a meio: como na secção 9.4 (fila e falhados da sessão, direto à fase `"question"`), com `guess_done = True`.

Perguntas `choice` e `truefalse`:

- `#title` contém o enunciado; `#evidence` contém `exercise.evidence` quando existe (painel com `border_title`); `#choices` tem uma linha por opção, com o número da tecla e o texto. No `choice` a ordem é baralhada com `self.app.rng` e `shown_options` tem o significado de sempre; no `truefalse` a ordem é Verdadeiro, Falso.
- Responde-se com um só toque: a tecla `k` (de `1` ao número de opções) responde com a opção da posição `k - 1`. No `truefalse`, `v` e `f` também respondem. Não há realce nem `enter` para responder; as setas e o `enter` não respondem. Teclas de números sem opção correspondente são ignoradas.
- Na mesma tecla, sem esperar por nenhuma animação: `resolve` como sempre (fila, `missed`, sessão gravada), fase `"feedback"`, e `#feedback` já contém `Certo` ou `Errado`, a `explanation` e o `teach`. `#art` contém as linhas do diagrama do exercício, se houver.
- As opções ficam no ecrã: `#choices` continua visível e contém o texto de todas. `choice_marks` tem uma entrada por posição: resposta certa, a posição escolhida fica `"right"`; resposta errada, a escolhida fica `"wrong"` e a da opção certa fica `"correct"`; as outras `""`. A linha da opção escolhida contém `✔` (certa) ou `✘` (errada); quando a escolhida está errada, a linha da opção certa contém `✔`. As cores vêm da paleta (`safe`, `threat`), mas a marca não depende só da cor.

Perguntas `short` e `order`: como no formato antigo (`#answer` e `enter`; o feedback de uma resposta errada mostra a resposta dada e a certa), mais o `teach` e o diagrama no feedback. Num `order` com diagrama `chain`, é o feedback que desenha a cadeia.

Perguntas `shell`:

- `#evidence` é o terminal simulado (painel com `border_title` que contém `simulado`): para cada comando do guião, a linha `{host} {input}` e a seguir as linhas de `output`; no fim, uma linha com o `host`. `#title` contém o enunciado.
- `#answer` recebe o texto; `enter` responde. Texto vazio: nada acontece. Corrige-se com `grading.grade`; uma tentativa só, como no `short`: certo ou errado, e o errado volta ao fim da fila e conta como falhado à primeira.
- Feedback: `Certo` ou `Errado`, a resposta certa (`answers[0]`) quando errou, `explanation` e `teach`. Quando acerta e há `result`, `#evidence` passa a conter também as linhas de `result`.
- `f2`, `f5` e `f8` não fazem nada num `shell`.

Exercícios `code`: além do que herda, `#checks` lista o nome de cada check, um por linha: antes de qualquer execução com `·`; enquanto `checks_running`, com `…`; depois de uma execução, `✔` nos que passaram e `✘` nos que falharam (num `timeout` ou `error` voltam a `·`). O relatório com a chamada, o esperado e o obtido continua em `#feedback`.

Referência: `f1` e `ctrl+r` (em qualquer foco, também com o cursor em `#answer` ou `#paste`) abrem `ReferenceScreen(level)` nas fases `"guess"`, `"question"` e `"feedback"`, quando o nível tem cartões ou `reference`. `ReferenceScreen` (em `ui/case.py`) tem o atributo `text: str` com o título e o texto de cada cartão, o `reference` e as ligações (`label` e `url`); `escape`, `f1` e `ctrl+r` fecham-no. Ao voltar, o `CaseScreen` está exatamente como estava (fase, fila, texto já escrito, testes a correr). Abrir a referência não conta como falha e regista um evento `screen` com `name = "reference"`.

Animação: `FLASH_SECONDS = 0.3` (constante de `ui/case.py`, nunca maior que 0.3). Com `self.app.animations` verdadeiro, a resposta pode fazer piscar a linha escolhida e a barra de progresso durante no máximo `FLASH_SECONDS`; é só estilo e nunca atrasa o texto: fase, `#feedback`, `choice_marks` e `#status` já estão certos quando a tecla acaba de ser tratada. Com `animations` falso não há temporizadores nem classes de animação. O comportamento testado é igual nos dois modos.

Resultado (fase `"done"`), curto: no máximo 10 linhas de `#body` num nível passado. Contém:

- `{first_try} de {total}` à primeira e a percentagem;
- lição passada: as estrelas (`stars_text`) e `+{xp} XP`; boss passado: `+{xp} XP` (com `60 + 20` quando inclui o bónus), `boss.flag` e `boss.tool`;
- `Semana: <feitos>/<objetivo>`; `outcome["rank_after"]` quando a patente subiu;
- loot novo numa linha (contém `cartão de consulta` quando o cartão é novo), sem o texto do cartão;
- nível passado e com nível seguinte: uma linha que começa por `A seguir:` com o `teaser` do nível seguinte, ou o título dele se não tiver `teaser`;
- nível não passado: `70%`, quantos faltaram e, no máximo, 3 enunciados falhados (primeira linha de cada); nunca contém `A seguir:`, nem a flag.
- Não lista as ligações nem o texto do cartão de consulta (estão na referência e no inventário).

Teclas no resultado: `enter` num nível passado chama `self.app.open_next(self.level)` e, se devolver `False`, volta ao mapa; num nível não passado volta ao mapa. `escape` volta sempre ao mapa. O `#hint` diz o que o `enter` vai fazer.

Tamanho: a 80x24, em cada pergunta dos níveis 1, 2 e 5 reais, a primeira linha de `#title` está visível quando a pergunta aparece, e depois de uma resposta `choice` ou `truefalse` a primeira linha de `#feedback` está visível (definição de "visível" da secção 9.4).

### V7.12 Boss de zona como confronto (`CaseScreen` com `kind == "zone_boss"`)

As regras são as de sempre: passa com 70% à primeira, sem temporizador, pode ser interrompido e retomado, mesmas recompensas (`rewards.record_zone_boss`). Um erro nunca termina a tentativa. Acrescenta-se estado visível:

- Atributos: `misses_allowed: int`, o maior número de falhas com que ainda se passa (`total - needed`, com `needed` o menor número de acertos à primeira que dá 70%; com 11 exercícios é 3); `findings: int`, o número de exercícios que já saíram da fila e não estão em `missed`.
- `#encounter` (painel com `border_title` igual ao título do nível, `display == True`) contém: as linhas de `art.emblem_lines(boss.emblem)`; `Achados {findings}/{total}` e `art.progress_bar(findings, total, 16)`; `art.track_line(len(missed), misses_allowed)`; `Erros {len(missed)}/{misses_allowed}`; e a flag tapada, `FLAG{` seguido de `▒` (um por carácter do interior) e `}`. É atualizado em cada resposta.
- Quando `len(missed) > misses_allowed`, `#encounter` contém `já não passa` (esta tentativa já não chega aos 70%; o jogador pode continuar a treinar ou sair). Antes disso não contém.
- Golpe final: enquanto a pergunta em curso é o exercício `code`, `#encounter` contém `Golpe final`. As verificações a correr veem-se em `#checks` (V7.11).
- Ordem da fila num boss `case`: um exercício que não é `code`, errado pela primeira vez, volta à fila imediatamente antes do exercício `code`, se este ainda lá estiver (senão vai para o fim). Assim o código é o último passo. O `code` saltado com `f8` vai para o fim, como sempre. A pontuação não muda.
- A flag só é revelada no fim: antes da fase `"done"`, nenhum texto do ecrã contém `boss.flag`; o resultado de um boss passado contém-na (também numa repetição); o de um boss não passado não.
- A 80x24, `#encounter` ocupa no máximo 7 linhas.

### V7.13 Ecrã de teste de caracteres: `ui/glyphs.py`

`GlyphApp` (uma `App` do Textual, sem argumentos): `#glyphs` (`Static`) com `"\n".join(art.glyph_sample())`; `#palette` (`Static`) com uma linha por cor da paleta, cada uma com o nome de `theme.LABELS` e uma amostra `████` nessa cor; uma frase a dizer o que o jogador deve confirmar (linhas alinhadas, blocos sem falhas, 5 cores distintas) e como sair. `q` e `escape` saem. Cabe em 80x24 sem deslocamento, ou desloca-se com as setas.

### V7.14 Conteúdo dos níveis 1, 2 e 5

Os três passam a `format = "case"`, com os mesmos factos de hoje. Mantêm, sem alterações: `id`, `world`, `number`, `title`, `kind`, `roadmap`, `[[links]]`, `[[cards]]` (são agora a referência) e, nas lições, `reference`; no nível 5, `boss.tool` e `boss.flag`. Os outros 12 ficheiros de níveis não são tocados. Valem as regras gerais da secção 10.1 que não foram revogadas (4 a 8 exercícios por lição, no máximo 2 práticos, 8 a 12 exercícios num boss, opções que não se referem à posição de outras, sem travessões, alvo em todas as missões, ficheiros de solução) e as de V7.3. Tudo o que o jogador faz fora do jogo é na máquina dele.

Nível 1 (`ticket = 1`, `minutes` entre 6 e 12), segundo o exemplo de `docs/design-consola-soc.md`:

- `hook`: o portátil apreendido, ligado e desbloqueado. `guess`: desligar ou não; o `teach` contém `RAM` e `volátil`; diagrama `boxes` cujos `labels` incluem `RAM`.
- 6 a 8 exercícios, de pelo menos 4 tipos diferentes.
- Um `choice` sobre o componente que perde o conteúdo ao desligar (a opção certa contém `RAM`) e um `choice` sobre o portátil roubado desligado (a opção certa contém `cifr`).
- Um `order` com os 4 passos do arranque que o nível já tinha, com diagrama `chain`; e um `truefalse` sobre o firmware.
- Exatamente uma `mission` com `patterns`, no terminal real: correr `ip link` (Linux), `ipconfig /all` (Windows; quem usa WSL2 pode usar qualquer um dos dois) ou `ifconfig` (macOS) e colar uma linha com o MAC address de uma placa. O enunciado contém `ip link` e `ipconfig /all`, e diz que o texto colado é verificado no próprio computador e não é guardado. `target` fala do próprio computador. Pelo menos 1 pista. `grading.grade` dá certo para: `    link/ether 08:00:27:4e:66:a1 brd ff:ff:ff:ff:ff:ff`, `   Physical Address. . . . . . . . . : 00-1A-2B-3C-4D-5E`, `   Endereço Físico . . . . . . . . . : 00-1A-2B-3C-4D-5E`, `	ether a4:83:e7:12:34:56` (começa por tabulação); e errado para: `    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00`, `ff:ff:ff:ff:ff:ff`, `192.168.1.23`, `08:00:27:4e:66`, o enunciado e cada pista. Ficheiro de solução `m01-n001-exNN.txt`. O `teach` ou a `explanation` falam de MAC spoofing.
- Um exercício sobre um MAC address desconhecido no registo do router (não é, só por si, sinal de ataque).
- O último exercício é a pen USB do parque de estacionamento (o enunciado contém `pen USB`).

Nível 2 (`ticket = 2`, `minutes` entre 6 e 12, com `teaser`):

- 6 a 8 exercícios, de pelo menos 4 tipos diferentes; pelo menos um `shell` com `expect = "answer"` (por exemplo a lista de redes WiFi ao alcance, para encontrar a que não tem cifra; o comando e o formato da saída têm de ser reais).
- Um diagrama `bars` com os `labels` `NFC`, `Bluetooth`, `WiFi`, por esta ordem, e `values` estritamente crescentes.
- O `order` de NFC, Bluetooth e WiFi mantém-se. Os factos mantêm-se: NFC a poucos centímetros, Bluetooth a cerca de 10 metros, WiFi a dezenas de metros, infravermelhos com linha de vista, WPA2 e WPA3, desligar o que não se usa.

Nível 5 (`ticket = 5`, `minutes` entre 25 e 45):

- `boss.emblem` preenchido; `guess` e `hook` da auditoria ao escritório (com autorização do dono).
- 8 a 12 exercícios; os temas das 10 perguntas atuais mantêm-se (cifra do disco, MAC spoofing, firmware, alcance, Bluetooth desligado, juice jacking, Thunderbolt e DMA, USB-C, caixa desconhecida no cabo de rede, escuta em rede por cabo), podendo uma ou duas passar a `shell`.
- Pelo menos um `shell`. Entre os níveis 2 e 5 há pelo menos um `shell` com `expect = "command"`, que só pede um comando já usado na fatia (por exemplo `ip link`, do nível 1).
- O exercício `code` é o último e não muda: função `connection_type`, o mesmo `starter`, os mesmos 11 checks e as mesmas pistas. O ficheiro de solução chama-se `m01-n005-exNN.py` com a posição dele.

Depois desta ronda, `python -m cyberjogo --validar` diz `Conteúdo válido: 15 níveis.`

### V7.15 `README.md`

- Instalar: criar primeiro o ambiente virtual (`python3 -m venv .venv`), o que fazer quando o Debian ou Ubuntu responde que falta o `ensurepip` (instalar o pacote `python3-venv` da versão de Python em uso, por exemplo `sudo apt install python3.12-venv`, e repetir), instalar as dependências e arrancar o jogo com o Python do ambiente. Nota para WSL2: um ambiente virtual criado no sistema de ficheiros do Linux (por exemplo em `~/.venvs/cyberjogo`) é muito mais rápido do que um criado em `/mnt/c/...`; o repositório pode ficar onde está.
- A experiência: o que é (níveis 1, 2 e boss 5 no formato novo, nível 3 no antigo para comparar), as teclas novas (1 a 4, `F1` ou `Ctrl+R`, 1 a 5 nas perguntas finais), `--teste-glifos`, `--sem-animacao`, o registo de eventos (onde fica, o que guarda e o que não guarda, que nada sai da máquina, como o apagar) e `--resumo-registo`.
- Tipos de exercício, estrutura de pastas e número de testes atualizados.

### V7.16 Testes existentes que mudam

A suite existente continua verde, com estas exceções, que os testes passam a refletir:

- `EXERCISE_TYPES` e a ordem dos campos de `Exercise`, `Boss` e `Level` (V7.2); a tabela de dependências das regras de arquitetura (V7.1).
- As regras "os níveis 1 e 2 só usam tipos da fase 1" e "mantêm os exercícios da fase 1" saem; entram as de V7.14.
- Os testes de interface que jogam os níveis 1, 2 ou 5 reais passam a jogá-los pelo `CaseScreen` (as ajudas de `tests/ui_helpers.py` aprendem o formato novo), e a contar com o `enter` do resultado a abrir o nível seguinte.
- As ajudas de teste constroem a aplicação com `animations = False` e `survey_enabled = False`, salvo nos testes que tratam disso; o registo de eventos fica sempre ligado (escreve na pasta temporária do teste).
- A linha de cada nível no mapa passa a começar pelo nó (V7.9).

### V7.17 Correções da revisão da ronda 1 da experiência

**[v7.17]** Onde contrariar V7.1 a V7.16, vale este texto.

`events.read` e `events.summarise` (precisa V7.6):

- `read` nunca levanta exceção por causa do conteúdo do ficheiro. Uma linha é ignorada quando: não é JSON válido; o `json.loads` falha por qualquer motivo (incluindo `RecursionError` numa linha com milhares de `[` seguidos); não é um objeto; `ts` não é um texto aceite por `datetime.fromisoformat` ou tem fuso horário (o jogo só escreve horas locais sem fuso); `kind` não é texto; ou `level` existe e não é `None` nem texto. Uma linha sem a chave `level` é aceite e vale como `level = None`.
- Consequência: `summarise(read(path))` e `python -m cyberjogo --resumo-registo` nunca rebentam com um registo editado à mão; as linhas boas à volta de uma linha má continuam a contar.

`CaseScreen` (precisa V7.11):

- `enter` no resultado de um nível não passado volta ao mapa mesmo quando o nível seguinte já está desbloqueado (por exemplo, uma repetição falhada de um nível já concluído): o ecrã ativo passa a ser o `MapScreen` e `open_next` não é chamado.
- Nenhum texto do resultado (fase `"done"`) menciona `F1` nem `Ctrl+R`, porque a referência não abre nessa fase.

Registo de eventos nos ecrãs (precisa V7.6, sem alterar): num exercício `code` ou `mission`, `f2`, `f4` e um `f5` que não passa não escrevem nenhum evento; o `WorldBossScreen` não escreve nenhum evento (nem `level_start`).

Conteúdo dos níveis 1, 2 e 5 (acrescenta a V7.14; `[[cards]]`, `reference`, `[[links]]`, títulos, `boss.tool`, `boss.flag` e o exercício `code` continuam sem alterações):

- Termo mostrado antes de ser pedido. Seja o "texto anterior" de um exercício a junção de: `hook`; `guess.prompt`, as opções, as consequências e `guess.teach`; e, de cada exercício anterior do mesmo nível, `prompt`, `options`, `items`, `evidence`, `explanation`, `teach`, `result` e o `input` e o `output` de cada comando. O "texto próprio" de um exercício é o seu `prompt`, `evidence` e o `input` e `output` dos seus comandos. Regras (comparação sem distinguir maiúsculas):
  - em cada exercício `short` dos níveis 1, 2 e 5, `answers[0]` aparece no texto anterior;
  - em cada exercício `shell` com `expect = "command"`, o nome do programa (a primeira palavra de `answers[0]`) aparece no texto anterior ou no `prompt`, e `answers[0]` inteiro aparece no texto anterior do mesmo nível ou, só no nível 5, como `input` de um comando de um exercício do nível 2;
  - em nenhum exercício `short` ou `shell` a resposta `answers[0]` aparece no `prompt` do próprio exercício.
- Nível 1: a `mission` do MAC address vem antes do exercício `short` que pede o nome `MAC address` (o enunciado da missão diz `MAC address`). Esse `short` aceita também `MAC-address`, `endereço físico`, `physical address` e `hardware address`. O enunciado do `order` do arranque não contém `apreendido` (não se arranca um computador apreendido; examina-se uma cópia). Algum `teach` ou `explanation` do nível contém `CPU`.
- Nível 2: 7 ou 8 exercícios. O `shell` com `expect = "answer"` das redes do café mantém-se, e a sua `explanation` ou `teach` contém `evil twin` e diz que quem gere um ponto de acesso vê o tráfego que passa por ele, com ou sem cifra. Depois dele há um `shell` com `expect = "command"` cujo `answers[0]` é o `input` de um comando desse exercício anterior. `NFC` e `10 metros` aparecem no texto anterior do exercício `short` do NFC e do `order` do alcance, respetivamente. Algum `teach` ou `explanation` contém `WPA3` e diz que, num WPA2 com palavra-passe partilhada, quem a conhece pode decifrar o tráfego dos outros.
- Nível 5: o enunciado do `order` contém `típic`. A `explanation` do `shell` de `ip neigh` não afirma o MAC spoofing como certo (contém `provavelmente`). Num `shell`, quando um comando do guião é `hostname`, o `output` é o nome de máquina do `host` (a parte entre `@` e `:`).
- Em todos os `shell` com `expect = "command"` da fatia cujo comando seja o `nmcli` de listar redes, `grading.grade` dá certo para `nmcli -f SSID,SECURITY device wifi list`, `nmcli device wifi list`, `nmcli dev wifi`, `nmcli d wifi list` e `sudo nmcli device wifi list`; e errado para `nmcli device wifi connect CafeDoCanto password x`, `nmcli device wifi rescan`, `nmcli device wifi show-password`, `nmcli dxyz wifi` e `nmcli`.

## Protótipo do raid jogável (v8)

**[v8]**

Este bloco é normativo e, onde contrariar texto mais antigo, vale este. A ronda 2 alterou-o no sítio; a lista do que mudou está em V8.14. Aplica `docs/design-raid.md`: um modo de jogo novo, o raid, ao lado dos níveis. O que este bloco não diz não muda: níveis, recompensas, estado guardado e os testes deles ficam como estão. As subsecções chamam-se V8.1 a V8.13.

### V8.1 Âmbito e princípios

- Regra principal: do draft até ao último turno, o jogo nunca marca uma ação como certa ou errada, nunca dá pontos e nunca faz uma pergunta com nota. Mostra só o que a ação revelou ou mudou. O balanço (desfecho, dano, dívida, resumo) só aparece no ecrã final.
- Sem sorte: nada no motor, no conteúdo ou nos ecrãs do raid usa `random` nem o relógio (o relógio só entra no registo de eventos, através de `GameApp.record_event`).
- O raid não lê nem escreve o estado do jogador: não chama `progress`, `rewards` nem `weekly`, não chama `save_state`, não dá XP nem loot e não conta para a semana. O ficheiro de progresso fica byte a byte igual depois de um raid.
- Ficheiros novos: `cyberjogo/raid.py` (motor), `cyberjogo/raid_content.py` (leitura e validação), `cyberjogo/ui/raid.py` (ecrãs), `conteudo/raids/escritorio.toml` (cenário).
- Dependências (acrescenta à tabela das regras de arquitetura): `raid` não importa nenhum módulo do jogo; `raid_content` pode importar `raid` e `content`. Os dois são módulos de lógica: não importam `textual` nem `rich` e não leem o relógio. `raid` não faz I/O (não importa `os`, `pathlib`, `io`, `json`, `tomllib`; não chama `open` nem `print`). `ui/raid.py` não importa `ui/app.py`.
- Texto mostrado ao jogador: português europeu, termos técnicos em inglês, sem travessões. Contagem de palavras: `content.word_count`.
- Caracteres: nos textos do conteúdo do raid e nos textos próprios dos ecrãs do raid, cada carácter é ASCII imprimível, uma mudança de linha, uma letra (`str.isalpha()`) ou um de `raid_content.ALLOWED_GLYPHS = "┌─┐│└┘╭╮╰╯█▓▒░▀▄▌▐▶▼●◉○◆◇▲×·★☆"` (os do ecrã de teste de caracteres, sem `✔` nem `✘`). Não há setas `←→↑↓`, reticências `…`, aspas curvas nem travessões.
- Palavras proibidas nos ecrãs de draft e de raid e em todo o conteúdo do raid: `raid_content.FORBIDDEN_WORDS = ("certo", "certa", "errado", "errada", "correto", "correta", "incorreto", "incorreta", "pontuação")`. A comparação é por palavra inteira, sem distinguir maiúsculas: o texto é partido com `re.findall(r"[^\W\d_]+", text.lower())`.

### V8.2 `cyberjogo/raid.py`: dados

Tudo `@dataclass(frozen=True)`, com os campos por esta ordem. As listas são tuplos.

```python
ID_PATTERN = r"[a-z][a-z0-9_]{0,19}"       # ids de cenário, equipamento, controlo, ação, perfil e passo
ACTION_KINDS = ("investigate", "contain")
DEVICE_STATES = ("clean", "compromised", "isolated")                        # estado verdadeiro
VISIBLE_STATES = ("unknown", "clean", "suspect", "compromised", "isolated")  # o que o jogador vê
MARK_STATES = ("clean", "suspect", "compromised")                           # o que uma evidência pode marcar
OUTCOMES = ("contido", "contido_com_perdas", "comprometido")
MOVES = ("advanced", "delayed", "blocked")
NOT_COMPROMISED = "nao_comprometido"       # alvo extra de find_plan: qualquer desfecho menos "comprometido"
DRAFT_SIZE = 2
ACTION_KEYS = "123456789abc"               # uma tecla por posição da lista de ações do raid

class Device:   id: str; name: str
class Control:  id: str; name: str; text: str
class Variant:  when: tuple[str, ...]; evidence: str; intel: str; marks: tuple[tuple[str, str], ...]
class Action:   id: str; kind: str; label: str; device: str; cost: int
                requires: tuple[str, ...] = ()
                variants: tuple[Variant, ...] = ()   # só investigate
                result: str = ""                     # só contain: o que o jogador vê acontecer
                isolates: tuple[str, ...] = ()       # só contain: ids de equipamentos
                resolves: tuple[str, ...] = ()       # só contain: ids de passos cuja dívida salda
                damage: int = 0                      # só contain: custo colateral
                loss: str = ""                       # só contain: o que se perdeu com a contenção
class Step:     id: str; text: str; weakness: str
                device: str = ""                     # equipamento onde o passo acontece ("" se nenhum)
                damage: int = 0; loss: str = ""; debt: str = ""
                compromises: tuple[str, ...] = ()
                blocked_by: tuple[str, ...] = (); delayed_by: tuple[str, ...] = ()
                alert: str = ""; blocked_alert: str = ""; alert_if: tuple[str, ...] = ()
class Profile:  id: str; name: str; tactics: tuple[str, ...]; steps: tuple[Step, ...]
class Scenario: id: str; title: str; briefing: str; turns: int; action_points: int
                contained_max_damage: int
                devices: tuple[Device, ...]; controls: tuple[Control, ...]
                actions: tuple[Action, ...]; profiles: tuple[Profile, ...]

class Finding:    turn: int; action: str; variant: int          # evidência vista (índice em action.variants)
class LogEntry:   turn: int; source: str; text: str             # source: "player" ou "attacker"
class TurnRecord: turn: int; actions: tuple[str, ...]; move: str; step: str; alert: str
class RaidState:
    scenario: Scenario
    profile: str                          # id do perfil
    draft: tuple[str, ...]                # ids dos controlos, pela ordem de scenario.controls
    turn: int                             # a contar de 1
    ap: int                               # pontos de ação que restam neste turno
    position: int                         # quantos passos do plano já tiveram êxito
    delayed: tuple[str, ...]              # ids dos passos que já foram atrasados uma vez
    done: tuple[str, ...]                 # ids das ações já feitas, pela ordem da primeira vez, sem repetições
    resolved: tuple[str, ...]             # ids dos passos cuja dívida foi saldada
    turn_actions: tuple[str, ...]         # ações feitas neste turno, com repetições
    visible: tuple[tuple[str, str], ...]  # (id do equipamento, estado visível), pela ordem de scenario.devices
    findings: tuple[Finding, ...]
    log: tuple[LogEntry, ...]
    history: tuple[TurnRecord, ...]       # um registo por turno terminado
    finished: bool                        # o raid acabou (no último turno ou mais cedo, ver end_turn)
class TimelineRow: turn: int; move: str; step_text: str; seen: tuple[str, ...]
class Summary:
    outcome: str; damage: int; losses: tuple[str, ...]; debt: tuple[str, ...]
    best_play: tuple[str, str, str]       # (tipo, id, motivo)
    weakness: tuple[str, str]             # (tipo, id)
    timeline: tuple[TimelineRow, ...]
```

Condições (tokens). Um token é um texto `prefixo:id`, opcionalmente precedido de `!` (negação):

| Token | É verdadeiro quando |
| --- | --- |
| `control:C` | `C` está em `state.draft` |
| `done:A` | `A` está em `state.done` |
| `step:S` | `S` é um dos primeiros `state.position` passos do perfil em jogo (um passo de outro perfil nunca é verdadeiro) |
| `profile:P` | `state.profile == P` |

`holds(state, token) -> bool` avalia um token (`ValueError` se o prefixo for desconhecido). Uma lista `requires` ou `when` é cumprida quando todos os tokens são verdadeiros (lista vazia: cumprida). Uma lista `blocked_by`, `delayed_by` ou `alert_if` aplica-se quando pelo menos um token é verdadeiro.

### V8.3 `cyberjogo/raid.py`: funções e ordem do turno

```python
def profile_for_round(scenario, round_index: int) -> Profile       # scenario.profiles[round_index % len(profiles)]
def drafts(scenario) -> tuple[tuple[str, ...], ...]                 # combinações de DRAFT_SIZE controlos, pela ordem do ficheiro
def new_raid(scenario, profile_id: str, draft) -> RaidState
def raid_actions(scenario, draft) -> tuple[Action, ...]
def action_status(state, action_id: str) -> str                    # "available", "locked", "used" ou "no_ap"
def act(state, action_id: str) -> RaidState
def end_turn(state) -> RaidState
def visible_states(state) -> dict[str, str]
def device_states(state) -> dict[str, str]
def finding_text(scenario, finding) -> tuple[str, str, str]        # (label da ação, evidence, intel)
def damage(state) -> int
def losses(state) -> tuple[str, ...]
def debt(state) -> tuple[str, ...]
def outcome(state) -> str
def summary(state) -> Summary
def play(scenario, profile_id: str, draft, plan) -> RaidState
def naive_plan(scenario, draft, contain_only: bool = False) -> tuple[tuple[str, ...], ...]
def find_plan(scenario, draft, profile_ids, target: str = "contido", kinds=ACTION_KINDS) -> tuple[tuple[str, ...], ...] | None
def balance_problems(scenario) -> tuple[str, ...]
```

Todas as funções são puras: devolvem estados novos e nunca alteram os que recebem.

`new_raid`. `ValueError` se o perfil não existir ou se `draft` não tiver exatamente `DRAFT_SIZE` ids diferentes de controlos do cenário. Estado inicial: `draft` ordenado pela ordem de `scenario.controls`, `turn = 1`, `ap = scenario.action_points`, `position = 0`, todos os equipamentos `"unknown"` em `visible`, tudo o resto vazio, `finished = False`.

`raid_actions`. As ações do cenário, pela ordem do ficheiro, cujos tokens `control:` de `requires` (com ou sem `!`) são verdadeiros para este draft. É a lista de ações do raid: não muda durante o raid, e a ação da posição `i` tem a tecla `ACTION_KEYS[i]`. Uma ação fora desta lista não existe neste raid.

`action_status`. `ValueError` se a ação não estiver em `raid_actions(state.scenario, state.draft)`. Senão, a primeira regra que se aplicar: `"used"` se for `contain` e já estiver em `done`; `"locked"` se algum token `done:` de `requires` (com ou sem `!`) for falso; `"no_ap"` se `cost > state.ap`; `"available"`. Uma ação `investigate` pode ser repetida (volta a custar); uma `contain` só pode ser feita uma vez.

`act`. `ValueError` se `state.finished` ou se o estado da ação não for `"available"`. Efeitos, por esta ordem:

1. `ap` desce `cost`; a ação entra no fim de `turn_actions`.
2. `investigate`: a variante escolhida é a primeira cuja lista `when` é cumprida no estado antes desta ação. Acrescenta `Finding(turn, id, índice)` a `findings`. Para cada `(equipamento, marca)` de `marks`, o estado visível passa a ser a marca, exceto se já for `"isolated"`. Acrescenta `LogEntry(turn, "player", label)`.
3. `contain`: cada equipamento de `isolates` fica `"isolated"` em `visible`. Cada id de `resolves` que seja um passo já com êxito (um dos primeiros `position` passos do perfil em jogo) entra em `resolved`, sem repetições. Acrescenta `LogEntry(turn, "player", f"{label}: {result}")`.
4. A ação entra em `done` se ainda lá não estiver.

Uma contenção feita antes de o passo acontecer não salda a dívida desse passo (só pode travá-lo ou atrasá-lo, pelas listas do passo).

`end_turn`. `ValueError` se `state.finished`. É a vez do atacante, que tenta um só passo:

1. Seja `step = steps[position]` (como o raid acaba quando o plano se completa, `position < len(steps)` sempre que `end_turn` é chamada; a jogada `"idle"` deixou de existir).
2. Se `blocked_by` se aplica: `"blocked"` (nada muda; como as condições nunca deixam de ser verdadeiras, o plano fica parado até ao fim). Senão, se `step.id` não está em `delayed` e `delayed_by` se aplica: `"delayed"`, e `step.id` entra em `delayed` (na tentativa seguinte o passo já não é atrasado). Senão: `"advanced"`, e `position` sobe 1.
3. Alerta: o texto candidato é `step.alert` num `"advanced"` e `step.blocked_alert` num `"delayed"`; num `"blocked"` não há alerta (o `blocked_alert` é o aviso do controlo que atrasou o passo, e só aparece no turno em que o atraso acontece). É mostrado se não for vazio e se `alert_if` for vazia ou se aplicar (avaliada depois do passo 2). Quando é mostrado, acrescenta `LogEntry(turn, "attacker", texto)`; num `"advanced"` com `step.device` não vazio, o estado visível desse equipamento passa a `"suspect"` se era `"unknown"` ou `"clean"`.
4. Acrescenta `TurnRecord(turn, turn_actions, jogada, step.id, alerta mostrado ou "")` a `history`.
5. O raid acaba (`finished = True` e `ap = 0`; o `turn` não muda) quando, depois dos passos de cima, se verifica uma destas condições: `turn == scenario.turns`; ou `position == len(steps)` (o atacante chegou ao objetivo); ou a jogada foi `"blocked"` e `debt(state) == ()` (o atacante ficou sem caminho e não há nada por resolver). Senão: `turn` sobe 1, `ap = scenario.action_points`, `turn_actions = ()`.

O raid dura no máximo `scenario.turns` turnos e acaba mais cedo nos dois casos do ponto 5, em que mais nada do que o jogador fizesse podia melhorar o desfecho. Com o plano travado mas com dívida por saldar, o raid continua (o jogador ainda pode saldá-la) até ao último turno ou até um `"blocked"` já sem dívida. `history` tem um registo por turno jogado, e `state.turn` no fim é o turno em que o raid acabou.

Leituras do estado (válidas em qualquer momento, salvo indicação):

- `visible_states`: `dict(state.visible)`.
- `device_states` (estado verdadeiro): `"isolated"` se alguma ação de `done` isolar o equipamento; senão `"compromised"` se algum passo com êxito o tiver em `compromises`; senão `"clean"`.
- `finding_text`: o `label` da ação e o `evidence` e o `intel` da variante.
- `damage`: soma do `damage` dos passos com êxito e do `damage` das ações `contain` de `done`.
- `losses`: os `loss` não vazios dos passos com êxito (pela ordem do plano) e depois os das ações `contain` de `done` (pela ordem de `done`).
- `debt`: o `debt` de cada passo com êxito que tenha `debt` não vazio e não esteja em `resolved`, pela ordem do plano.
- `outcome`: `ValueError` se o raid não tiver terminado. `"comprometido"` se `position == len(steps)` (o último passo é o objetivo do atacante); senão `"contido"` se `damage(state) <= scenario.contained_max_damage` e `debt(state) == ()`; senão `"contido_com_perdas"`.

`summary` (`ValueError` se o raid não tiver terminado). `outcome`, `damage`, `losses` e `debt` são os de cima.

- `timeline`: uma linha por registo de `history` (um por turno jogado, pela ordem): `move`; `step_text` é o `text` do passo; `seen` são os `label` das ações desse turno, pela ordem e com repetições, seguidos do alerta desse turno se houve.
- `best_play`, a primeira regra que se aplicar. "Verdadeiro na altura" quer dizer: um `control:` do draft, ou um `done:A` em que `A` foi feita num turno menor ou igual ao do registo.
  1. Existe um registo `"blocked"`: no primeiro, o primeiro token de `blocked_by` do passo que era verdadeiro na altura. Dá `("action", A, "blocked")` ou `("control", C, "blocked")`.
  2. Existe um registo `"delayed"`: no primeiro, o primeiro token de `delayed_by` verdadeiro na altura. Dá `(tipo, id, "delayed")`.
  3. `resolved` não é vazio: a primeira ação de `done` cujo `resolves` contém um passo de `resolved`. Dá `("action", A, "resolved")`.
  4. `("none", "", "none")`.
- `weakness`: entre os passos com êxito, o de maior `damage` (empate: o mais tardio), `("step", id)`. Se nenhum passo teve êxito: a ação `contain` de `done` com maior `damage`, se for maior que 0 (empate: a primeira de `done`), `("action", id)`. Senão `("none", "")`.

`play`. `plan` é uma sequência de turnos, cada um uma sequência de ids de ações; os turnos em falta são passados sem agir. `ValueError` logo à entrada se `plan` tiver mais turnos do que o cenário. Enquanto o raid não tiver acabado: `act` por ordem nas ações do turno e depois `end_turn`. Os turnos do plano que ficarem depois de o raid acabar são ignorados (nem sequer são validados). Devolve o estado final (terminado). O `ValueError` de `act` sai tal e qual. A disponibilidade das ações não depende do perfil (V8.4 proíbe `step:` e `profile:` em `requires`), só de `done` e dos pontos de ação.

`naive_plan`. O plano de quem carrega nas teclas pela ordem: em cada turno, enquanto houver, faz a primeira ação de `raid_actions` com estado `"available"` que ainda não esteja em `done` (com `contain_only`, só entre as ações `contain`); depois termina o turno. Devolve `scenario.turns` tuplos. Não depende do perfil nem do atacante: é calculado como se o raid durasse sempre `scenario.turns` turnos (a disponibilidade só depende de `done` e dos pontos de ação), e `play` ignora o que sobrar.

`find_plan`. Devolve um plano (`scenario.turns` tuplos) com que `outcome(play(scenario, p, draft, plano)) == target` para todos os perfis `p` de `profile_ids`, ou `None` se não existir nenhum. O resultado tem de ser o de uma procura exaustiva sobre todos os planos válidos; a implementação pode memorizar estados e deixar de fora o que não altera o desfecho (repetir ações, e ações `investigate` cujo id não aparece em nenhum token `done:`). Qualquer plano que cumpra serve. `ValueError` se `profile_ids` for vazio ou tiver um perfil desconhecido, se `target` não for um de `OUTCOMES` nem `NOT_COMPROMISED`, ou se `kinds` for vazio ou tiver um valor fora de `ACTION_KINDS`. Com `target=NOT_COMPROMISED`, a condição para cada perfil é `outcome(...) != "comprometido"`. `kinds` limita a procura aos planos em que todas as ações são de um desses tipos (por omissão, todos).

`balance_problems`. Devolve as frases dos problemas de equilíbrio, em português, cada uma a começar pelo código da regra e `": "` (por exemplo `"EQ3: ..."`); `()` quando não há nenhum. Seja `D = drafts(scenario)` e `P` os perfis.

| Código | Regra (há problema quando falha) |
| --- | --- |
| `EQ1` | Para cada perfil existe pelo menos um draft com `find_plan(scenario, draft, (p,))` diferente de `None`. A frase contém o id do perfil. |
| `EQ2` | Para cada perfil e cada draft, passar todos os turnos dá `"comprometido"`. A frase contém o id do perfil. |
| `EQ3` | Para cada draft, `find_plan(scenario, draft, todos os perfis)` é `None`: não há um draft e uma sequência que cheguem a `"contido"` contra todos os perfis. |
| `EQ4` | Para cada draft, `turns * action_points` é menor que a soma dos `cost` de `raid_actions(scenario, draft)`: não dá para fazer tudo. |
| `EQ5` | Para cada perfil, o número de drafts com que se chega a `"contido"` é pelo menos 2 e menor que `len(D)`: há pares melhores e piores, e não um par único. A frase contém o id do perfil. |
| `EQ6` | Para cada perfil e cada draft, nem `naive_plan(scenario, draft)` nem `naive_plan(scenario, draft, contain_only=True)` chegam a `"contido"`. |
| `EQ7` | Para cada par de perfis diferentes com o mesmo `name` e as mesmas `tactics` (o jogador não os distingue no draft) e para cada draft, `find_plan(scenario, draft, (p, q))` é `None`: nenhuma sequência fixa contém as duas variantes, por isso é preciso ler as evidências para saber qual delas está a atacar. A frase contém os ids dos dois perfis. Sem pares assim, não há problema. |
| `EQ8` | Para cada draft, `find_plan(scenario, draft, todos os perfis, target=NOT_COMPROMISED, kinds=("contain",))` é `None`: não há uma sequência só de contenções, feita sem investigar nada, que evite `"comprometido"` contra todos os perfis. |

Limites que os testes fixam: `EQ5` falha com exatamente 1 draft e passa com exatamente 2; `EQ4` falha quando `turns * action_points` é igual à soma dos custos; `EQ6` falha quando só o plano `contain_only=True` chega a `"contido"`.

### V8.4 Conteúdo: `conteudo/raids/*.toml` e `cyberjogo/raid_content.py`

```python
RAIDS_DIR = "raids"
def parse_scenario(data: dict, where: str) -> raid.Scenario
def load_raids(root: Path) -> list[raid.Scenario]
```

- `load_raids(root)` lê `root / "raids" / "*.toml"` (só essa pasta, sem subpastas), por ordem do nome do ficheiro, e devolve os cenários. Sem pasta ou sem ficheiros: `[]`. Dois cenários com o mesmo `id`: `ContentError`. TOML inválido ou ficheiro ilegível: `ContentError` com o caminho, como em `load_levels`.
- `content.load_levels(root)` passa a ignorar os ficheiros que estejam dentro de `root / "raids"` (um conteúdo só com raids continua a dar "não há ficheiros de conteúdo").
- Todos os erros são `content.ContentError`, e a mensagem contém `where` (o caminho do ficheiro) e o nome do campo em causa. `parse_scenario` só faz a validação de estrutura desta secção; não corre `balance_problems` (que só o `--validar` e os testes correm), para o arranque do jogo continuar rápido.
- Uma chave que não esteja nas tabelas de baixo é um erro (apanha gralhas).

Formato (os campos sem "opcional" são obrigatórios; os textos obrigatórios não podem ser vazios nem só espaços):

```toml
id = "escritorio"               # ID_PATTERN
title = "Auditoria ao escritório"   # no máximo 40 caracteres
briefing = "..."                # no máximo 45 palavras
turns = 6                       # 3 a 8
action_points = 3               # 2 a 4
contained_max_damage = 1        # 0 a 5

[[devices]]                     # 4 a 6
id = "router"
name = "Router"                 # no máximo 10 caracteres

[[controls]]                    # 5 ou 6
id = "registo_router"
name = "Registo do router"      # no máximo 24 caracteres
text = "..."                    # no máximo 12 palavras: o que dá, em linguagem simples

[[actions]]                     # 4 a 20
id = "ver_clientes_wifi"
kind = "investigate"
label = "Ver clientes WiFi"     # no máximo 30 caracteres
device = "router"               # id de um equipamento
cost = 1                        # 1 a 3
requires = ["control:registo_router"]   # opcional
intel = "..."                   # opcional: intel por omissão das variantes; no máximo 45 palavras
  [[actions.variants]]          # 1 a 6; só em investigate
  when = ["step:a_entra"]       # obrigatório e não vazio em todas menos na última; proibido na última
  evidence = """..."""          # 1 a 6 linhas, cada uma com 1 a 56 caracteres
  intel = "..."                 # opcional se a ação tiver intel; no máximo 45 palavras
  marks = { router = "suspect" }   # opcional: id de equipamento para um de MARK_STATES

[[actions]]
id = "tirar_cabo_pc"
kind = "contain"
label = "Tirar o cabo de rede ao PC"
device = "pc_rececao"
cost = 2
result = "..."                  # no máximo 20 palavras
isolates = ["pc_rececao"]       # opcional
resolves = ["b_executa"]        # opcional: ids de passos
damage = 1                      # opcional, 0 a 3 (por omissão 0)
loss = "..."                    # obrigatório se damage > 0, proibido se damage == 0; no máximo 12 palavras

[[profiles]]                    # 2 a 4
id = "vizinho"
name = "O vizinho do lado"      # no máximo 30 caracteres
tactics = ["...", "..."]        # 2 ou 3, cada uma com 12 palavras no máximo
  [[profiles.steps]]            # 2 a turns
  id = "a_entra"
  text = "..."                  # no máximo 20 palavras: o que o atacante fez (só aparece no fim)
  weakness = "..."              # no máximo 25 palavras: a falha que deixou o passo acontecer
  device = "router"             # opcional
  damage = 0                    # opcional, 0 a 3
  loss = "..."                  # obrigatório se damage > 0, proibido se damage == 0; no máximo 12 palavras
  debt = "..."                  # opcional; no máximo 12 palavras: o que fica por resolver
  compromises = ["nas"]         # opcional
  blocked_by = ["done:mudar_wifi"]     # opcional
  delayed_by = ["control:wpa3"]        # opcional
  alert = "..."                 # opcional; no máximo 20 palavras, uma linha
  blocked_alert = "..."         # opcional; no máximo 20 palavras, uma linha; só é mostrado num "delayed" (V8.3)
  alert_if = ["control:registo_router"]   # opcional
```

Regras de estrutura (cada uma dá `ContentError`):

1. Tipos, limites e contagens do formato acima. Um `intel` final (o da variante, ou o da ação quando a variante não tem) existe sempre; `Variant.intel` fica com esse texto. Os campos de `contain` (`result`, `isolates`, `resolves`, `damage`, `loss`) são proibidos numa ação `investigate`, e `variants` e `intel` numa `contain`.
2. Ids: todos cumprem `ID_PATTERN`; únicos dentro de equipamentos, de controlos, de ações e de perfis; os ids dos passos são únicos em todo o cenário.
3. Referências: `device`, `isolates`, `compromises` e as chaves de `marks` são equipamentos do cenário; `resolves` são passos do cenário com `debt` não vazio.
4. Tokens: têm a forma de V8.2 e o id existe. Onde cada prefixo é permitido: em `requires`, `control:` e `done:`, com ou sem `!`; em `when`, os quatro, com ou sem `!`; em `blocked_by`, `delayed_by` e `alert_if`, só `control:` e `done:`, sem `!`.
5. Um `done:A` de `requires` refere uma ação definida antes no ficheiro (não há ciclos nem auto-referência).
6. Cada controlo aparece em pelo menos um token `control:` do cenário.
7. Coerência do isolamento: se um passo tem `E` em `compromises`, cada ação que tenha `E` em `isolates` aparece como `done:` no `blocked_by` desse passo.
8. Para cada draft de `raid.drafts`, `raid_actions` tem no máximo `len(ACTION_KEYS)` ações e pelo menos uma `investigate` e uma `contain`.
9. Caracteres e palavras proibidas de V8.1, em todos os textos (`title`, `briefing`, `name`, `text`, `label`, `evidence`, `intel`, `result`, `loss`, `debt`, `weakness`, `tactics`, `alert`, `blocked_alert`). `evidence` não tem tabulações; os outros textos têm uma só linha.

Constantes públicas de `raid_content` com estes limites: `BRIEFING_MAX_WORDS = 45`, `INTEL_MAX_WORDS = 45`, `LABEL_MAX_CHARS = 30`, `DEVICE_NAME_MAX_CHARS = 10`, `EVIDENCE_MAX_LINES = 6`, `EVIDENCE_MAX_COLUMNS = 56`, e `ALLOWED_GLYPHS` e `FORBIDDEN_WORDS` de V8.1.

### V8.5 Exemplo normativo

Este cenário pequeno fixa a leitura das regras. Os testes do motor constroem-no (com estes ids, números e listas; os textos podem ser quaisquer) e os resultados de baixo são obrigatórios. Não cumpre as regras de equilíbrio, de propósito.

`turns = 4`, `action_points = 2`, `contained_max_damage = 1`. Equipamentos, por ordem: `router`, `pc`, `nas`, `imp`. Controlos, por ordem: `c_log`, `c_wpa3`, `c_usb`, `c_inv`, `c_bkp`.

| Ação (por ordem) | Tipo | `device` | `cost` | Resto |
| --- | --- | --- | --- | --- |
| `ver_wifi` | investigate | `router` | 1 | variante 0: `when = ["step:a1"]`, `marks = {router = "suspect"}`; variante 1: `marks = {router = "clean"}` |
| `ver_inventario` | investigate | `router` | 1 | `requires = ["control:c_inv"]`; variante 0: `when = ["profile:b"]`, `marks = {pc = "suspect"}`; variante 1 sem marcas |
| `ver_pc` | investigate | `pc` | 1 | variante 0: `when = ["step:b1", "!done:desligar_pc"]`, `marks = {pc = "suspect"}`; variante 1: `marks = {pc = "clean"}` |
| `mudar_wifi` | contain | `router` | 2 | `resolves = ["a1"]` |
| `desligar_pc` | contain | `pc` | 1 | `isolates = ["pc"]`, `damage = 1` |
| `isolar_nas` | contain | `nas` | 2 | `requires = ["done:ver_wifi"]`, `isolates = ["nas"]` |
| `repor_copia` | contain | `nas` | 1 | `requires = ["control:c_bkp"]`, `resolves = ["a3", "b3"]` |

| Perfil | Passo | `device` | `damage` | `debt` | `compromises` | `blocked_by` | `delayed_by` | Alertas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `a` | `a1` | `router` | 0 | sim | | | `control:c_wpa3` | `alert` e `blocked_alert`, com `alert_if = ["control:c_log"]` |
| `a` | `a2` | `nas` | 1 | | | `done:mudar_wifi` | | nenhum |
| `a` | `a3` | `nas` | 2 | sim | `nas` | `done:isolar_nas` | | nenhum |
| `b` | `b1` | `pc` | 0 | sim | `pc` | `done:desligar_pc` | `control:c_usb` | `alert`, com `alert_if` vazia |
| `b` | `b2` | `pc` | 1 | | | `done:desligar_pc` | | nenhum |
| `b` | `b3` | `nas` | 2 | sim | `nas` | `done:isolar_nas` | | nenhum |

Com o draft `("c_log", "c_inv")`, `raid_actions` dá `ver_wifi`, `ver_inventario`, `ver_pc`, `mudar_wifi`, `desligar_pc`, `isolar_nas` (teclas `1` a `6`).

| Caso | Perfil, draft | Plano | Resultado final |
| --- | --- | --- | --- |
| P0 | qualquer, qualquer | `()` | `"comprometido"`, `position == 3`, `damage == 3`; o raid acaba no turno em que o terceiro passo tem êxito (turno 3, ou turno 4 quando o draft tem o controlo que atrasa o primeiro passo do perfil) |
| P1 | `a`, `(c_log, c_inv)` | `(("ver_wifi",), ("mudar_wifi",))` | jogadas `advanced`, `blocked` e o raid acaba no turno 2 (travado e sem dívida: `history` e `timeline` têm 2 linhas, `state.turn == 2`); `position == 1`; `damage == 0`; `resolved == ("a1",)`; `debt == ()`; `"contido"`; `best_play == ("action", "mudar_wifi", "blocked")`; `weakness == ("step", "a1")`. No turno 1 a evidência é a variante 1 (`router` fica `"clean"`) e o alerta de `a1` é mostrado (`router` passa a `"suspect"`); `timeline[0].seen` é o label de `ver_wifi` seguido do alerta |
| P2 | `a`, `(c_log, c_inv)` | `(("mudar_wifi",),)` | jogadas `advanced`, `blocked`, `blocked`, `blocked` (travado, mas com dívida: o raid vai até ao turno 4); `position == 1`; `resolved == ()`; `debt` tem o `debt` de `a1`; `"contido_com_perdas"` |
| P3 | `a`, `(c_log, c_wpa3)` | `((), ("ver_wifi",), ("isolar_nas",))` | jogadas `delayed`, `advanced`, `advanced`, `blocked`; no turno 1 é mostrado o `blocked_alert` de `a1`; `position == 2`; `damage == 1`; `"contido_com_perdas"`; `best_play == ("action", "isolar_nas", "blocked")`; `weakness == ("step", "a2")` |
| P4 | `b`, `(c_log, c_inv)` | `(("desligar_pc", "ver_pc"),)` | uma só jogada, `blocked`, e o raid acaba no turno 1; `position == 0`; `damage == 1`; `"contido"`; `ver_pc` dá a variante 1, mas `pc` continua `"isolated"` em `visible`; `device_states` dá `pc` `"isolated"`; `weakness == ("action", "desligar_pc")` |
| P5 | `b`, `(c_log, c_inv)` | `((), ("ver_pc", "desligar_pc"))` | jogadas `advanced`, `blocked`, `blocked`, `blocked` (a dívida de `b1` nunca é saldada); depois do turno 1, `pc` está `"suspect"` (alerta); `ver_pc` dá a variante 0; `damage == 1`; `debt` tem o `debt` de `b1`; `"contido_com_perdas"` |

Mais factos do exemplo: `act(estado inicial, "isolar_nas")` levanta `ValueError` (estado `"locked"`); depois de `mudar_wifi` no turno 1, `action_status` dá `"no_ap"` para `ver_wifi` e, no turno 2, `"used"` para `mudar_wifi`; `find_plan(exemplo, ("c_log", "c_inv"), ("a", "b"))` devolve um plano (por exemplo `(("desligar_pc", "ver_wifi"), ("mudar_wifi",))`), por isso `balance_problems(exemplo)` tem uma frase `EQ3` e nenhuma `EQ2`. Contra o perfil `b` esse plano acaba no turno 1 e o segundo turno é ignorado. O exemplo também tem `EQ8` (o plano só de contenções `(("desligar_pc",), ("mudar_wifi",))` evita `"comprometido"` contra `a` e `b` em qualquer draft) e não tem `EQ7`, desde que os perfis `a` e `b` tenham `name` diferentes (os testes dão-lhes nomes diferentes; uma cópia do exemplo em que `b` fica com o `name` e as `tactics` de `a` passa a ter uma frase `EQ7` com os dois ids). No caso P3, o `blocked_alert` de `a1` aparece no turno 1 (`delayed`) e não há alerta no turno 4 (`blocked`).

### V8.6 Cenário entregue: `conteudo/raids/escritorio.toml`

- `id = "escritorio"`, `title = "Intruso no escritório"` (o nome antigo era igual ao do boss do nível 5): a rede de um pequeno escritório de contabilidade, que pediu a auditoria. O jogador age sempre sobre a rede do cliente que o contratou, nunca sobre sistemas de terceiros.
- 5 ou 6 equipamentos, 6 controlos, 4 perfis em 2 famílias. Uma família são 2 perfis com o mesmo `name` e as mesmas `tactics` (o draft e o ecrã do raid mostram o mesmo para os dois) mas com planos diferentes: pelo menos um passo decisivo muda (o equipamento ou a via de entrada), e as contenções que travam uma variante não travam a outra. Só as evidências dizem qual das variantes está a atacar (`EQ7`). No ficheiro, os perfis alternam de família (família 1, família 2, família 1, família 2), para a rotação alternar. As duas famílias têm planos diferentes entre si (passos, equipamentos e contenções). Nenhum texto que o jogador vê antes do fim (briefing, táticas, controlos, labels, resultados) distingue as duas variantes de uma família.
- Todas as ações `contain` que isolam um equipamento ou travam o último passo de um perfil pedem uma investigação feita antes (`requires` com `done:` de uma ação `investigate`), para que não haja uma tecla que sirva de seguro sem ler nada (`EQ8`).
- Cada equipamento do cenário é o `device` de pelo menos uma ação, e cada variante de cada ação `investigate` marca pelo menos um equipamento (`marks` não vazio): investigar muda sempre o mapa. `turns` e `action_points` escolhidos para um raid caber em 10 a 15 minutos.
- Só conceitos do Mundo 1: hardware, RAM e disco e volatilidade, firmware, MAC address, WiFi, Bluetooth, NFC, USB, ligações com fios. O que for além disso fica explicado numa nota de intel. No conjunto, as evidências e as notas de intel usam pelo menos 5 destes temas, e pelo menos uma decisão depende da volatilidade da RAM (por exemplo: desligar um equipamento trava o atacante mas apaga o que estava em memória). Em concreto: existe uma ação `contain` X com `loss` que fala da RAM ou da memória, e outra ação `contain` com `resolves` não vazio e `!done:X` em `requires` (quem desliga primeiro já não consegue saldar essa dívida).
- Rigor do que os controlos e as contenções fazem: um efeito só é `delayed_by` quando na realidade só atrasa (por exemplo um filtro de MAC, que se contorna copiando um MAC autorizado, e o texto que o jogador vê diz porquê); o que na realidade trava é `blocked_by` (por exemplo o bloqueio do WPS depois de poucas tentativas falhadas). Uma credencial roubada deixa dívida até ser mudada. Uma contenção só trava um passo que dependa daquilo que ela corta (tirar o cabo de rede não trava um teclado USB falso, só o que precisar da rede).
- As evidências são saídas de comandos ou linhas de log realistas e corretas (por exemplo `ip neigh`, `lsusb`, `dmesg`, `nmcli`, a lista de clientes de um router, `bluetoothctl`), com endereços privados (RFC 1918) e MAC addresses plausíveis. Cada `intel` explica o conceito de que o jogador precisa para ler essa evidência, sem dizer o que fazer.
- Pelo menos uma evidência é um falso alarme explicável (algo invulgar mas legítimo), para que ler conte mais do que carregar.
- Nenhum texto do cenário diz ao jogador qual é a jogada boa, nem usa as palavras proibidas. Os `weakness` e os `text` dos passos só aparecem no fim.
- `raid.balance_problems(cenário) == ()`.

### V8.7 `cyberjogo/events.py`: eventos e resumo do raid

`KINDS` e `FIELDS` não mudam (os testes existentes continuam a valer). Acrescenta-se:

```python
RAID_KINDS = ("raid_start", "raid_draft", "raid_action", "raid_turn", "raid_end", "raid_leave")
RAID_FIELDS = ("profile", "control", "action", "turn", "ap", "attacker", "outcome", "damage", "debt")

def summarise_raids(events: list[dict]) -> list[dict]
def format_raid_summary(rows: list[dict]) -> str
```

`make_event` passa a aceitar os tipos de `KINDS + RAID_KINDS` e os campos de `FIELDS + RAID_FIELDS`, com a mesma regra para os valores (por isso os ids do raid cumprem `ID_PATTERN`, e nenhum texto livre entra). Em todos os eventos do raid, `level` é o id do cenário.

| `kind` | Quando | Campos |
| --- | --- | --- |
| `raid_start` | abre o ecrã de draft | `profile` (id) |
| `raid_draft` | o draft é confirmado: um evento por controlo, pela ordem do draft | `control` (id), `index` (0 ou 1) |
| `raid_action` | cada ação feita | `turn`, `action` (id), `type` (`investigate` ou `contain`), `ap` (os que restam depois) |
| `raid_turn` | cada fim de turno | `turn` (o que terminou), `attacker` (a jogada, um de `MOVES`), `ap` (os que ficaram por gastar) |
| `raid_end` | abre o ecrã final | `profile`, `outcome`, `damage`, `debt` (número de itens) |
| `raid_leave` | `escape` no draft ou durante o raid | nenhum |
| `survey` | resposta a uma das três perguntas no ecrã final | `question`, `value` |

Uma tecla que não faz nada (ação indisponível, tecla sem ação) não escreve eventos. `summarise` (níveis) não muda de resultado com eventos do raid no registo.

`summarise_raids` (função pura). Uma tentativa começa num `raid_start` e junta os eventos seguintes com o mesmo `level` e `kind` em `RAID_KINDS` ou `survey`, até ao próximo `raid_start`, `level_start` ou `app_start`, ou ao fim do registo. O troço jogado vai do `raid_start` ao primeiro `raid_end` ou `raid_leave` (inclusive), ou ao último evento da tentativa. Devolve uma linha por tentativa, pela ordem do registo:

- `raid` (id do cenário), `profile`, `controls` (lista dos `control` dos `raid_draft`, pela ordem);
- `turns` e `actions`: número de `raid_turn` e de `raid_action` no troço jogado;
- `total_seconds`: soma dos intervalos entre eventos seguidos do troço, cada um limitado a `IDLE_CAP_SECONDS` (negativo conta 0); `actions_per_minute`: `actions / (total_seconds / 60)`, ou `None` se `total_seconds` for 0;
- `outcome`, `damage`, `debt`: os do `raid_end`, ou `None` se não houver;
- `seconds_to_replay` e `replay_within_30s`: seja E o último evento da tentativa, se ela tiver `raid_end` (o `raid_end` ou a última resposta `survey`), e N o primeiro evento do registo depois de E com `kind` `raid_start`, `level_start` ou `app_start`. `seconds_to_replay` é a diferença entre E e N se N for um `raid_start`, senão `None`. `replay_within_30s` é `None` sem `raid_end`; `True` se `seconds_to_replay` não for `None` e for no máximo `CONTINUE_SECONDS`; senão `False`;
- `survey`: a última resposta a cada pergunta respondida na tentativa.

Segundos arredondados a 1 casa decimal e `actions_per_minute` a 2.

`format_raid_summary`: uma linha de cabeçalho e uma por tentativa, com: raid, perfil, controlos (ids ligados por `+`), desfecho (com espaços em vez de `_`), dano, dívida, turnos, ações, ações por minuto, tempo, `sim`, `não` ou `-` para a repetição em 30 segundos, e as três respostas. `None` aparece como `-`. Sem linhas, devolve uma frase que contém `Ainda não há raids`. Sem travessões.

### V8.8 `cli.py`

- Depois de `load_levels`, em todos os modos menos `--teste-glifos`: `raids = raid_content.load_raids(args.conteudo)`. Um `ContentError` é tratado como o dos níveis (`Erro no conteúdo: ...` no stderr, código 2).
- `--validar`: corre também `raid.balance_problems` em cada cenário. Havendo problemas: uma linha `Erro no conteúdo: raid {id}: {frase}` por problema no stderr, código 2, e nada de `Conteúdo válido`. Sem problemas: a linha de sempre (`Conteúdo válido: N níveis.`) e, se houver cenários, uma segunda linha `Raids válidos: M.`. Continua a não importar o Textual.
- `--resumo-registo`: imprime o resumo dos níveis como antes e, se `summarise_raids` devolver linhas, uma linha em branco e `format_raid_summary(...)`. Sem linhas de raid, a saída é exatamente a de antes.
- `--raid [PERFIL]` (`nargs="?"`): arranca o jogo e abre logo o draft do raid. Sem cenários: `Erro no conteúdo: não há raids em <pasta>.` no stderr, código 2, sem abrir a interface. Com `PERFIL`, um id de perfil do primeiro cenário: a rotação começa nesse perfil; id desconhecido: erro no stderr que lista os ids válidos, código 2.
- Arranque normal: `app.raids = raids` antes de `run()`. Com `--raid`: também `app.start_raid = True` e `app.raid_round` igual à posição do perfil pedido (0 sem `PERFIL`).

### V8.9 `GameApp` e `MapScreen`

- Atributos novos de `GameApp` (o construtor não muda): `raids: list` (por omissão `[]`), `raid_round: int` (por omissão 0; conta os raids terminados nesta execução e escolhe o perfil por rotação), `start_raid: bool` (por omissão `False`).
- `open_raid() -> bool`: sem cenários em `raids`, mostra um aviso (`notify`) e devolve `False`; senão faz `push_screen(RaidDraftScreen(self.raids[0], self.raid_round))` e devolve `True`.
- Com `start_raid` verdadeiro, o `on_mount` abre o mapa e logo a seguir chama `open_raid()`.
- `MapScreen`: tecla `r`, com a descrição `Raid` no rodapé, chama `self.app.open_raid()`. O resto do mapa não muda.
- A rotação não é guardada: cada execução do jogo começa no primeiro perfil (ou no pedido com `--raid PERFIL`).

### V8.10 Ecrãs do raid: `cyberjogo/ui/raid.py`

Três ecrãs. As cores vêm só de `theme` (sem cores literais, como em `ui/case.py`); os textos são escritos com `markup=False`. Não há animações nem temporizadores. Todos os ecrãs têm um widget de dicas com as teclas disponíveis nesse momento, sempre visível, e não usam `Footer`. Funcionam a 80x24 e a 100x30.

Glifos e palavras de estado (constantes do módulo): `STATE_GLYPHS = {"unknown": "·", "clean": "○", "suspect": "◉", "compromised": "×", "isolated": "◇"}` e `STATE_WORDS = {"unknown": "por ver", "clean": "limpo", "suspect": "suspeito", "compromised": "comprometido", "isolated": "isolado"}`. O estado nunca é dado só pela cor: o glifo e a palavra aparecem sempre os dois.

`RaidDraftScreen(scenario, round_index=0)`:

- Atributos: `scenario`, `round_index`, `profile` (`raid.profile_for_round(scenario, round_index)`), `picked: tuple[str, ...]` (ids dos controlos escolhidos, pela ordem de `scenario.controls`).
- Ao abrir regista `raid_start`.
- Widgets: `#draft-briefing` (contém o `title` e o `briefing`; a moldura é opcional); `#draft-profile` (`border_title` `Perfil do atacante`; contém o `name` e todas as `tactics`); `#draft-controls` (`border_title` que contém `Controlos`; para cada controlo, a tecla, `●` se escolhido ou `○` se não, o `name` e o `text`; a disposição é livre, por exemplo duas colunas); `#draft-hint`. O atributo `text` de cada um destes widgets não é exigido: os testes leem o texto desenhado.
- Teclas: `1` ao número de controlos alterna a escolha desse controlo; com `DRAFT_SIZE` já escolhidos, a tecla de um controlo por escolher não muda nada. `enter` com exatamente `DRAFT_SIZE` escolhidos regista os `raid_draft` e troca o ecrã (`switch_screen`) por `RaidScreen(scenario, profile.id, picked, round_index)`; com menos, não faz nada. `escape` regista `raid_leave` e volta ao mapa.
- `#draft-hint` contém `Esc` e, conforme o caso, quantos controlos faltam escolher (sem `Enter`, que ainda não faz nada) ou `Enter`.
- A 80x24 e a 100x30, com 6 controlos, 3 táticas e textos nos limites de V8.4, estão no ecrã sem deslocar: o `briefing` inteiro, o perfil com as táticas, os 6 controlos com o nome e o texto, e as dicas.

`RaidScreen(scenario, profile_id, draft, round_index=0)`:

- Atributos: `state: raid.RaidState` (começa em `raid.new_raid(...)`), `actions` (`raid.raid_actions(scenario, draft)`), `round_index`, `evidence_index: int | None` (posição em `state.findings` da evidência mostrada; `None` enquanto não há nenhuma), `log_lines: tuple[str, ...]` (as linhas do painel de registo), `notice: str`.
- Widgets:
  - `#raid-status` (uma linha): contém o `title`, `Turno {turn}/{turns}`, `PA` seguido de um `●` por ponto que resta e um `○` por ponto gasto, e o `name` do perfil.
  - `#raid-network` (a moldura é opcional; a disposição é livre, por exemplo uma grelha): para cada equipamento, pela ordem do cenário, o `name`, o glifo e a palavra inteira do estado visível.
  - `#raid-evidence`: um painel deslocável com moldura, que contém dois `Static`, `#raid-evidence-text` e `#raid-intel`. Sem evidências: `border_title` `Briefing`, `#raid-evidence-text` contém o `briefing` e `#raid-intel` não é mostrado. Com evidências: `border_title` contém `Evidência`, o label da ação, o turno em que foi vista (`turno {n}`) e, havendo mais de uma, a posição (`2/3`); `#raid-evidence-text` contém as linhas de `evidence` tal e qual (sem quebras de linha novas: a largura útil é de pelo menos `EVIDENCE_MAX_COLUMNS` a 80 colunas); `#raid-intel` começa por `Intel:` e contém o `intel`. Quando o conteúdo não cabe todo no painel, `border_subtitle` contém `▼`; quando cabe, é vazio.
  - `#raid-actions` (`border_title` que contém `Ações`): uma entrada por ação de `actions` que não esteja `"locked"`, com a tecla, o `label` e o custo (`{cost} PA`); as `"used"` têm também `feito` (numa `"used"` o custo pode ser omitido se não couber). As `"locked"` não aparecem (a tecla delas fica reservada). As `"no_ap"` e `"used"` aparecem mais apagadas (cor `frame`).
  - `#raid-log` (a moldura é opcional): mostra o fim de `log_lines`.
  - `#raid-hint`: contém `Enter` (terminar o turno), `Esc` (sair) e as teclas das ações.
- `log_lines`: no turno 1, uma linha de abertura. Num turno `n > 1`: primeiro o que se viu do fim do turno `n - 1` (os textos dos `LogEntry` `"attacker"` desse turno, ou, se não houver, uma linha que contém `Turno {n - 1}` e `nada de novo`); depois os textos dos `LogEntry` `"player"` do turno `n`; no fim, `notice` se não for vazio.
- Teclas:
  - `ACTION_KEYS[i]`: se a ação `i` existir e estiver `"available"`, `state = raid.act(state, id)`, regista `raid_action`, e, sendo `investigate`, `evidence_index` passa a apontar para a evidência nova. `"no_ap"`: nada muda no estado e `notice` passa a conter `PA`. `"used"`: `notice` passa a conter `já`. `"locked"` ou tecla sem ação: nada. `notice` volta a `""` em qualquer ação feita e em cada fim de turno.
  - `enter`: `state = raid.end_turn(state)` e regista `raid_turn`. Se o raid terminou, troca o ecrã por `RaidEndScreen(state, round_index)`.
  - `left` e `right`: evidência anterior e seguinte (param nas pontas). `up` e `down`: deslocam o painel da evidência.
  - `escape`: regista `raid_leave` e volta ao mapa. O raid não fica guardado.
- Depois de cada tecla tratada, todos os painéis mostram o estado novo.
- Nenhum texto deste ecrã nem do de draft contém palavras de `FORBIDDEN_WORDS`, `✔`, `✘` ou `%`, nem o `text` ou o `weakness` de um passo do atacante, nem o `id` do perfil (as duas variantes de uma família têm de parecer iguais), nem o estado verdadeiro de um equipamento que o jogador não viu: um equipamento realmente comprometido que o jogador não investigou continua desenhado como `por ver`, e a palavra `comprometido` não aparece em `#raid-network`.
- A 80x24 e a 100x30, com 6 equipamentos e 12 ações visíveis: os seis widgets estão no ecrã; todos os equipamentos e todas as entradas de ações estão visíveis sem deslocar; a primeira linha da evidência está visível quando a evidência aparece; o painel de registo mostra pelo menos as 2 últimas linhas de `log_lines`. A 80x24, com uma evidência de 4 linhas, a primeira linha de `#raid-intel` está visível sem deslocar. A 100x30, uma evidência de 6 linhas com um `intel` de 45 palavras cabe sem deslocar.

`RaidEndScreen(state, round_index=0)` (`state` terminado):

- Atributos: `state`, `round_index`, `summary` (`raid.summary(state)`), `phase` (`"survey"` ou `"done"`), `survey_index: int`, `survey_answers: dict`.
- Ao abrir: regista `raid_end` e põe `self.app.raid_round = round_index + 1`.
- Constante `OUTCOME_LABELS = {"contido": "CONTIDO", "contido_com_perdas": "CONTIDO COM PERDAS", "comprometido": "COMPROMETIDO"}`.
- Widgets (`Static`), por esta ordem: `#end-outcome` (o label do desfecho, o `name` do perfil, os `name` dos dois controlos e `Fim no turno {n} de {turns}`, em que `n` é `state.turn`); `#end-damage` (`Dano: {damage}` e uma linha por item de `losses`); `#end-debt` (`Por resolver:` e uma linha por item, ou `Nada ficou por resolver.`); `#end-summary` (uma linha que começa por `Melhor jogada:` e outra por `Falha exposta:`); `#end-timeline` (`border_title` que contém `Linha do tempo`; para cada turno, `T{n}`, o que o atacante fez e, a seguir a `Tu:`, os itens de `seen` ou `nada`); `#end-network` (cada equipamento com o glifo e a palavra do estado verdadeiro); `#end-survey`; `#end-hint`.
- Melhor jogada: o `label` da ação ou o `name` do controlo, e o motivo: `blocked` contém `travou`, `delayed` contém `atrasou`, `resolved` contém `resolveu`; `none` dá uma frase que contém `Nenhuma`. Falha exposta: o `weakness` do passo, ou o `loss` da ação, ou uma frase que contém `Nenhuma`.
- Linha do tempo: uma linha por linha de `summary.timeline` (os turnos jogados). `advanced` mostra o `step_text`; `delayed` contém `Atrasado` e o `step_text`; `blocked` contém `Travado` e o `step_text`, exceto quando a linha anterior também é `blocked`: essa linha contém `Continuou travado` e não repete o `step_text`.
- Fase `"survey"` (só com `self.app.survey_enabled`): `#end-survey` mostra, uma de cada vez, as perguntas de `events.SURVEY_QUESTIONS` com a escala `1 = nada, 5 = muito`. Teclas `1` a `5`: guarda em `survey_answers`, regista `survey` (com `level` igual ao id do cenário) e passa à seguinte; `enter` salta a pergunta sem registar. Depois da terceira, fase `"done"` e `#end-survey` deixa de ser mostrado. O desfecho e o resumo estão no ecrã durante as perguntas.
- Fase `"done"`: `enter` troca o ecrã por `RaidDraftScreen(scenario, round_index + 1)` (o perfil seguinte, por rotação). `up` e `down` deslocam o ecrã em qualquer fase. `escape` volta ao mapa em qualquer fase, sem registar `raid_leave`.
- `#end-hint` diz, em cada fase, o que fazem as teclas que funcionam nessa fase: na fase `"survey"`, `1 a 5`, `Enter` e `Esc`; na fase `"done"`, `Enter` e `Esc` (sem `1 a 5`).
- A 80x24, com o cenário entregue e todos os turnos passados, `#end-outcome`, `#end-damage`, `#end-debt` e a primeira linha de `#end-summary` estão visíveis sem deslocar; o resto alcança-se com `down`.

### V8.11 `README.md`

Uma secção curta sobre o protótipo do raid: o que é e para que serve (uma frase ou duas), como se abre (`r` no mapa e `--raid`, com o perfil opcional), as teclas dos três ecrãs, que não mexe no progresso nem dá XP, os eventos novos no registo, as colunas novas do `--resumo-registo` e a linha nova do `--validar`. A estrutura de pastas e o número de testes são atualizados.

### V8.12 Testes existentes

A suite existente continua verde sem alterações, com uma exceção: a tabela de dependências de `tests/test_architecture.py` ganha `raid` (não importa nada do jogo) e `raid_content` (`raid` e `content`).

### V8.13 Fora deste bloco

Loja, ouro, equipamento, lanes, XP do raid, guardar um raid a meio, mais cenários, e a correção da lista de checks repetida no boss de zona (`docs/pendentes-experiencia.md`), que fica como está.

### V8.14 O que mudou na ronda 2

Resumo, para quem leu a versão anterior; o texto normativo é o das secções de cima.

1. Fim antecipado (V8.3 `end_turn`, ponto 5): o raid acaba quando o atacante chega ao objetivo ou quando fica travado sem dívida por saldar. A jogada `"idle"` saiu de `MOVES`. `timeline` e `history` têm uma linha por turno jogado. `play` ignora os turnos do plano depois do fim. V8.5 foi recalculado (P0, P1 e P4 acabam mais cedo).
2. `blocked_alert` só é mostrado num `"delayed"`, nunca num `"blocked"`.
3. `find_plan` ganha o alvo `NOT_COMPROMISED` e o parâmetro `kinds`. Regras novas `EQ7` (famílias de perfis com o mesmo nome e táticas: nenhuma sequência fixa contém as duas variantes) e `EQ8` (nenhuma sequência só de contenções evita `"comprometido"` contra todos os perfis).
4. Limites de V8.4: até 20 ações no cenário (continuam a ser no máximo 12 por draft) e até 6 variantes por ação.
5. V8.6: título novo, 4 perfis em 2 famílias, contenções de isolamento atrás de uma investigação, todos os equipamentos com uma ação, todas as variantes com marcas, regra da RAM em forma verificável, e regras de rigor (bloqueio do WPS trava, filtro de MAC só atrasa e diz porquê, credencial roubada deixa dívida, o cabo de rede não trava um teclado USB falso).
6. V8.10: `#end-outcome` diz em que turno acabou; `Continuou travado` na linha do tempo; `#end-hint` só fala das teclas que funcionam; uma ação `"used"` pode omitir o custo; o `id` do perfil nunca aparece nos ecrãs de draft e de raid.

### V8.15 Por resolver depois da ronda 2

Não normativo. O protótipo fecha com a suite verde; isto é o que a avaliação da ronda 2 deixou em aberto e que uma ronda seguinte deve tratar primeiro.

1. `EQ8` é fraca demais: como todas as contenções do cenário pedem uma investigação, uma sequência só de contenções não faz nada e a regra passa sempre. Deve passar a valer para qualquer sequência fixa (`kinds` com os dois tipos, alvo `NOT_COMPROMISED`, todos os perfis). O cenário `escritorio` tem hoje uma sequência fixa, com investigações, que dá `"contido_com_perdas"` com dano 1 contra os 4 perfis em qualquer draft.
2. Falta uma regra que garanta que cada família se contém a ler as evidências (estratégia adaptativa), e que a evidência que justifica a contenção existe no draft que ganha (`antena_wps` com `conta_admin` e sem `registo_router` não mostra nada sobre o WPS).
3. Coerência das evidências no tempo: variantes posteriores devem conter as linhas das anteriores, e as horas das variantes com `filtro_mac` não podem contradizer o registo do router.
4. Testes em falta: `find_plan` com um perfil que não se trava mas fica sem turnos; texto com `[` nos ecrãs do raid (`markup=False`).

## 0. Âmbito e convenções

Dentro do âmbito: exercícios `code` e `mission`, bosses de zona e de mundo, recompensas (estrelas, XP, patentes, loot, objetivo semanal, registo), guardar a meio da lição (PRG-05), interface para tudo isto, Mundo 1 completo (**[v4]** 15 níveis).

Fora do âmbito (não implementar, não testar): revisão espaçada e terceira estrela, regra "falhar um boss de zona obriga a 3 revisões", loja, narrativa, estatísticas (EST-01, EST-02), aviso dos 90 minutos, tempo gasto por nível.

Convenções gerais:

- Identificadores em inglês; texto para o jogador e comentários em português europeu; sem travessões no texto para o jogador.
- Só biblioteca padrão. O Textual só pode ser importado dentro de `cyberjogo/ui/`.
- As funções de lógica não leem o relógio: recebem `now` (`datetime`) ou `today` (`date`). Tal como na fase 1, as funções que registam resultados alteram o dicionário de estado recebido; não fazem I/O (exceto `progress.load`, `progress.save`, `runner`, `delivery.write_delivery`).
- Datas e horas guardadas: `now.isoformat(timespec="seconds")`. Dias: `date.isoformat()`.
- Dependências entre módulos (sem ciclos): `model` não importa nada do jogo; `content`, `grading`, `runner`, `delivery`, `workspace` importam só `model`; `weekly` não importa nada do jogo; `rewards` importa só `weekly`; `progress` importa `model`, `weekly` e `rewards`; a UI importa tudo.

**[v4]** Estas convenções são testadas sobre o código-fonte (com `ast`, sem executar nada):

- cada módulo de `cyberjogo/` fora de `ui/` só importa do jogo os módulos que a lista acima permite (`cli` e `__main__` podem importar tudo);
- `textual` e `rich` só são importados por ficheiros dentro de `cyberjogo/ui/`;
- os módulos `model`, `content`, `grading`, `runner`, `delivery`, `workspace`, `weekly`, `rewards` e `progress` não chamam `datetime.now`, `datetime.today`, `datetime.utcnow`, `date.today`, `time.time` nem `time.localtime` (em qualquer forma de acesso por atributo com esses nomes: `.now(`, `.today(`, `.utcnow(`, `time.time(`, `time.localtime(`).

Módulos novos: `runner.py`, `delivery.py`, `workspace.py`, `rewards.py`, `weekly.py`, `ui/lesson.py`, `ui/worldboss.py`.

## 1. `cyberjogo/model.py`

Mantém tudo o que existe. Alterações:

```python
EXERCISE_TYPES = ("choice", "truefalse", "short", "order", "code", "mission")
ZONE_SIZE = 5
WORLD_NAMES = {
    1: "Fundamentos de TI", 2: "Sistemas operativos e linha de comandos", 3: "Redes",
    4: "Ferramentas de rede e diagnóstico", 5: "Conceitos de segurança e criptografia",
    6: "Ataques", 7: "Defesa, deteção e resposta", 8: "Cloud",
    9: "Normas, equipas e rumo", 10: "Final",
}

def is_boss_number(number: int) -> bool      # number % 5 == 0
def zone_number(number: int) -> int          # (number - 1) // 5 + 1  (níveis 1..5 -> 1, 6..10 -> 2)

@dataclass(frozen=True)
class Check:
    name: str
    args: tuple          # argumentos posicionais da chamada
    expected: object     # valor esperado (valor TOML: str, int, float, bool, list, dict)

@dataclass(frozen=True)
class Boss:
    statement: str = ""              # world_boss
    criteria: tuple[str, ...] = ()   # world_boss
    lab_node: str = ""               # world_boss
    title: str = ""                  # world_boss
    tool: str = ""                   # zone_boss: nome da ferramenta
    flag: str = ""                   # zone_boss
```

`Exercise` ganha estes campos, acrescentados depois de `items`, por esta ordem e com estes valores por omissão (os campos da fase 1 não mudam):

```python
    function: str = ""               # code: nome da função a implementar
    starter: str = ""                # code: esqueleto escrito no ficheiro do jogador
    checks: tuple[Check, ...] = ()   # code
    hints: tuple[str, ...] = ()      # code e mission: pistas, pela ordem em que são dadas
    timeout: float = 5.0             # code: segundos para a execução completa
    target: str = ""                 # mission: onde a tarefa pode ser feita (MIS-03)
    patterns: tuple[str, ...] = ()   # mission: expressões regulares
    confirm: bool = False            # mission: aceita-se a confirmação do jogador
```

`Level` ganha, depois de `links`: `reference: str = ""` (texto do cartão de consulta, só lições) e `boss: Boss | None = None`.

## 2. Formato do conteúdo e `cyberjogo/content.py`

API pública mantida: `ContentError`, `parse_exercise(data, where)`, `parse_level(data, where)`, `load_levels(root)`. Toda a mensagem de `ContentError` contém o `where` recebido (em `load_levels`, o caminho do ficheiro) e, quando o erro é de um campo, o nome do campo entre plicas (por exemplo `'timeout'`). As regras da fase 1 mantêm-se. Regras novas:

**[v2]** Esta regra das mensagens vale também para os erros herdados da fase 1: nível sem exercícios e `world_boss` com exercícios (`'exercises'`), tabela `[boss]` em falta ou proibida (`'boss'`), tipo de exercício desconhecido (`'type'`), id repetido (`'id'`) e número repetido (`'number'`). Os erros de `load_levels` que envolvem vários ficheiros (id repetido, número repetido, boss de mundo que não é o último) contêm o caminho de pelo menos um dos ficheiros envolvidos. O `number` é único em todo o jogo (não recomeça em cada mundo), por isso os ids `zone-<N>` do mapa não colidem.

### 2.1 Nível

| Campo | Regra |
| --- | --- |
| `id` | texto que cumpre `^[a-z0-9][a-z0-9-]*$` (é usado em nomes de pastas) |
| `world`, `number` | inteiros maiores ou iguais a 1 |
| `kind` e `number` | `number % 5 == 0` exige `kind` igual a `zone_boss` ou `world_boss`; caso contrário exige `lesson`. Erro com o campo `'kind'` |
| `reference` | só `lesson`: obrigatório, texto não vazio (ignorando espaços). É o cartão de consulta. **Alteração ao formato da fase 1**: os níveis 1 e 2 passam a tê-lo |
| `exercises` | `lesson` e `zone_boss`: pelo menos 1. `world_boss`: nenhum (erro se existirem) |
| `[boss]` | proibida em `lesson`; obrigatória nos bosses |

`[boss]` de um `zone_boss`: `tool` (texto não vazio) e `flag` (texto que cumpre por inteiro `FLAG\{[A-Za-z0-9_-]+\}`).

`[boss]` de um `world_boss`: `statement` (texto não vazio), `criteria` (lista com pelo menos 1 texto não vazio), `lab_node` e `title` (textos não vazios).

`load_levels` valida ainda, além das regras da fase 1: em cada mundo há no máximo um `world_boss`, e esse nível tem o maior `number` do mundo. Um mundo pode estar incompleto (sem boss de mundo). Ficheiros que não sejam `.toml` são ignorados.

### 2.2 Exercício `code` (COD-01..05)

```toml
[[exercises]]
type = "code"
prompt = "Implementa is_even(n), que devolve True se n for par."
function = "is_even"
starter = """
def is_even(n):
    # escreve aqui o teu código
    pass
"""
hints = ["O operador % dá o resto da divisão."]
timeout = 5
explanation = "n % 2 == 0 é a forma habitual."

[[exercises.checks]]
name = "Número par"
args = [4]
expected = true
```

| Campo | Regra |
| --- | --- |
| `function` | obrigatório; identificador Python válido (`str.isidentifier()`) que não é palavra reservada |
| `starter` | obrigatório; tem de compilar (`compile`) e conter o texto `def <function>(` |
| `checks` | obrigatório; lista com pelo menos 1 tabela. Cada uma: `args` (lista, obrigatória, pode ser vazia), `expected` (obrigatório, qualquer valor TOML), `name` (texto opcional; por omissão `"Teste N"`, N a contar de 1) |
| `hints` | opcional; lista de textos não vazios |
| `timeout` | opcional; número (int ou float, não bool) com `0 < timeout <= 60`; guardado como `float`; por omissão `5.0` |

Num mesmo nível, dois exercícios `code` não podem ter a mesma `function`. `Check.args` é guardado como tuplo; `expected` fica como veio do TOML.

### 2.3 Exercício `mission` (MIS-01..03)

```toml
[[exercises]]
type = "mission"
prompt = "Corre o comando hostname no teu terminal e cola aqui o resultado."
target = "O teu próprio computador"
patterns = ['\S+']
hints = ["No Windows e no Linux o comando é o mesmo."]
explanation = "O hostname é o nome da máquina na rede."
```

| Campo | Regra |
| --- | --- |
| `target` | obrigatório em todas as missões; texto não vazio |
| `patterns` | opcional; lista de textos não vazios, cada um uma expressão regular válida (`re.compile`) |
| `confirm` | opcional; bool; por omissão `false` |
| coerência | exatamente uma das duas formas: com `patterns` (pelo menos 1) e `confirm` falso, ou sem `patterns` e `confirm = true`. Qualquer outra combinação é erro |
| `hints` | como em `code` |

### 2.4 Soluções de referência

Para o conteúdo poder ser validado por testes, cada exercício `code` e cada missão com `patterns` do conteúdo real tem um ficheiro em `conteudo/mundo-XX/solucoes/`: `<id do nível>-ex<NN>.py` (uma solução que passa todos os checks) ou `<id do nível>-ex<NN>.txt` (um exemplo realista do texto colado que cumpre os padrões). `NN` é a posição do exercício no nível, a contar de 1, com dois dígitos. O jogo nunca lê nem mostra estes ficheiros.

## 3. `cyberjogo/grading.py`

Mantém `PASS_RATIO = 0.7`, `TWO_STAR_RATIO = 0.9`, `normalise`, `parse_order`, `ratio`, `stars`. Alterações:

- `grade(exercise, answer) -> bool`
  - tipos da fase 1: igual.
  - `mission` com `patterns`: `answer` é o texto colado; certo se **todos** os padrões forem encontrados com `re.search(padrão, answer, re.IGNORECASE | re.MULTILINE)`. Texto vazio ou só com espaços é sempre errado.
  - `mission` com `confirm`: certo só se `answer is True`.
  - `code`: levanta `ValueError` (corrige-se com `runner.run_checks`).
- `correct_answer_text(exercise)`: levanta `ValueError` para `code` e `mission` (o jogo nunca mostra a solução).
- `stars(score)` continua a devolver no máximo 2.
- **[v3]** `normalise(text)` passa a ignorar também os acentos e a pontuação final, para uma resposta `short` certa escrita à pressa não ser dada como errada. Por esta ordem: `casefold`; remoção dos sinais diacríticos (decompor com `unicodedata.normalize("NFD", ...)` e retirar os caracteres combinantes; `ç` fica `c`); espaços seguidos reduzidos a um e sem espaços nas pontas; por fim são retirados do fim do texto os caracteres `.`, `,`, `;`, `:`, `!`, `?` e os espaços que fiquem antes deles. Exemplos: `normalise("Endereço MAC") == normalise("endereco mac")`; `normalise("3C.") == "3c"`; `normalise("6 bytes .") == "6 bytes"`; `normalise("  Autenticação   Multifator!") == "autenticacao multifator"`. Hífenes e pontuação no meio do texto não mudam (`"multi-fator"` continua diferente de `"multifator"`, `"1.5"` fica `"1.5"`). Um texto só com pontuação fica `""`.

- **[v4]** Precisões a `normalise`: a remoção da pontuação final e dos espaços é repetida até o texto não acabar em nenhum deles (`normalise("porta! ?") == "porta"`, `normalise("ok . , ;") == "ok"`).
- **[v4]** `parse_order(text, shown)` aceita também os algarismos sem separadores quando não há ambiguidade: se `len(shown) <= 9` e o texto, sem espaços nas pontas, tiver só algarismos ASCII (`0` a `9`) e exatamente `len(shown)` caracteres, cada algarismo é uma posição. `parse_order("2431", (a, b, c, d)) == (b, d, c, a)`, tal como `"2 4 3 1"` e `"2,4,3,1"`. Continua a devolver `None` se não for uma permutação de 1..n (`"2231"`, `"243"`, `"0123"`), e com 10 ou mais itens os separadores continuam a ser obrigatórios.

## 4. `cyberjogo/runner.py` (COD-02, COD-03)

```python
STATUSES = ("passed", "failed", "timeout", "error")   # [v6] mais "cancelled", ver o bloco v6

@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str      # "" se passou

@dataclass(frozen=True)
class RunReport:
    status: str
    results: tuple[CheckResult, ...]
    message: str     # texto para o jogador; "" quando status é "passed" ou "failed"
    @property
    def passed(self) -> bool    # status == "passed"

def ensure_file(path: Path, exercise: Exercise) -> bool
def run_checks(path: Path, exercise: Exercise, python: str | None = None) -> RunReport   # [v6] mais o argumento cancel
def editor_command(path: Path, environ: Mapping[str, str]) -> list[str] | None
```

`ensure_file`: se `path` não existir, cria as pastas e escreve `exercise.starter` (UTF-8) e devolve `True`; se existir não lhe toca e devolve `False`.

`run_checks`: corre o ficheiro do jogador **num processo separado** (`python` ou, por omissão, `sys.executable`), com `exercise.timeout` segundos para a execução completa (importar o ficheiro e todos os checks). Para cada check chama `function(*args)` e compara com `expected` usando `==`, depois de converter recursivamente os tuplos do resultado em listas. Regras:

| Situação | Resultado |
| --- | --- |
| todos os checks passam | `status "passed"`, um `CheckResult` por check, pela ordem do conteúdo |
| pelo menos um falha | `status "failed"`, lista completa. Valor errado: `detail` contém o `repr` do esperado e o `repr` do obtido. Exceção num check (incluindo `SystemExit`): esse check falha, `detail` contém o nome da classe da exceção, e os restantes checks correm na mesma |
| tempo esgotado (por exemplo ciclo infinito) | `status "timeout"`, `results == ()`, `message` não vazia. A função regressa em menos de `timeout + 3` segundos e o processo filho é terminado |
| ficheiro inexistente, erro ao importar (`SyntaxError`, exceção ou `sys.exit` no topo do ficheiro), função em falta ou não chamável | `status "error"`, `results == ()`. A `message` contém o nome da classe da exceção quando há uma (por exemplo `SyntaxError`), e o nome da função quando esta falta |

Garantias: nunca levanta exceção por causa do código do jogador; o que o jogador imprimir (stdout ou stderr) não altera o resultado; o ficheiro do jogador não é modificado; o processo filho não lê o stdin do jogo. Levanta `ValueError` se `exercise.type != "code"`.

**[v2]** Precisões:

- `REPR_LIMIT = 200` (constante pública). Em `detail` e em `message`, cada `repr` (esperado, obtido) e cada texto de exceção com mais de 200 caracteres é cortado: ficam os primeiros 197 caracteres seguidos de `...`. O corte é feito no processo filho. Nenhum `detail` nem `message` tem mais de 1000 caracteres. Um resultado ou uma exceção enormes (por exemplo um texto de 50 milhões de caracteres) não atrasam `run_checks` para além de `timeout + 3` segundos.
- A conversão de tuplos em listas é recursiva dentro de listas, tuplos e valores de dicionários (as chaves não são convertidas). `{"a": (1, 2)}` é igual ao esperado `{"a": [1, 2]}`.
- `sys.exit` no topo do ficheiro (com qualquer código, incluindo 0): `status "error"` e a `message` contém `SystemExit`.
- O stdin do processo filho está vazio: uma leitura (`input()`, `sys.stdin.read()`) recebe fim de ficheiro de imediato, qualquer que seja o stdin do jogo.
- Nada do que o código do jogador escreve em stdout ou stderr chega ao stdout ou ao stderr do processo do jogo (estragaria o ecrã).
- A execução termina logo que os checks acabam, mesmo que o código do jogador deixe threads não daemon a correr ou registe funções com `atexit`: o resultado é o dos checks e `run_checks` regressa sem esperar pelo `timeout`.

**[v3]** Precisões da ronda 2:

- `read_report(result_path: Path, exercise: Exercise) -> RunReport` (função pública nova): transforma o ficheiro de resultado que o processo filho escreveu no relatório final. `run_checks` usa-a. Como esse ficheiro está ao alcance do código do jogador, nunca levanta exceção por causa do seu conteúdo: ficheiro inexistente, ilegível, que não é JSON, JSON com aninhamento muito profundo (por exemplo 200 000 `[` seguidos, que fazem `json.loads` levantar `RecursionError`), JSON que não tem a forma esperada (por exemplo `null`, `[]`, `{}`, `"texto"`, `123`) ou com um número de resultados diferente do número de checks dão `status "error"`, `results == ()` e `message` não vazia. O formato interno do ficheiro é livre e não é testado.
- O limite de 1000 caracteres vale para todas as mensagens, incluindo a de função em falta com um nome de função muito comprido e a de ficheiro inexistente com um caminho muito comprido.
- Ficheiros temporários: `run_checks` pode usar uma pasta temporária do sistema (`tempfile`), que apaga antes de regressar, qualquer que seja o resultado. Não escreve em mais lado nenhum.
- Fora do âmbito (não testar): impedir que o código do jogador termine o próprio jogo de propósito (sinais ao processo pai ou ao grupo de processos), terminar processos que o código do jogador lance, e impedir que o jogador forje o resultado. O jogo não é uma sandbox; o código é do próprio jogador.

**[v4]** Relatório mais útil e mais robusto (ronda de correções):

- `CheckResult` ganha um quarto campo, `call: str = ""`: a chamada feita, `f"{exercise.function}({', '.join(repr(a) for a in check.args)})"`, calculada no processo do jogo a partir do conteúdo e cortada a `REPR_LIMIT` como os outros textos (197 caracteres e `...`). Exemplos: `is_even(4)`, `is_valid_ipv4(' 1.2.3.4')`, `f()`, `g([1, 2], 'a')`. Todos os resultados o trazem, passem ou falhem. Os argumentos já estão no enunciado ou no nome do teste, por isso não revela a solução.
- Exceção num check: além do nome da classe, o `detail` contém `linha N` quando a exceção passou por código do ficheiro do jogador. `N` é o número da linha, nesse ficheiro, do último frame do traceback que pertence ao ficheiro do jogador (o ponto mais fundo dentro do código do jogador). Exemplos: `return 1 // 0` na linha 3 do ficheiro dá um `detail` com `ZeroDivisionError` e `linha 3`; se a função chama na linha 5 uma função auxiliar do mesmo ficheiro que levanta a exceção na linha 2, é `linha 2`; `int("x")` na linha 4 dá `linha 4`. Se nenhum frame for do ficheiro do jogador (por exemplo `TypeError` porque a função não aceita o número de argumentos da chamada), o `detail` não contém a palavra `linha`.
- Erro ao importar: a `message` contém `linha N` quando se sabe a linha. Para `SyntaxError` (e subclasses) no ficheiro do jogador, `N` é a linha indicada pela própria exceção (`lineno`); para as outras exceções e para `sys.exit` no topo do ficheiro vale a regra do último frame do ficheiro do jogador.
- Formato do ficheiro de resultado quando os checks correram (passa a fazer parte do contrato, para `read_report` poder ser testada sem correr um processo): JSON em UTF-8 com o objeto `{"kind": "checks", "results": [...]}`; `results` tem um elemento por check, pela ordem do conteúdo, com uma destas formas: `{"passed": true}`; `{"passed": false, "expected": "<repr do esperado>", "got": "<repr do obtido>"}`; `{"passed": false, "exception": "<nome da classe>", "text": "<str da exceção>", "line": <inteiro ou null>}`. Chaves a mais são ignoradas; `line` que não seja um inteiro (não bool) maior ou igual a 1 é ignorada. Os outros valores de `kind` continuam internos e não são testados.
- `read_report` com um ficheiro nessa forma: se `results` tiver exatamente `len(exercise.checks)` elementos, todos dicionários com `passed` bool, devolve `status "passed"` (todos passaram) ou `"failed"`, com um `CheckResult` por check (`name` e `call` vêm do conteúdo, não do ficheiro). Se tiver elementos a menos ou a mais (por exemplo 1 ou 3 resultados para 2 checks), ou algum elemento sem `passed` bool, devolve `status "error"`, `results == ()` e `message` não vazia.
- `run_checks` nunca levanta `OSError`: se o ambiente falhar (a pasta temporária não pode ser criada, por exemplo com `tempfile.tempdir` a apontar para uma pasta que não existe, ou o ficheiro do pedido não pode ser escrito), devolve `status "error"`, `results == ()` e uma `message` não vazia, sem tocar no ficheiro do jogador.
- O que o jogador imprime com `print()` continua a não ser mostrado (decisão desta ronda: o ecrã do exercício di-lo, secção 9.4).

**[v6]** `run_checks` aceita um quarto argumento, `cancel: threading.Event | None = None`, e há um quinto estado, `"cancelled"`: a execução pode ser cancelada de outra thread e o processo filho é terminado de imediato. As regras estão no bloco v6.

`editor_command`: **[v3]** vale a leitura literal: é usado o primeiro valor não vazio pela ordem indicada; se esse valor não puder ser dividido devolve `None`, sem passar à variável seguinte. Procura em `environ`, por esta ordem, `CYBERJOGO_EDITOR`, `VISUAL`, `EDITOR`; usa o primeiro valor não vazio (ignorando espaços), dividido com `shlex.split`, e acrescenta `str(path)` no fim. Sem nenhum, devolve `None`. Exemplo: `{"EDITOR": "code -w"}` dá `["code", "-w", "<path>"]`.

## 5. `cyberjogo/workspace.py` e `cyberjogo/delivery.py`

Os ficheiros de trabalho do jogador ficam ao lado do ficheiro de estado. Funções puras (não criam nada):

```python
def code_file(state_path: Path, level: Level, index: int) -> Path
    # state_path.parent / "trabalho" / level.id / f"ex{index + 1:02d}_{function}.py"
    # index é a posição (base 0) em level.exercises; ValueError se esse exercício não for "code"
def tool_dir(state_path: Path, level: Level) -> Path
    # state_path.parent / "trabalho" / level.id
def delivery_file(state_path: Path, level: Level) -> Path
    # state_path.parent / "entregas" / f"{level.id}.md"
```

A "caixa de ferramentas" de um boss de zona é a pasta `tool_dir` desse boss: os scripts do jogador já lá estão, não há cópia.

`delivery.py` (BOS-02):

```python
def delivery_text(level: Level) -> str
def write_delivery(path: Path, level: Level) -> bool
```

`delivery_text`: Markdown com, por esta ordem, o título do nível, o enunciado (`boss.statement`), cada critério de `boss.criteria` numa linha própria começada por `- `, e no fim uma linha exatamente igual a `## A minha resposta` seguida de espaço em branco para a resposta. `ValueError` se `level.kind != "world_boss"`.

`write_delivery`: se `path` não existir, cria as pastas, escreve `delivery_text(level)` em UTF-8 e devolve `True`; se existir não lhe toca (o trabalho do jogador nunca é apagado) e devolve `False`.

## 6. Estado guardado e `cyberjogo/progress.py`

### 6.1 Formato, versão 3 (**[v4]**; era a versão 2)

```json
{
  "schema_version": 3,
  "created_at": "2026-01-05T10:00:00",
  "xp": 0,
  "levels": {
    "m01-n001": {"best_stars": 2, "best_score": 1.0, "attempts": 1,
                 "first_passed_at": "…", "last_played_at": "…"}
  },
  "world_bosses": {
    "m01-n015": {"delivered_at": "…", "path": "…", "grade": "", "note": ""}
  },
  "inventory": {"cards": [], "tools": [], "flags": [], "lab_nodes": [], "titles": []},
  "active_title": null,
  "weekly": { "…": "ver secção 8" },
  "session": null,
  "ledger": [{"ts": "…", "event": "level", "ref": "m01-n001", "xp_delta": 10}]
}
```

- As cinco listas do inventário guardam **ids de níveis**, sem repetições, pela ordem em que foram ganhos. O texto a mostrar (cartão, nome da ferramenta, flag, nó, título) vem do conteúdo.
- `active_title`: id de um boss de mundo presente em `inventory.titles`, ou `null`.
- Um nível está concluído quando a sua entrada em `levels` tem `first_passed_at` diferente de `null`. Vale para lições, bosses de zona e bosses de mundo. Os bosses ficam com `best_stars` igual a 0.
- `session`: `null` ou `{"level_id": str, "queue": [int], "missed": [int], "saved_at": str}` (secção 6.3).
- Invariante: `state["xp"] == soma dos xp_delta do ledger`. Ao ledger só se acrescenta.

### 6.2 API

Mantêm-se com a mesma assinatura: `new_state(now)`, `best_stars`, `is_passed`, `is_unlocked`, `record_result`, `load`, `save`, e a constante `XP_PER_STAR = 10`. Alterações e acrescentos:

- `SCHEMA_VERSION = 2`. **[v4]** Passou a 3, ver o bloco [v4] abaixo.
- `new_state(now)`: devolve o formato acima, vazio, com `weekly = weekly.new_weekly(now.date())`.
- `is_passed(state, level_id)`: `first_passed_at` não é `None` (**alteração**: deixa de depender das estrelas; para as lições o resultado é o mesmo).
- `is_unlocked(levels, state, level_id)`: igual à fase 1 (o primeiro da lista está aberto; os outros exigem o anterior concluído; `KeyError` para id desconhecido). Aplica-se a todos os tipos de nível.
- `record_result(state, level_id, score, earned_stars, now) -> int`: mantida por compatibilidade; equivale a `rewards.record_lesson(...)["xp"]`.
- `migrate(state, now) -> dict`: recebe um estado válido da versão 1 e devolve-o na versão 2: `xp`, `levels`, `ledger` e `created_at` ficam iguais; `world_bosses = {}`; `inventory.cards` = ids dos níveis com `first_passed_at` não nulo, ordenados por `first_passed_at` e, em caso de empate, por id; as outras listas vazias; `active_title = None`; `session = None`; `weekly = weekly.new_weekly(now.date())` (as semanas anteriores não são reconstruídas). Um estado já na versão 2 é devolvido sem alterações.
- `load(path, now) -> (state, warning)`:
  - ficheiro inexistente: estado novo, sem aviso;
  - versão 2 válida: devolvida, sem aviso;
  - versão 1 válida (regras da fase 1): migrada em memória, sem aviso; o ficheiro não é posto de lado nem reescrito (só o próximo `save` o reescreve);
  - tudo o resto (JSON ilegível, outra versão, forma errada): posto de lado como na fase 1, com aviso que contém "corrompido" no nome do ficheiro.
  - Versão 2 válida significa: dicionário; `xp` inteiro (não bool); `levels`, `world_bosses`, `weekly` dicionários; `ledger` lista; `inventory` dicionário com as cinco chaves, todas listas; `session` nulo ou dicionário.
  - **[v2]** Para o jogo nunca rebentar com um ficheiro editado à mão, "válida" exige ainda (nas duas versões, salvo indicação): `schema_version` é o inteiro 1 ou 2 (não bool, não texto); `xp >= 0`; cada valor de `levels` é um dicionário com `best_stars` e `attempts` inteiros (não bool) e `first_passed_at` nulo ou texto; cada elemento do `ledger` é um dicionário com `xp_delta` inteiro (não bool). Só na versão 2: cada valor de `world_bosses` é um dicionário; as cinco listas do inventário só têm textos; `active_title` é nulo ou texto; `weekly` tem todas as chaves de `weekly.new_weekly` com estes tipos: `goal` inteiro (não bool) entre 1 e 21; `freezes`, `streak`, `since_freeze`, `active_weeks` inteiros (não bool) maiores ou iguais a 0; `paused`, `pause_mark`, `repair` bool; `current` texto que `date.fromisoformat` aceita; `levels` lista de textos; `history` lista de dicionários. Um ficheiro que falhe qualquer destas regras é posto de lado com aviso, como um JSON ilegível. `load` nunca levanta exceção por causa do conteúdo do ficheiro.
  - **[v2]** `cyberjogo/cli.py` ganha `state_problem(path: Path) -> str | None`: devolve `None` se o ficheiro de estado puder ser usado, ou uma frase para o jogador se `path` for uma pasta existente ou se a pasta de `path` não existir e não puder ser criada, ou não permitir escrita. Pode criar a pasta; não cria, não renomeia nem apaga mais nada. `cli.run` chama-a antes de `progress.load`; havendo problema escreve `Erro no estado: <frase>` no stderr e devolve 2, sem abrir o jogo e sem traceback.
  - **[v3]** A verificação de escrita de `state_problem` é feita com `os.access(<pasta de path>, ...)` com um modo que inclui `os.W_OK`: se `os.access` devolver `False` para a pasta, há problema (os testes substituem `os.access`, porque as permissões não travam o utilizador root).
  - **[v3]** A lista de regras de "válida" da ronda 1 deixava passar ficheiros que rebentavam mais tarde. Acrescenta-se, nas duas versões: em cada valor de `levels`, `best_stars` está entre 0 e 3, `attempts >= 0`, `best_score` existe e é um número (int ou float, não bool) entre 0 e 1, e `last_played_at` existe e é nulo ou texto. Só na versão 2: cada valor de `world_bosses` tem `delivered_at`, `path`, `grade` e `note`, todos textos; cada elemento de `weekly.history` tem `week` (texto que `date.fromisoformat` aceita), `levels_done` (inteiro, não bool, maior ou igual a 0), `goal` (inteiro, não bool, entre 1 e 21) e `status` (um de `"met"`, `"frozen"`, `"paused"`, `"missed"`, `"repaired"`). `created_at`, o resto do `ledger` e os ids do inventário não são validados (um id desconhecido é ignorado pela interface). "Nunca levanta exceção" inclui um JSON com aninhamento muito profundo (200 000 `[` seguidos): é posto de lado como os outros.

**[v4]** Versão 3 e disposição de 15 níveis. Em tudo o que está acima nesta secção, onde se lê "versão 2" leia-se "versão 3", com estas regras:

- `SCHEMA_VERSION = 3`. `new_state` devolve `schema_version 3`. O formato é o da versão 2 com duas chaves novas em `weekly` (`boss_week` e `idle`, secção 8).
- Porquê uma versão nova: os ids `m01-n003` a `m01-n010` passaram a designar outros níveis, por isso o progresso guardado com a disposição de 10 níveis não pode ser reaproveitado. O jogo não foi publicado; só existem ficheiros de teste.
- `load` com um ficheiro cujo `schema_version` é o inteiro 2: o ficheiro é posto de lado exatamente como um ficheiro corrompido (renomeado, nunca apagado), devolve-se um estado novo, e o aviso contém, além do nome do ficheiro posto de lado (com "corrompido"), as palavras `versão anterior`. Não importa se o resto do ficheiro é válido.
- Versão 1 válida (ficheiros da fase 1, que só tinha os níveis 1 e 2, que não mudaram): continua a ser migrada em memória, sem aviso, agora para a versão 3. `migrate(state, now)` recebe um estado válido da versão 1 e devolve-o na versão 3 (as regras são as de cima, com `weekly = weekly.new_weekly(now.date())`); um estado já na versão 3 é devolvido sem alterações; para qualquer outro `schema_version` levanta `ValueError`. A ordem de `inventory.cards` é por `first_passed_at` e só em caso de empate por id: com `m01-n002` concluído a 1 de dezembro e `m01-n001` a 2 de dezembro, a lista é `["m01-n002", "m01-n001"]`.
- "Válida" na versão 3 exige também que `weekly` tenha `boss_week` e `idle`, ambos bool. As restantes regras de validade ([v2] e [v3]) mantêm-se. O `schema_version` válido é o inteiro 1 ou 3 (não bool, não texto); qualquer outro valor que não seja o inteiro 2 é posto de lado com o aviso habitual.
- Os ficheiros de trabalho e de entrega antigos (`trabalho/`, `entregas/`) não são tocados; os caminhos novos têm ids ou nomes de função diferentes.
- Função nova `all_done(levels: list[Level], state: dict) -> bool`: `True` se a lista não for vazia e todos os níveis estiverem concluídos (`is_passed`); `False` caso contrário. Não altera nada.

### 6.3 Sessão a meio (PRG-05, BOS-04)

```python
def save_session(state, level_id: str, queue: list[int], missed: list[int], now: datetime) -> None
def get_session(state, level: Level) -> dict | None
def clear_session(state) -> None
```

- `queue`: índices (base 0) dos exercícios ainda por resolver, pela ordem em que vão aparecer. `missed`: índices falhados ou saltados pelo menos uma vez. `save_session` substitui qualquer sessão anterior (só há uma) e guarda cópias das listas, com `missed` ordenado.
- `get_session` devolve o dicionário guardado só se for utilizável para este nível: `level_id == level.id`; `queue` e `missed` são listas de inteiros (não bool) dentro de `range(len(level.exercises))`, cada uma sem repetições. A `queue` pode estar vazia (falta só mostrar o resultado). Em qualquer outro caso devolve `None`. Não altera o estado.
- `clear_session` põe `session` a `None`.

## 7. `cyberjogo/rewards.py` (REC-01, REC-02, REC-04)

```python
LESSON_STAR_XP = 10
ZONE_BOSS_XP = 60
ZONE_BOSS_FIRST_TRY_BONUS = 20
WORLD_BOSS_XP = 400
RANKS = ((0, "Estagiário"), (1500, "Analista L1"), (4000, "Analista L2"),
         (7500, "Analista L3"), (10500, "Incident Responder"), (13000, "Arquiteto"))

def rank(xp: int) -> str                           # patente do maior limiar <= xp; ValueError se xp < 0
def next_rank(xp: int) -> tuple[str, int] | None   # (nome, limiar) da patente seguinte; None na última
def lesson_xp(best_stars: int, earned_stars: int) -> int       # max(0, earned - best) * 10
def zone_boss_xp(already_passed: bool, first_attempt: bool) -> int
    # 0 se already_passed; senão 80 se first_attempt; senão 60
def balance(ledger: list[dict]) -> int             # soma dos xp_delta

def record_lesson(state, level_id, score: float, earned_stars: int, now) -> dict
def record_zone_boss(state, level_id, score: float, passed: bool, now) -> dict
def record_world_boss(state, level_id, now, grade: str = "", note: str = "", path: str = "") -> dict
def set_active_title(state, level_id: str | None) -> None      # ValueError se não estiver em inventory.titles
```

Exemplos de patente: `rank(0)` e `rank(1499)` dão "Estagiário"; `rank(1500)` dá "Analista L1"; `rank(13000)` e acima dão "Arquiteto"; `next_rank(0) == ("Analista L1", 1500)`.

As três funções `record_*` devolvem o mesmo dicionário de resultado:

```python
{"xp": int,               # XP ganho nesta chamada
 "passed": bool,          # esta tentativa passou
 "stars": int,            # estrelas desta tentativa (0 nos bosses)
 "first_time": bool,      # o nível ficou concluído pela primeira vez nesta chamada
 "loot": [{"kind": "card" | "tool" | "flag" | "lab_node" | "title", "ref": level_id}],  # só o que é novo
 "rank_before": str, "rank_after": str,
 "week_counted": bool}    # o nível passou a contar para o objetivo desta semana
```

Regras comuns: a entrada do nível é criada se não existir (`best_stars 0`, `best_score 0.0`, `attempts 0`, `first_passed_at None`, `last_played_at None`). Só há lançamento no ledger quando o XP ganho é maior que 0: `{"ts", "event", "ref": level_id, "xp_delta"}`, e `state["xp"]` sobe no mesmo valor. Nenhuma função retira XP, loot ou conclusão (REC-03). Quando a tentativa passa, chama `weekly.add_level(state["weekly"], level_id, now.date())` e o valor devolvido vai para `week_counted`; quando não passa, `week_counted` é `False`.

**`record_lesson`** (evento do ledger: `"level"`, como na fase 1). `earned_stars` tem de ser 0, 1 ou 2 (`ValueError` caso contrário). Passa se `earned_stars >= 1`. `attempts += 1`; `last_played_at = now`; `best_score = max(anterior, round(score, 4))`; XP = `lesson_xp(best_stars anterior, earned_stars)`; `best_stars = max`. Na primeira vez que passa: `first_passed_at = now` e o id entra em `inventory.cards` (loot `card`). Repetir sem melhorar dá 0 XP e nenhum loot. Tabela: 1 estrela 10 XP; 2 estrelas 20 XP no total.

**`record_zone_boss`** (evento `"zone_boss"`). `attempts += 1`; `last_played_at`; `best_score` como acima; `best_stars` fica 0. Se `passed`: XP = `zone_boss_xp(já estava concluído, attempts anterior == 0)`; na primeira vez que passa, `first_passed_at = now` e o id entra em `inventory.tools` e `inventory.flags` (loot `tool` e `flag`, por esta ordem). Se não `passed`: 0 XP, nada muda além de `attempts`, `last_played_at` e `best_score`. Exemplos: passar à primeira dá 80; falhar e depois passar dá 60; repetir depois de concluído dá 0.

**`record_world_boss`** (evento `"world_boss"`): marca o boss de mundo como entregue (BOS-03). Primeira chamada: `state["world_bosses"][level_id] = {"delivered_at": now, "path", "grade", "note"}`; entrada em `levels` com `attempts 1`, `first_passed_at = now`, `last_played_at = now`, `best_score 1.0`; 400 XP; o id entra em `inventory.lab_nodes` e `inventory.titles` (loot `lab_node` e `title`, por esta ordem); `active_title = level_id`. Chamadas seguintes (a nota do tutor chega mais tarde): atualizam `grade`, `note` e `path` com os valores recebidos e `last_played_at`; `delivered_at` não muda; 0 XP; sem loot; `first_time False`; `week_counted False` e `weekly.add_level` não é chamado. `passed` é sempre `True`.

**[v4]** Alterações:

- `record_lesson`: `earned_stars` tem de ser um `int` (não bool) igual a 0, 1 ou 2. `1.0`, `2.0`, `True` e `"1"` levantam `ValueError`, e nesse caso o estado fica exatamente como estava (a validação é feita antes de qualquer alteração).
- `record_world_boss`, primeira chamada: em vez de `weekly.add_level` chama `weekly.add_world_boss(state["weekly"], level_id, now.date())` (secção 8) e o valor devolvido vai para `week_counted`. A entrega de um boss de mundo cumpre assim o objetivo da semana. As chamadas seguintes continuam a não tocar em `weekly`.
- Com o Mundo 1 de 15 níveis, concluir tudo com 2 estrelas e os dois bosses de zona à primeira dá 12 × 20 + 2 × 80 + 400 = 800 XP.

## 8. `cyberjogo/weekly.py` (REC-03)

A semana vai de segunda-feira a domingo e identifica-se pela data da segunda-feira.

```python
DEFAULT_GOAL = 6; MIN_GOAL = 1; MAX_GOAL = 21
MAX_FREEZES = 2; WEEKS_PER_FREEZE = 4; REPAIR_EXTRA = 2

def week_start(day: date) -> date                 # a segunda-feira dessa semana
def new_weekly(today: date) -> dict
def roll(weekly: dict, today: date) -> list[dict]
def add_level(weekly: dict, level_id: str, today: date) -> bool
def set_goal(weekly: dict, goal: int) -> None
def set_paused(weekly: dict, paused: bool, today: date) -> None
def status(weekly: dict) -> dict
```

Formato (`new_weekly`):

```python
{"goal": 6, "paused": False, "freezes": 0,
 "streak": 0,          # semanas cumpridas seguidas
 "since_freeze": 0,    # semanas cumpridas desde o último congelamento ganho
 "active_weeks": 0,    # semanas com pelo menos 1 nível; nunca desce
 "current": "2026-01-05",   # segunda-feira da semana aberta
 "levels": [],         # ids que já contaram na semana aberta (sem repetições)
 "pause_mark": False,  # a pausa esteve ligada em algum momento da semana aberta
 "repair": False,      # a última semana falhada ainda pode ser reparada na semana aberta
 "history": []}        # semanas fechadas: {"week", "levels_done", "goal", "status"}
```

`status` de uma semana fechada: `"met"`, `"frozen"`, `"paused"`, `"missed"` ou `"repaired"`.

**`add_level`**: faz `roll(weekly, today)` primeiro. Se o id já está em `levels` devolve `False`. Senão acrescenta-o e devolve `True`; se era o primeiro nível da semana, `active_weeks += 1`. Um nível conta no máximo uma vez por semana, mesmo repetido; conta também com a pausa ligada.

**`roll`**: fecha, uma a uma, todas as semanas anteriores à semana de `today` e devolve as entradas acrescentadas a `history` (lista vazia se não havia nada a fechar; é idempotente). Se `week_start(today)` for anterior a `current` (relógio recuou) não faz nada. Fechar a semana aberta, com `n = len(levels)` e `g = goal`:

1. Se `n >= g`: se `repair` estiver ligado, então com `n >= g + 2` a entrada mais recente de `history` com status `"missed"` passa a `"repaired"`, e caso contrário `streak = 0`; em ambos os casos `repair = False`. Depois: status `"met"`, `streak += 1`, `since_freeze += 1`; se `since_freeze == 4`, então `since_freeze = 0` e `freezes = min(2, freezes + 1)`.
2. Senão, se `pause_mark`: status `"paused"`. Mais nada muda (`streak` e `repair` ficam como estavam).
3. Senão: se `repair` estiver ligado, `streak = 0` e `repair = False`. Depois, se `freezes > 0`: status `"frozen"` e `freezes -= 1` (o `streak` não muda). Se não: status `"missed"` e `repair = True` (o `streak` fica suspenso até a semana seguinte fechar).
4. Acrescenta a `history` `{"week": current, "levels_done": n, "goal": g, "status": …}`; `current` avança 7 dias; `levels = []`; `pause_mark = paused`.

Exemplo com objetivo 6: quatro semanas com 6 níveis dão `streak 4` e `freezes 1`. Semana seguinte com 0 níveis: `"frozen"`, `freezes 0`, `streak 4`. Outra com 0: `"missed"`, `repair` ligado, `streak 4`. Seguinte com 8 níveis: a falhada passa a `"repaired"`, a semana é `"met"`, `streak 5`. Se em vez de 8 fossem 6 ou 7: `streak` volta a 0 e sobe para 1. Se fossem menos de 6: `streak 0`, `"missed"` de novo.

**`set_goal`**: `ValueError` se `goal` não for inteiro (bool não conta) entre 1 e 21. Vale logo para a semana aberta.

**`set_paused`**: faz `roll` primeiro; guarda `paused`; se `True`, `pause_mark = True`. Desligar a pausa não desliga `pause_mark` da semana aberta.

**`status(weekly)`**: não altera nada (quem chama faz `roll` antes). Devolve `{"week": current, "done": n, "goal": g, "met": n >= g, "repair_target": g + 2 se repair senão None, "paused", "freezes", "streak", "active_weeks"}`.

**[v4]** Decisões do utilizador sobre o ritmo semanal:

- `new_weekly` ganha duas chaves bool, ambas `False` de início: `"boss_week"` (foi entregue um boss de mundo na semana aberta) e `"idle"` (não há nenhum nível por concluir no conteúdo carregado).
- `add_world_boss(weekly, level_id, today) -> bool`: faz o mesmo que `add_level` (incluindo o `roll` inicial e o valor devolvido) e põe `boss_week = True`.
- Entregar um boss de mundo vale o objetivo inteiro dessa semana, e também o alvo de reparação. Ao fechar a semana, a condição do passo 1 passa a ser `n >= g or boss_week`, e a condição de reparação passa a ser `boss_week or n >= g + 2`. No passo 4, `boss_week` volta a `False`. A entrada de `history` não muda de forma (`levels_done` continua a ser `n`). Exemplo com objetivo 6: uma semana só com a entrega de um boss de mundo fecha como `"met"` com `levels_done 1`, e `streak` sobe 1; se a semana anterior era `"missed"` com `repair` ligado, passa a `"repaired"`.
- `set_idle(weekly, idle: bool, today) -> list[dict]`: faz `roll(weekly, today)` primeiro (com o valor antigo de `idle`) e devolve as entradas que esse `roll` fechou; depois guarda `idle = bool(idle)`; se for `True`, `pause_mark = True`. No passo 4 do fecho, `pause_mark` passa a ser `paused or idle`. Assim, as semanas em que não havia nada por concluir e o objetivo não foi cumprido fecham como `"paused"`, sem tocar em `streak` nem em `repair`; desligar `idle` (chegou conteúdo novo) não desliga o `pause_mark` da semana aberta. Quem chama é a interface (secção 9.1); `weekly` continua sem conhecer o conteúdo.
- `status(weekly)` ganha `"boss_week"` e `"idle"`; `"met"` passa a ser `n >= g or boss_week`; `"repair_target"` passa a ser `g + 2` só se `repair` estiver ligado **e** `streak > 0`, senão `None` (com 0 semanas seguidas não há nada a salvar, por isso não se mostra a linha de reparação). O `roll` não muda por causa disto.
- `roll` com `repair` ligado e nenhuma entrada `"missed"` em `history` (ficheiro editado à mão): não há entrada para marcar como reparada; o resto do passo aplica-se como está escrito.
- No texto para o jogador, uma semana com status `"missed"` chama-se "não cumprida", nunca "falhada" (secção 9.3). Os nomes internos não mudam.

## 9. Interface (`cyberjogo/ui/`)

Ficheiros: `ui/app.py` (`GameApp`, `MapScreen`, `InventoryScreen`, `WeeklyScreen`), `ui/lesson.py` (`LessonScreen`, `stars_text`), `ui/worldboss.py` (`WorldBossScreen`). `ui/app.py` importa dos outros dois e volta a exportar `LessonScreen`, `WorldBossScreen` e `stars_text` (o import `from cyberjogo.ui.app import GameApp, LessonScreen, MapScreen` continua a funcionar). `lesson.py` e `worldboss.py` não importam `app.py`; usam `self.app.levels`, `self.app.state`, `self.app.state_path` e `self.app.clock()`.

Os atributos e ids abaixo são a superfície de teste; o aspeto visual é livre.

### 9.1 `GameApp(levels, state, state_path, warning=None)`

- Atributos: `levels`, `state`, `state_path`, `warning`, e `clock`, uma função sem argumentos que devolve um `datetime` (por omissão `datetime.now`). **Todos** os ecrãs obtêm a hora por `self.app.clock()`; os testes substituem-na.
- **[v2]** Atributo `rng`: um `random.Random` (por omissão `random.Random()`, sem semente fixa), usado pelo `LessonScreen` para baralhar as opções; os testes substituem-no. A paleta de comandos do Textual fica desligada (`ENABLE_COMMAND_PALETTE = False`), porque está em inglês.
- **[v2]** Os ecrãs podem voltar a fazer `weekly.roll` quando abrem (uma sessão que atravessa a meia-noite de domingo); gravam só se alguma semana tiver sido fechada.
- Ao arrancar faz `weekly.roll(state["weekly"], clock().date())`; só grava o estado se alguma semana tiver sido fechada. Abre o `MapScreen`.

**[v4]** Gravar sem rebentar e pausa automática:

- `save_state() -> bool` (método de `GameApp`): chama `progress.save(self.state_path, self.state)` (através do módulo, para os testes o poderem substituir). Se correr bem, põe `save_error = None` e devolve `True`. Se levantar `OSError` (disco cheio, permissão retirada, o caminho passou a ser uma pasta), não deixa a exceção sair: guarda em `save_error` uma frase para o jogador que contém `str(state_path)`, mostra-a com `self.notify(..., severity="error")` e devolve `False`. O jogo continua a funcionar com o estado em memória; a gravação seguinte volta a tentar.
- Atributo `save_error: str | None` (de início `None`).
- **Todos** os ecrãs gravam por `self.app.save_state()`; nenhum chama `progress.save` diretamente. Uma falha ao gravar nunca muda a fase de um ecrã nem impede o jogador de continuar.
- `sync_week() -> bool`: faz `closed = weekly.set_idle(state["weekly"], progress.all_done(levels, state), clock().date())` e devolve `True` se alguma semana foi fechada ou se o valor de `idle` mudou. Não grava.
- Ao arrancar, em vez do `weekly.roll` simples: `if self.sync_week(): self.save_state()`. O mesmo sempre que o `MapScreen` abre ou volta a ficar à frente. O `LessonScreen` (no fim, depois de `rewards.record_*`) e o `WorldBossScreen` (depois de `record_world_boss`) chamam `self.app.sync_week()` antes de gravarem. Com um estado novo e níveis por fazer nada muda, por isso nada é gravado ao arrancar.

### 9.2 `MapScreen` (PRG-01)

- `#summary` (`Static`) e atributo `summary: str` com o mesmo texto simples. Contém: a patente (`rewards.rank`), o XP, o que falta para a patente seguinte, níveis concluídos `c/t`, a semana no formato `Semana: <feitos>/<objetivo>` (por exemplo `Semana: 3/6`), o número de congelamentos, o total de semanas ativas, a palavra `Pausa` quando a pausa está ligada, o título ativo quando existe, e o aviso (`warning`) quando existe.
- `#levels` (`OptionList`): uma linha de cabeçalho por mundo (`Mundo N · nome` de `WORLD_NAMES`) e por zona (`Zona N`, `model.zone_number`), como opções desativadas com ids `world-<N>` e `zone-<N>`; uma opção por nível com `id = level.id`, desativada se o nível estiver bloqueado. A linha do nível mostra o número, o título, o tipo (Lição, Boss, Boss de mundo) e o estado: estrelas se for uma lição concluída, `✔` se for um boss concluído, `▶` disponível, `–` bloqueado. **[v2]** O nível com uma sessão a meio utilizável (`progress.get_session`) tem ainda o texto `a meio` na sua linha.
- Ao abrir e ao regressar de outro ecrã, o mapa é redesenhado e fica realçado o primeiro nível disponível e ainda não concluído (ou o primeiro nível, se não houver nenhum).
- Teclas: setas e `enter` (abre `LessonScreen(level)` para `lesson` e `zone_boss`, `WorldBossScreen(level)` para `world_boss`); `i` abre `InventoryScreen`; `s` abre `WeeklyScreen`; `q` sai. **[v6]** As setas param em todas as linhas de nível, bloqueadas ou não, e saltam só os cabeçalhos (bloco v6).

**[v4]** Acrescentos ao mapa:

- `summary` contém `objetivo cumprido` quando `weekly.status(...)["met"]` é verdadeiro (inclui a semana em que se entregou um boss de mundo), `Pausa automática` quando `idle` está ligado (com uma frase a dizer que não há níveis por concluir e que as semanas não contam como não cumpridas), e o texto de `app.save_error` enquanto não for `None`. O `summary` nunca contém `falh`.
- Aviso antes de perder uma sessão a meio. Atributo `pending_level: str | None` (de início `None`). Quando existe uma sessão a meio utilizável de um nível A (`progress.get_session`) e o jogador faz `enter` noutra lição ou boss de zona B: à primeira vez nenhum ecrã é aberto, `pending_level = B.id`, e o `summary` passa a conter o título de A e as palavras `Enter outra vez` (responder a uma pergunta de B apaga a sessão de A). Um segundo `enter` com B realçado abre B e põe `pending_level = None`. Mudar o realce para outro nível põe `pending_level = None` e retira o aviso. Abrir o próprio nível A, ou um boss de mundo, não tem aviso.
- Cada linha de nível cabe em 76 colunas com os títulos do Mundo 1 (aspeto, não testado).

### 9.3 `InventoryScreen` e `WeeklyScreen`

- `InventoryScreen`: atributo `text: str` com tudo o que mostra. Secções: cartões de consulta (título do nível e `reference`), ferramentas (`boss.tool` e a pasta `workspace.tool_dir`), flags (`boss.flag`), laboratório (`boss.lab_node`), títulos (`boss.title`, com o ativo assinalado). Ids que não existam no conteúdo carregado são ignorados. `escape` volta ao mapa.
- `WeeklyScreen`: atributo `text: str`; mostra objetivo, feitos esta semana, alvo de reparação quando existe, congelamentos, semanas seguidas, total de semanas ativas e estado da pausa. Teclas: `a` aumenta o objetivo em 1, `d` diminui em 1 (nos limites não faz nada), `p` liga ou desliga a pausa, `escape` volta ao mapa. Cada alteração grava o estado de imediato.

**[v4]** Alterações:

- `InventoryScreen`: por baixo de cada cartão de consulta aparecem as ligações do nível (`label` e `url` de cada uma), para se poderem voltar a ver sem repetir a lição (LIC-06).
- `WeeklyScreen`, teclas: `+` ou seta para a direita aumentam o objetivo em 1; `-` ou seta para a esquerda diminuem em 1 (nomes das teclas no Textual: `plus`, `right`, `minus`, `left`). As teclas `a` e `d` deixam de fazer alguma coisa. `p` e `escape` não mudam. O ecrã grava por `app.save_state()`.
- `WeeklyScreen`, texto: uma semana fechada com status `"missed"` aparece como `não cumprida`. O texto do ecrã nunca contém `falh` (nem "falhada", nem "falhou", nem "falhar"). A linha de reparação começa por `Reparação` e só existe quando `status["repair_target"]` não é `None`; contém esse número. Quando `status["met"]` é verdadeiro o texto contém `objetivo cumprido`, e quando isso se deve a `boss_week` diz que a entrega do boss de mundo valeu o objetivo da semana (contém `boss de mundo`). Quando `idle` está ligado contém `Pausa automática`.

### 9.4 `LessonScreen(level)`: lições e bosses de zona

Atributos: `level`; `phase` em `"card"`, `"question"`, `"feedback"`, `"done"`; `queue: list[int]`; `missed: set[int]`; `shown_items` (como na fase 1); `code_path: Path | None` (ficheiro do exercício `code` em curso, `None` nos outros); `last_report: RunReport | None` (última execução do exercício em curso); `hints_shown: int` (pistas já pedidas no exercício em curso); `outcome: dict | None` (o que `rewards.record_*` devolveu, depois de terminar).

Widgets: os da fase 1 (`#where`, `#title`, `#body`, `#feedback`, `#options`, `#answer`, `#hint`) e `#paste` (`TextArea`) para colar o resultado das missões.

Fluxo geral, igual ao da fase 1: cartões (`enter` avança), perguntas, feedback (`enter` avança), resultado (`enter` volta ao mapa). Um exercício falhado volta ao fim da fila e conta como falhado à primeira. `escape` sai para o mapa em qualquer fase.

Tipos da fase 1: sem alterações, exceto o seguinte. **[v2]**

- Opções baralhadas (`choice`): cada vez que uma pergunta `choice` é mostrada, as opções aparecem numa ordem tirada de `self.app.rng` (por exemplo `rng.sample(range(n), n)`). Atributo novo `shown_options: tuple[int, ...]`: os índices originais das opções pela ordem em que estão em `#options` (a opção na posição `p` é `exercise.options[shown_options[p]]`); é `()` nos outros tipos. A correção compara o índice original: escolher a posição `p` está certo se `shown_options[p] == exercise.answer`. No `truefalse` a ordem é fixa (Verdadeiro, Falso). O texto "Resposta certa" continua a mostrar o texto da opção certa.
- Sem resposta acidental: quando aparece uma pergunta `choice` ou `truefalse`, nenhuma opção está realçada (`#options.highlighted is None`), também ao retomar uma sessão. `enter` sem opção realçada não faz nada (continua em `"question"`, nada é registado). A primeira seta para baixo realça a primeira opção.
- No feedback de uma resposta errada (tipos da fase 1) aparece também a resposta que o jogador deu (o texto da opção escolhida ou o texto escrito), antes da resposta certa.
- Quando o texto de um cartão não cabe no ecrã, `#hint` diz que as setas ou PgDn mostram o resto (aspeto livre, não testado).

Exercício `code`:

- Ao mostrar a pergunta: `code_path = workspace.code_file(state_path, level, índice)`, `runner.ensure_file(code_path, exercício)`; o ecrã mostra o enunciado e o caminho do ficheiro. `hints_shown = 0`, `last_report = None`.
- `f4`: abre o ficheiro no editor. Usa `runner.editor_command(code_path, os.environ)`; se houver comando, suspende a aplicação e corre-o; se não houver, ou se suspender não for possível, mostra o caminho e pede para o abrir à mão. Nunca rebenta.
- `f5`: corre `runner.run_checks` e guarda em `last_report`. Se passou: fase `"feedback"` com "Certo." e a explicação. Se não passou: continua na fase `"question"` e mostra em `#feedback` cada check com o nome, se passou ou falhou e o `detail` (ou a `message` em caso de `timeout` ou `error`). Pode repetir-se sem limite e **não conta como falha**.
- `f2`: mostra a pista seguinte (`hints_shown += 1`, no máximo `len(hints)`); as pistas já pedidas continuam visíveis. Sem penalização. Nunca é mostrada uma solução (COD-05).
- `f8`: salta o exercício: conta como falhado (`missed`), vai para o fim da fila, fase `"feedback"` com a indicação de que volta no fim. A explicação e a solução não são mostradas. **[v5]** O segundo salto do mesmo exercício tira-o da fila (bloco v5).

Exercício `mission`:

- O ecrã mostra o enunciado e o alvo permitido (`target`), sempre visível.
- Com `patterns`: `#paste` visível e com o foco. `f5` valida `grading.grade(exercício, texto de #paste)`. Texto vazio: nada acontece. Certo: fase `"feedback"`. Errado: continua em `"question"` com uma mensagem em `#feedback`; pode repetir-se, não conta como falha.
- Com `confirm`: sem `#paste`; `f5` confirma (`grade(exercício, True)`) e passa a `"feedback"`.
- `f2` e `f8` como em `code`.

`f2`, `f4`, `f5` e `f8` não fazem nada fora das situações descritas.

**[v2]** `f4` com editor configurado: se o comando não puder ser lançado (programa inexistente, `OSError`) ou a suspensão não for possível, o ecrã continua a funcionar na mesma fase e mostra em `#feedback` o caminho do ficheiro (`str(code_path)` ou o ficheiro de entrega). Se a variável existir mas não puder ser dividida (`shlex.split` levanta `ValueError`, por exemplo aspas por fechar), `runner.editor_command` devolve `None` e o ecrã trata o caso como "sem editor". Ao passar para outro exercício `code` ou `mission`, `hints_shown` volta a 0 e `last_report` a `None`.

**[v3]** Precisões da ronda 2 (o texto exato é livre salvo onde se diz o contrário):

- Missão com `patterns`, `f5` com `#paste` vazio ou só com espaços: a fase, a fila, `missed` e o texto de `#feedback` ficam exatamente como estavam (não aparece a mensagem de "colagem errada"); o `#hint` pode dizer para colar primeiro o resultado. Do mesmo modo, `enter` numa pergunta `choice` ou `truefalse` sem opção realçada pode fazer o `#hint` pedir para escolher primeiro com as setas.
- Exercício `code` cujo ficheiro desapareceu enquanto o exercício estava aberto: `f4` e `f5` voltam a criá-lo com o `starter` (`runner.ensure_file`) antes de agir. Nesse caso `f5` não corre os testes: o ficheiro volta a existir com o conteúdo do `starter`, `last_report` e a fase ficam como estavam, e `#feedback` contém a palavra `criado` e `str(code_path)`.
- No feedback de uma resposta errada a um exercício `order`, "a resposta que o jogador deu" são os itens pela ordem que o jogador indicou (não os algarismos escritos).
- Depois de uma validação falhada numa missão, o enunciado (com o comando a copiar) continua visível: o ecrã não desloca o texto para o fim.
- O ecrã de missão não deve partir em duas linhas, num terminal de 80 colunas, uma linha de comando com 64 caracteres ou menos (ver a regra das missões na secção 10): se for preciso, a caixa `#paste` fica mais baixa em terminais baixos para não aparecer barra de deslocamento ao lado do enunciado.
- Resultado de uma lição: enquanto a revisão espaçada não existir, uma linha diz que a terceira estrela vem da revisão, que ainda não está disponível. A frase sobre a segunda estrela não promete o que o tamanho do nível não permite: quando `total - 1` acertos à primeira não chegam a 90%, diz que a segunda estrela exige acertar tudo à primeira.
- Nos textos `Semana: <feitos>/<objetivo>` o formato não muda; a palavra que vier a seguir concorda com o objetivo (`nível` quando o objetivo é 1).

Guardar a meio (PRG-05): sempre que o ecrã entra na fase `"feedback"` (resposta certa, errada ou exercício saltado) faz `progress.save_session(state, level.id, queue, missed, now)` e `progress.save`. Antes da primeira resposta nada é gravado (sair nos cartões não cria ficheiro nem entradas em `levels`). Ao abrir um nível para o qual `progress.get_session` devolve uma sessão, o ecrã retoma: `queue` e `missed` vêm da sessão e começa diretamente na fase `"question"`, sem cartões (ou termina logo, se a fila estiver vazia). Sair com `escape` mantém a sessão.

Fim: `score = grading.ratio(total - len(missed), total)`.

- Lição: `outcome = rewards.record_lesson(state, level.id, score, grading.stars(score), now)`.
- Boss de zona: `outcome = rewards.record_zone_boss(state, level.id, score, score >= grading.PASS_RATIO, now)`.

Depois `progress.clear_session`, `progress.save`, fase `"done"`. O resultado mostra: acerto à primeira, estrelas (lições), XP ganho, o loot novo (o cartão de consulta com o seu texto; a flag e o nome da ferramenta no boss), a subida de patente quando `rank_after != rank_before`, o estado da semana, e as ligações do nível (LIC-06). Quando não passa, diz o que faltou. **[v2]** Em concreto, o texto do resultado contém: `outcome["rank_after"]` quando a patente subiu; `Semana: <feitos>/<objetivo>` com os valores depois de registar; quando não passa, a percentagem mínima (`70%`) e nenhuma ligação "para aprofundar" (essas só aparecem quando passa). Num boss de zona que passa sem ser à primeira tentativa, uma linha diz que o bónus de 20 XP é só para a primeira tentativa.

**[v4]** Alterações da ronda de correções. Os testes de interface passam a correr também num terminal de 80x24 (`run_test(size=(80, 24))`), incluindo a missão de rede real do nível 14.

Superfície nova:

- `#scroll` (`VerticalScroll`): a zona de texto que contém `#title`, `#body` e `#feedback`. "Visível" quer dizer, abaixo, dentro da área de `#scroll` que está no ecrã: para um widget `w`, `scroll.region.y <= w.region.y < scroll.region.bottom`.
- `#target` (`Static`): fica fora de `#scroll`, entre `#where` e `#scroll`. Só está visível (`display == True`) durante a pergunta de uma missão, e nesse caso contém o texto de `exercise.target`. Como não está na zona de deslocamento, o alvo permitido fica sempre no ecrã (MIS-03), em qualquer tamanho de terminal a partir de 80x24.
- Atributos novos: `card_index: int` (base 0, o cartão mostrado na fase `"card"`) e `checks_running: bool` (há uma execução de testes em curso).

Missões:

- Validação falhada (`f5` com texto que não cumpre os padrões): `#feedback` começa por `Ainda não é isto` e a sua primeira linha fica visível. Se o enunciado e a mensagem couberem os dois, o texto não é deslocado (`scroll.scroll_y == 0`), como já mandava a [v3]. Se não couberem (terminal baixo, enunciado comprido), ganha a mensagem: o texto desloca-se o mínimo necessário para a primeira linha de `#feedback` ficar visível, e o `#hint` diz que PgUp volta ao enunciado. A regra [v3] "o ecrã não desloca o texto" fica limitada ao caso em que tudo cabe.
- Quando `#paste` tem texto, o `#hint` mostra quantas linhas foram coladas, `N linhas coladas` com `N = len(texto.splitlines())` (`1 linha colada` para uma), e deixa de dizer `Cola primeiro`. Atualiza-se sempre que o texto de `#paste` muda.

Texto que não cabe:

- Nas fases `"card"` e `"question"`, sempre que o texto de `#scroll` não cabe (`scroll.max_scroll_y > 0`), o `#hint` contém `PgDn`. Isto é reavaliado depois de cada alteração do texto (pergunta nova, pista pedida, relatório, mensagem). Na fase `"question"`, quando tudo cabe, o `#hint` não contém `PgDn`. `PgDn` e `PgUp` deslocam o texto mesmo com o foco em `#paste` ou em `#answer`.

Exercício `code`:

- Depois de um `f5` que não passa, a primeira linha de `#feedback` fica visível, e para cada check falhado `#feedback` contém o nome, a chamada (`result.call`) e o `detail`. Exemplo de uma linha: `is_valid_ipv4(' 1.2.3.4')` seguido de `esperado False, obtido True`.
- O ecrã do exercício (em `#body`) diz que o que o código escreve com `print()` não é mostrado pelo jogo, e sugere experimentar o ficheiro no próprio terminal. O texto contém `print()`.
- `f5` não bloqueia a interface. `runner.run_checks` (chamado através do módulo, `runner.run_checks(...)`) corre num worker do Textual em thread (`self.run_worker(..., thread=True)`), para os testes poderem esperar com `await app.workers.wait_for_complete()`. Enquanto corre: `checks_running == True`, o `#hint` contém `A correr`, outro `f5` é ignorado, e `escape`, `f2` e `f8` funcionam. Quando termina, já no ciclo de eventos: `checks_running = False` e segue-se o que a secção já descreve (`last_report`, feedback ou relatório). Se, entretanto, o jogador saiu do ecrã ou desse exercício (`escape`, `f8`), o resultado é deitado fora: nada é registado e nada rebenta. **[v6]** Nesse caso, e ao sair do jogo, a execução é cancelada e o processo filho é terminado logo (bloco v6).
- A suspensão para o editor (`f4`) é feita com `with self.app.suspend():` (os testes substituem `app.suspend` por um gestor de contexto vazio).

Cartões, retoma e resultado:

- Na fase `"card"`, a seta para a esquerda (`left`) volta ao cartão anterior (`card_index -= 1`); no primeiro cartão não faz nada. `enter` continua a avançar. O `#hint` di-lo quando há cartão anterior.
- Ao retomar uma sessão a meio, o `#where` da primeira pergunta mostrada contém `A retomar`.
- Exercício `order`: o ecrã usa `grading.parse_order`, que agora aceita `2431` (secção 3).
- Resultado: as ligações do nível (LIC-06) aparecem também quando a tentativa não passa (revoga a regra [v2] "nenhuma ligação"); o resto do texto do resultado falhado mantém-se (contém `70%`).
- Gravação: o ecrã grava sempre por `self.app.save_state()`. Se a gravação falhar, a fase avança na mesma (a resposta conta em memória). No fim, depois de `rewards.record_*`, chama `self.app.sync_week()` antes de gravar.
- Aspeto, não testado: num enunciado comprido de `code` ou `mission` só o primeiro parágrafo fica a negrito.
- Texto exato das linhas sobre a segunda e a terceira estrela: livre e não testado, além do que a [v3] já diz.

### 9.5 `WorldBossScreen(level)` (BOS-02, BOS-03)

- Atributos: `level`; `phase` em `"open"`, `"done"`; `delivery_path: Path`; `outcome: dict | None`.
- Ao abrir: `delivery_path = workspace.delivery_file(state_path, level)` e `delivery.write_delivery(delivery_path, level)`. Mostra o enunciado, os critérios, o caminho do ficheiro de entrega e, se já foi entregue, a data.
- **[v3]** Widget `#feedback` (`Static`), onde aparece o caminho do ficheiro de entrega quando `f4` não consegue abrir o editor (secção 9.4).
- Campos `#grade` e `#note` (`Input`), opcionais, preenchidos com os valores guardados quando já houve entrega.
- `f5`: `outcome = rewards.record_world_boss(state, level.id, now, grade=<#grade>, note=<#note>, path=str(delivery_path))`, grava o estado, fase `"done"` e mostra o resultado (XP, nó do laboratório, título). Serve tanto para marcar como entregue como para atualizar a nota mais tarde.
- `f4`: abre o ficheiro de entrega no editor (mesma regra do `code`).
- `enter` na fase `"done"` e `escape` em qualquer fase voltam ao mapa. `escape` na fase `"open"` não regista nada.
- **[v2]** `grade` e `note` são passados sem espaços nas pontas (`.strip()`). Como os campos vêm preenchidos com os valores guardados, uma chamada posterior substitui sempre `grade`, `note` e `path` pelos valores recebidos (leitura literal da secção 7). O ecrã pode mostrar os cartões do nível antes do enunciado. Quando o boss já foi entregue, o texto do ecrã contém a data de entrega (os primeiros 10 caracteres de `delivered_at`, `AAAA-MM-DD`) e as instruções falam em guardar a nota e o comentário, não em entregar de novo.

**[v4]** Alterações:

- Os campos `#grade` e `#note` só são mostrados quando o boss já estava entregue ao abrir o ecrã. Antes da entrega têm `display == False` (não há nota de um trabalho que ainda não foi entregue) e a primeira entrega regista `grade ""` e `note ""`.
- Confirmação quando o ficheiro de entrega não tem resposta. Atributo `confirm_pending: bool` (de início `False`). Na fase `"open"` de um boss ainda não entregue, `f5` verifica o ficheiro de entrega: se não existir, ou se o seu texto for igual a `delivery.delivery_text(level)` (comparando os dois com `.strip()`), e `confirm_pending` for `False`, nada é registado: `confirm_pending = True` e `#feedback` passa a conter `F5 outra vez` (o ficheiro ainda não tem resposta; carregar de novo marca como entregue na mesma). O `f5` seguinte regista a entrega. Se o ficheiro já foi alterado, o primeiro `f5` regista logo.
- Depois de `rewards.record_world_boss`, o ecrã chama `self.app.sync_week()` e grava por `self.app.save_state()`. O resultado da primeira entrega contém `Semana: <feitos>/<objetivo>` e `objetivo cumprido`, e diz que a entrega de um boss de mundo vale o objetivo da semana.
- A suspensão para o editor é feita com `with self.app.suspend():`, como no `LessonScreen`.

## 10. Conteúdo do Mundo 1

**[v4]** Secção reescrita na ronda de correções: o Mundo 1 passa de 10 para 15 níveis. As regras das rondas anteriores que se mantêm estão aqui com os números novos; as que saíram estão na lista final.

Ficheiros `conteudo/mundo-01/nivel-NNN.toml`, ids `m01-nNNN`, `world = 1`, `NNN` de 001 a 015.

| N | Tipo | Tema | Origem | Tópico do roadmap (`roadmap`) | Obrigatório |
| --- | --- | --- | --- | --- | --- |
| 1 | lesson | O que há dentro de um computador | igual | Computer Hardware Components | não muda |
| 2 | lesson | Ligações sem fios | igual | Connection Types and their function | não muda |
| 3 | lesson | Ligações com fios e portas físicas | antigo 4 | Connection Types and their function | |
| 4 | lesson | O teu primeiro script (aquecimento de código) | novo | Python (**[v5]**) | pelo menos 1 `code`, fácil |
| 5 | zone_boss | Junta os níveis 1 a 4 | antigo 5, adaptado | Fundamental IT Skills | 8 a 12 exercícios, pelo menos 1 `code` |
| 6 | lesson | Bits, bytes e unidades | antigo 3, primeira metade | Fundamental IT Skills | |
| 7 | lesson | Hexadecimal | antigo 3, segunda metade | Fundamental IT Skills | **[v6]** `code` com a função `is_hex_text` (era `byte_to_hex`) |
| 8 | lesson | Método de diagnóstico de problemas | antigo 6 | OS-Independent Troubleshooting | |
| 9 | lesson | Diagnóstico na prática: que máquina é esta e o que está a correr | antigo 7, primeira metade | OS-Independent Troubleshooting | pelo menos 1 `mission` com `patterns`; **[v6]** `code` com a função `byte_to_hex` |
| 10 | zone_boss | Junta os níveis 6 a 9 | novo (herda do antigo 5 as perguntas de unidades e hexadecimal e o `normalise_mac`) | Fundamental IT Skills | 8 a 12 exercícios, `code` com a função `normalise_mac` |
| 11 | lesson | Diagnóstico na prática: logs e espaço em disco | antigo 7, segunda metade | OS-Independent Troubleshooting | pelo menos 1 `mission` com `patterns` |
| 12 | lesson | Suites de produtividade e contas na cloud | antigo 8 | Understand Basics of Popular Suites | |
| 13 | lesson | Redes: endereços IPv4, router e NAT | antigo 9, primeira metade | Basics of Computer Networking | `code` com a função `is_valid_ipv4` |
| 14 | lesson | Redes: DNS e testar a tua rede | antigo 9, segunda metade | Basics of Computer Networking | a missão de rede (ver abaixo) |
| 15 | world_boss | Inventário e plano de diagnóstico do teu computador | antigo 10 | Fundamental IT Skills | |

Porquê esta ordem: as duas lições de ligações ficam seguidas; o primeiro exercício `code` (nível 4) é trivial e serve para aprender o ciclo editor, F5, relatório; o boss 5 só pede código ao alcance de quem fez o nível 4; `byte_to_hex` vem no nível 7 (**[v6]** passa para o nível 9, para o nível 7 ficar com um só exercício de código e caber em 10 a 15 minutos) e o `normalise_mac`, o exercício de código mais difícil até aí, passa para o boss 10, depois do hexadecimal; as lições de redes ficam com um exercício prático cada.

### 10.1 Regras gerais

- Cada lição tem 2 a 4 cartões e 4 a 8 exercícios, `reference` não vazio e pelo menos uma ligação. Cada cartão tem no máximo 130 palavras (`len(text.split())`) e fica por um conceito (LIC-01).
- Cada lição tem no máximo 2 exercícios práticos (`code` e `mission` somados), para caber em 10 a 15 minutos. A duração não é testada diretamente; testam-se estas regras.
- Cada `explanation` do Mundo 1 tem no máximo 80 palavras. O pormenor a mais vai para o `reference` ou para as ligações.
- Os níveis 1 e 2 não mudam em nada (decisão do utilizador).
- As missões só pedem ações no computador do próprio jogador (ou no seu router); todas têm `target`.
- As flags dos dois bosses de zona são diferentes.
- Cada `code` e cada missão com `patterns` tem ficheiro de solução (secção 2.4), com o id e a posição novos; os ficheiros de solução da disposição antiga são apagados. O `starter` de um `code` não passa os seus checks.
- Como as opções `choice` são baralhadas, nenhuma opção pode referir-se à posição de outra ("as duas anteriores", "todas as acima", "nenhuma das anteriores").
- Nos níveis 3 a 14 em conjunto, os exercícios `truefalse` têm pelo menos 40% de respostas `true` e pelo menos 40% de `false`.
- Nas missões que pedem para correr Python, o próprio enunciado diz que o comando pode ser `python3`, `python` ou `py`. No enunciado de uma missão, cada linha que começa (ignorando espaços) por `python3 ` tem no máximo 64 caracteres, contando a linha inteira, com os espaços iniciais.
- Pistas das missões com `patterns` (COD-05, MIS-02): nenhuma pista, nem o enunciado, pode conter um texto que a própria missão aceite. `grading.grade(exercício, pista)` é falso para cada pista, e `grading.grade(exercício, enunciado)` também. As pistas descrevem a forma do resultado ("começa por Windows-, Linux- ou macOS-, seguido da versão"; "uma linha só com algarismos") sem darem um exemplo completo.
- Onde aparecer `resolvectl` num cartão, `reference`, enunciado, pista, explicação ou enunciado de boss, aparece no mesmo texto a alternativa `/etc/resolv.conf`. A regra não abrange opções, respostas nem critérios.
- Sem travessões; português europeu; termos técnicos em inglês.

### 10.2 Exercícios `code`

- Nenhum argumento de nenhum check do Mundo 1 contém caracteres que não sejam ASCII (decisão do utilizador: os casos de classes de algarismos Unicode saem dos checks, porque nenhum cartão os ensina). A armadilha de `isdigit()` pode ser referida numa explicação, como curiosidade.
- Nível 4 (aquecimento): pelo menos um `code`; cada `code` deste nível tem no máximo 8 checks (**[v5]**; eram 6) e pelo menos uma pista, e resolve-se com uma ou duas linhas (uma conta, ou um `if`). Um cartão explica como funcionam os exercícios de código no jogo (o ficheiro, F4, F5, o relatório, as pistas) e outro diz o que os exercícios de código do jogo assumem: Python básico (funções, `if`, ciclos, textos). As ligações do nível incluem o tutorial oficial, com um url começado por `https://docs.python.org/3/tutorial`.
- Nível 5 (boss): o seu `code` usa só o que o nível 4 praticou e os temas dos níveis 1 a 3. Não pede hexadecimal nem unidades, que só vêm na zona 2.
- Nível 7 (**[v6]** agora nível 9), `byte_to_hex`: além de casos como 0, 10, 16, 171 e 255, há checks com argumento único 222, 156, 71 e 35 (esperado `"de"`, `"9c"`, `"47"`, `"23"`), para todos os dígitos hexadecimais serem exercitados.
- Nível 10, `normalise_mac`, esperado `""` para os argumentos únicos: `"00:1a:2b:3c:4d:5e:6f"`, `"000:1a:2b:3c:4d:5e"`, `"0:01a:2b:3c:4d:5e"`, `"+a:1a:2b:3c:4d:5e"`, `""`, `"00:1a:2b:3c:4d: e"` (espaço dentro de um grupo) e `"00:1a:2b:3c:4d:5e\n"` (mudança de linha no fim). A primeira pista é uma pergunta que não nomeia métodos; os métodos (`lower`, `replace`, `split`) só são nomeados a partir da segunda.
- Nível 13, `is_valid_ipv4`, esperado `false` para os argumentos únicos: `"1.2.3.4.5"`, `" 1.2.3.4"`, `"1_0.2.3.4"`, `"-1.2.3.4"`, `""`, `"1.2.3."`, `"1.2.3.4 "`, `"1.2.3.4\n"`, `"1.2.3.256"` e `"10.300.0.1"` (o intervalo 0 a 255 é verificado em todas as posições). O enunciado deixa de prometer a rejeição de algarismos de outros alfabetos e diz que os testes não os usam. **[v6]** O enunciado é encurtado (no máximo 120 palavras e 4 exemplos, bloco v6); os checks não mudam.

### 10.3 Lições e missões concretas

- Nível 7: um cartão ensina a regra posicional (ler um número binário de 4 bits e um hexadecimal de 2 dígitos); há pelo menos um exercício `short` cujo enunciado contém um número binário de 8 bits escrito como dois grupos de 4 (`[01]{4} ?[01]{4}`) e cuja lista de respostas aceites contém esse valor em hexadecimal com dois dígitos (com `normalise`).
- Um cartão do nível 8, 9 ou 11 diz onde ficam os logs do sistema e contém `journalctl` e `Visualizador de Eventos`.
- Nível 12: o exercício `short` sobre a autenticação com mais de um fator (aquele cujas respostas incluem `MFA`) aceita também `2FA`, `2SV`, `verificação em dois passos`, `verificação em duas etapas`, `autenticação em dois fatores`, `two-step verification`, `two step verification` e `2-step verification` (com `normalise`). O enunciado não diz "sigla".
- Nível 14: um cartão fala de endereço IP, default gateway e servidores DNS, com os comandos por sistema operativo; um cartão contém `ping` e `nslookup` e ensina a separar "sem ligação" de "DNS avariado" (**[v5]** três testes, ver o bloco v5: ping ao default gateway, ping a um IP público, depois resolver um nome).
- Missão de rede: é a única missão com `patterns` do nível 14 cujo enunciado contém `ipconfig`. Pede só a linha do endereço IPv4 da interface usada (o default gateway e os servidores DNS ficam para o boss de mundo). O enunciado traz ele próprio os comandos por sistema, contém `WSL` (quem usa WSL2 corre `ipconfig /all` no PowerShell do Windows) e tem no máximo 90 palavras, para caber num terminal de 80x24. `grading.grade` dá errado para cada um destes textos: `127.0.0.1`, `    inet 127.0.0.1/8 scope host lo`, `999.999.999.999`, `255.255.255.0`; e dá certo para cada um destes: `    inet 192.168.1.23/24 brd 192.168.1.255 scope global wlan0`, `   IPv4 Address. . . . . . . . . . . : 192.168.1.23(Preferred)`, `   Endereço IPv4. . . . . . . . . . : 10.0.0.5`, `	inet 172.20.3.4 netmask 0xffff0000 broadcast 172.20.255.255` (este último começa por um carácter de tabulação).
- Nível 15 (boss de mundo): tudo o que pede foi ensinado antes ou vem com um ponto de partida no enunciado. O enunciado contém `ipconfig`, `ip addr`, `WSL` (quem usa WSL2 faz o inventário no Windows anfitrião), `GiB` (a capacidade do armazenamento em GB e em GiB, com a diferença explicada: usa o nível 6), `getent passwd` e `dscl` (pontos de partida para as contas locais em Linux e macOS, ao lado do `net user` do Windows). As referências a números de níveis usam a numeração nova.

### 10.4 Regras das rondas anteriores que saíram

- [v3] O check de `is_valid_ipv4` com `"١.2.3.4"` e a pista obrigatória que nomeia `isdigit()`: revogados (ver 10.2).
- [v2] e [v3] As regras que referiam os níveis 3, 5, 7, 9 e 10 pela numeração antiga: substituídas pelas de cima.

## 11. Por fazer depois desta fase

**[v8]** Em curso: o protótipo do raid jogável (bloco v8). Depois de o jogador o jogar e de se ler o resumo do registo, decide-se se a economia, a loja, o equipamento e as lanes se constroem por cima. Fora do protótipo: ver V8.13.

**[v7]** Em curso: a experiência da consola de SOC (níveis 1, 2 e boss 5 no formato `case`; bloco v7). Depois de o jogador a jogar e de se ler o resumo do registo (`--resumo-registo`), decide-se se o Mundo 2 é escrito neste formato. Feito no bloco v7 e retirado das listas de baixo: ver a teoria durante os exercícios e ao retomar (só nos níveis `case`, com `F1` ou `Ctrl+R`); duração estimada no mapa (só onde o nível tem `minutes`). Continua por fazer: aplicar o formato aos outros níveis; confirmar no Windows Terminal do jogador os caracteres e as cores (`--teste-glifos`).

**[v6]** Feito na terceira ronda de correções e retirado das listas de baixo: as setas do mapa param nos níveis bloqueados; sair de um exercício ou do jogo termina o processo do código do jogador; o `byte_to_hex` passou do nível 7 para o nível 9 e o enunciado do `is_valid_ipv4` foi encurtado. Continua por fazer: medir a duração real dos níveis com um jogador (as estimativas vêm de contagens de palavras e de tipos de exercício); duração estimada por nível no mapa; os restantes pendentes de `docs/pendentes-fase2.md`.

**[v4]** Feito nesta ronda e retirado das listas de baixo: confirmação antes de marcar o boss de mundo como entregue (quando o ficheiro não tem resposta); aviso antes de começar outro nível com uma sessão a meio. Continua por fazer, da ronda de correções: mostrar de facto o stdout do jogador (hoje o ecrã só avisa que não é mostrado); ver os cartões durante os exercícios; uma sessão a meio por nível; duração estimada no mapa; confirmar em máquinas reais a saída dos comandos de Windows e macOS das missões e os 26 endereços das ligações; ponteiros de uma linha para os temas do roadmap que o Mundo 1 não cobre (periféricos, fibra, redes móveis, bandas de WiFi, traceroute, LibreOffice, switches, LAN e WAN, topologias, TCP/IP, subnetting); variantes de resposta nos níveis 1 e 2, que não mudam por decisão do utilizador.

**[v3]** Da revisão da ronda 2: ver a teoria (cartões ou cartão de consulta) durante os exercícios e ao retomar uma lição; segunda tecla para F2, F4, F5 e F8 (há terminais que apanham as teclas de função); duração estimada por nível no mapa e mais exercícios de aplicação nos níveis 1 e 2 (hoje fixos); pausa antes de o segundo `enter` fechar o ecrã de resultado; isolar o processo do código do jogador num grupo de processos próprio; fibra ótica, ligações móveis e dispositivos de entrada e saída no conteúdo; LibreOffice.

**[v2]** Uma sessão a meio por nível (hoje só há uma, e começar outro nível apaga-a); recomeçar uma lição a meio; confirmação antes de marcar o boss de mundo como entregue; mostrar o stdout do jogador nos exercícios `code`; escolha do título ativo no inventário; patente máxima só alcançável com a terceira estrela. Revisão espaçada e terceira estrela; bloqueio de 3 revisões depois de falhar um boss de zona; estatísticas e exportação; aviso dos 90 minutos; loja; mundos 2 a 10.
