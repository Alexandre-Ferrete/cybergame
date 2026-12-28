# Jogo de aprendizagem de cibersegurança: análise e requisitos

Versão 0.4. Todas as decisões da secção 10 estão tomadas. As fases 1 e 2 estão implementadas. Na ronda de correções da fase 2 o Mundo 1 passou de 10 para 15 níveis.

## 1. Resumo

Um jogo local, em Python, para um só jogador, que percorre o roadmap de cibersegurança do roadmap.sh em níveis curtos. Mistura a progressão do Clicker Heroes (níveis simples, um boss a cada 5) com o formato do Duolingo (pouca teoria, prática imediata). O jogo dá a teoria e corrige sozinho o que é objetivo; o que exige avaliação humana é enviado ao tutor, e o jogo regista apenas que foi entregue.

**Estimativa: 255 níveis em 10 mundos**, cerca de 118 horas, ou perto de 7 meses a 4 horas por semana.

## 2. Análise da ideia

### O que a ideia tem de bom

- **Sessões curtas.** Com 3 a 5 horas por semana, níveis de 10 a 15 minutos cabem em qualquer intervalo.
- **Prática imediata.** Cada bloco de teoria é seguido de perguntas ou código, o que fixa melhor do que ler ou ver vídeos.
- **Progresso visível.** Um mapa de níveis mostra onde estás, coisa que um guia em texto não faz.
- **Divisão clara do trabalho.** O jogo corrige o que tem resposta certa; o tutor avalia o que pede juízo.

### Riscos, e como os tratar

| Risco | Tratamento |
| --- | --- |
| Construir o jogo passa a ser a desculpa para não estudar | Primeiro só o motor e o Mundo 1 (versão mínima). O resto do conteúdo entra mundo a mundo |
| Escrever 200 lições é muito trabalho | O conteúdo vive em ficheiros de texto separados do código, e é produzido à medida que avanças |
| Perguntas de escolha múltipla ensinam a reconhecer, não a fazer | Os bosses são sempre de fazer: código, comandos reais, texto escrito |
| Cibersegurança é prática, e um jogo de texto fica-se pela teoria | Níveis de "missão" mandam-te ao terminal real e validam o resultado; os bosses de mundo são projetos |
| Só Python limita o que se pratica | Python cobre redes, criptografia, logs e automação. Comandos de sistema e ferramentas entram nas missões, fora do jogo |
| Passar bosses de tutor "à confiança" permite avançar sem aprender | Aceite por decisão tua. O jogo guarda a data e a nota do tutor, para ficar o registo |

## 3. Estrutura do jogo

### Hierarquia

- **Mundo:** uma grande área do roadmap (10 no total).
- **Zona:** 5 níveis seguidos, sempre 4 lições e 1 boss.
- **Nível de lição:** 10 a 15 minutos. Dois a quatro cartões de teoria curtos, depois 4 a 8 exercícios, dos quais no máximo 2 práticos (código ou missão).
- **Boss de zona:** 30 a 45 minutos. Um desafio que junta os 4 níveis anteriores, corrigido pelo jogo.
- **Boss de mundo:** o último boss de cada mundo. Um trabalho de 3 a 6 horas que usa tudo o que veio antes, avaliado pelo tutor.

### Tipos de exercício

| Tipo | O que pede | Quem corrige |
| --- | --- | --- |
| Escolha múltipla, verdadeiro/falso | Escolher a resposta | Jogo |
| Ordenar | Pôr passos em ordem (por exemplo o aperto de mão TCP) | Jogo |
| Associar | Ligar pares (porta e serviço) | Jogo |
| Preencher | Completar um comando ou uma linha de código | Jogo |
| Resposta curta | Escrever um valor (um IP de broadcast, um hash) | Jogo |
| Snippet de Python | Implementar uma função curta, verificada por testes | Jogo |
| Missão | Correr algo no teu terminal e colar o resultado | Jogo, por padrão no texto |
| Entrega ao tutor | Texto ou projeto mais trabalhoso | Tutor, fora do jogo |

### Fluxo dos bosses avaliados pelo tutor

1. O jogo mostra o enunciado e os critérios de avaliação.
2. O jogo gera um ficheiro de entrega com o enunciado e espaço para a tua resposta.
3. Envias-me o ficheiro ou o repositório, e eu avalio e comento.
4. No jogo, marcas o boss como entregue (e, se quiseres, o resultado) e avanças.

## 4. Quantos níveis

Parti dos 302 tópicos do roadmap. Juntei os pequenos (por exemplo as oito variantes de phishing dão dois níveis) e desdobrei os grandes (subnetting e permissões de Linux precisam de vários). A contagem é uma estimativa minha, a afinar quando o conteúdo for escrito.

| # | Mundo | Secção do roadmap | Níveis | Lições | Bosses de zona | Boss de mundo |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Fundamentos de TI | Fundamental IT Skills | 15 | 12 | 2 | 1 |
| 2 | Sistemas operativos e linha de comandos | Operating Systems | 30 | 24 | 5 | 1 |
| 3 | Redes | Networking Knowledge | 45 | 36 | 8 | 1 |
| 4 | Ferramentas de rede e diagnóstico | Troubleshooting e Incident Response Tools | 20 | 16 | 3 | 1 |
| 5 | Conceitos de segurança e criptografia | Security Skills and Knowledge | 30 | 24 | 5 | 1 |
| 6 | Ataques | Attack Types, OWASP | 40 | 32 | 7 | 1 |
| 7 | Defesa, deteção e resposta | Hardening, logs, IR, forense | 40 | 32 | 7 | 1 |
| 8 | Cloud | Cloud Skills and Knowledge | 15 | 12 | 2 | 1 |
| 9 | Normas, equipas e rumo | Frameworks, compliance, certificações | 10 | 8 | 1 | 1 |
| 10 | Final | Tudo | 10 | 8 | 1 | 1 |
| | **Total** | | **255** | **204** | **41** | **10** |

### Bosses de mundo propostos

| Mundo | Boss |
| --- | --- |
| 1 | Inventário e plano de diagnóstico do teu computador |
| 2 | Script de auditoria de permissões e utilizadores |
| 3 | Scanner de portas TCP (o que já tens a meio) |
| 4 | Sniffer de pacotes e análise de uma captura |
| 5 | Cofre de palavras-passe com hash e *salt*, mais explicação escrita |
| 6 | Aplicação web vulnerável: explorar, corrigir e documentar |
| 7 | Analisador de logs e plano de resposta a um incidente |
| 8 | Auditoria de permissões num cenário de cloud |
| 9 | Plano pessoal de 6 meses e escolha de rumo |
| 10 | Projeto final: laboratório completo, atacado e defendido por ti |

### Tempo

| Parte | Quantidade | Duração | Total |
| --- | --- | --- | --- |
| Lições | 204 | 12 min | 41 h |
| Bosses de zona | 41 | 40 min | 27 h |
| Bosses de mundo | 10 | 5 h | 50 h |
| **Total** | **255** | | **cerca de 118 h** |

A 4 horas por semana são cerca de 30 semanas, ou 7 meses. Os bosses de mundo são quase metade do tempo: é aí que está a prática a sério.

## 5. Requisitos funcionais

### Progressão

| ID | Requisito |
| --- | --- |
| PRG-01 | O jogo mostra um mapa com os mundos, as zonas e os níveis, e o estado de cada um: bloqueado, disponível, concluído. |
| PRG-02 | Um nível só fica disponível quando o anterior está concluído. |
| PRG-03 | A cada 5 níveis há um boss. O último boss de cada mundo é o boss de mundo. |
| PRG-04 | Um nível concluído pode ser repetido em qualquer altura. |
| PRG-05 | O progresso é guardado automaticamente depois de cada exercício, e sobrevive a fechar o jogo a meio. |

### Lições

| ID | Requisito |
| --- | --- |
| LIC-01 | Cada lição começa com cartões de teoria curtos, um conceito por cartão. |
| LIC-02 | A seguir vêm exercícios dos tipos da secção 3. |
| LIC-03 | Depois de cada resposta, o jogo diz se está certa e mostra uma explicação. |
| LIC-04 | Um exercício falhado volta a aparecer no fim da lição. |
| LIC-05 | A lição fica concluída com uma percentagem mínima de exercícios resolvidos, à primeira ou não (70%). |
| LIC-06 | Cada lição indica o tópico do roadmap e as ligações de documentação e vídeo, para aprofundar. |

### Código

| ID | Requisito |
| --- | --- |
| COD-01 | Nos snippets, o jogo cria um ficheiro com o esqueleto da função e abre-o no teu editor. |
| COD-02 | O jogo corre testes sobre o ficheiro e mostra quais passaram e quais falharam. |
| COD-03 | O teu código corre num processo separado, com tempo limite, para um ciclo infinito não bloquear o jogo. |
| COD-04 | Os snippets usam só a biblioteca padrão de Python. |
| COD-05 | O jogo nunca mostra a solução. Mostra pistas, pedidas uma a uma. |

### Missões

| ID | Requisito |
| --- | --- |
| MIS-01 | Uma missão descreve uma tarefa a fazer fora do jogo (por exemplo correr um comando). |
| MIS-02 | O jogo valida o resultado colado por padrões no texto, ou aceita a tua confirmação quando não há forma de validar. |
| MIS-03 | Toda a missão de rede indica o alvo permitido: a tua máquina ou o teu laboratório. |

### Bosses

| ID | Requisito |
| --- | --- |
| BOS-01 | Um boss de zona junta os conceitos dos 4 níveis anteriores num desafio maior, corrigido pelo jogo. |
| BOS-02 | Um boss de mundo mostra o enunciado e os critérios de avaliação, e gera o ficheiro de entrega. |
| BOS-03 | O boss de mundo fica concluído quando o marcas como entregue. O jogo guarda a data e, opcionalmente, a nota e os comentários do tutor. |
| BOS-04 | Os bosses não têm limite de tempo, e podem ser interrompidos e retomados. |

### Revisão

| ID | Requisito |
| --- | --- |
| REV-01 | O jogo guarda a data em que cada lição passada volta e as perguntas que já fez. |
| REV-02 | Existe um modo de revisão que volta a perguntar cada lição ao fim de 3, 10 e 30 dias ([revisao-espacada.md](revisao-espacada.md)). |
| REV-03 | O hub de cada área diz quantas lições há para rever, ou a data da próxima. |

### Conteúdo

| ID | Requisito |
| --- | --- |
| CNT-01 | O conteúdo vive em ficheiros de texto, separados do código do jogo, um por nível. |
| CNT-02 | Acrescentar um nível não obriga a mexer no código. |
| CNT-03 | Ao arrancar, o jogo valida os ficheiros de conteúdo e indica o ficheiro e o campo com erro. |
| CNT-04 | Cada nível referencia o tópico do roadmap.sh a que corresponde. |

### Estatísticas e recompensas

| ID | Requisito |
| --- | --- |
| EST-01 | O jogo mostra níveis concluídos, tempo total, acerto por mundo e tópicos mais falhados. |
| EST-02 | O jogo exporta um resumo do progresso em texto, para colares no diário ou me enviares. |
| REC-01 | O jogo atribui estrelas, XP e *loot* por nível, segundo a tabela da secção 8. |
| REC-02 | Repetir um nível só paga a diferença para o melhor resultado guardado. |
| REC-03 | O jogo acompanha um objetivo semanal, com congelamentos e modo de pausa. Nunca retira XP nem *loot*. |
| REC-04 | Não há recompensas aleatórias, tabelas classificativas nem notificações. |

## 6. Requisitos não funcionais

| ID | Requisito |
| --- | --- |
| NF-01 | Python 3.11 ou mais recente. |
| NF-02 | Corre sem ligação à internet. As ligações externas são só referências. |
| NF-03 | A interface usa a biblioteca Textual, instalada por `pip` num ambiente virtual. A lógica e os snippets usam só a biblioteca padrão. |
| NF-04 | Funciona no Ubuntu (WSL2) e no Windows. |
| NF-05 | O estado é guardado num único ficheiro local, fácil de copiar para backup. |
| NF-06 | Um ficheiro de estado corrompido não faz o jogo rebentar: é posto de lado e o jogo avisa. |
| NF-07 | A lógica (progressão, correção, recompensas) é feita de funções puras, com testes `unittest`. |
| NF-08 | Arranca em menos de 2 segundos. |
| NF-09 | Os exercícios nunca pedem ações contra sistemas de terceiros. |

## 7. Arquitetura proposta

```text
jogo/
├── __main__.py        # ponto de entrada
├── cli.py             # argumentos e arranque
├── content.py         # carrega e valida os ficheiros de conteúdo
├── model.py           # mundo, zona, nível, exercício
├── progress.py        # estado do jogador, desbloqueio, guardar e ler
├── grading.py         # correção de cada tipo de exercício (funções puras)
├── runner.py          # corre os snippets do jogador num processo separado
├── spaced.py          # revisão com intervalos crescentes
├── rewards.py         # recompensas (secção 8)
└── ui/                # a interface em Textual, isolada do resto
conteudo/
├── mundo-01/
│   ├── nivel-001.toml
│   └── ...
└── ...
tests/
```

Escolhas técnicas e porquê:

- **Conteúdo em TOML.** Lê-se com `tomllib`, da biblioteca padrão, e aguenta bem texto de várias linhas.
- **Estado em JSON** para a versão mínima; `sqlite3` se as estatísticas crescerem.
- **Interface em Textual, isolada numa pasta.** Dá cores, painéis e um mapa navegável com as teclas. Como a lógica não depende dela, pode ser testada sem interface e trocada mais tarde.
- **Snippets com `subprocess`.** O código do jogador corre à parte, com tempo limite.

## 8. Recompensas

Proposta feita a partir da pesquisa do agente. Os valores são um ponto de partida e não foram testados em jogo.

### O que a pesquisa diz

| Conclusão | Consequência para o jogo |
| --- | --- |
| Recompensas tangíveis e esperadas reduzem a motivação intrínseca (Deci, Koestner e Ryan, 1999) | As recompensas informam sobre a tua competência; não são um pagamento |
| Pontos e níveis, sozinhos, aumentam a quantidade de trabalho mas não a motivação (Mekler et al., 2017) | O XP existe, mas não é o centro |
| Medalhas e gráficos de desempenho aumentam a sensação de competência (Sailer et al., 2017) | Estrelas por nível e mapa de progresso |
| Uma sequência quebrada desmotiva, menos se puder ser reparada (Silverman e Barasch, 2023) | Ritmo semanal, reparável, em vez de sequência diária |
| A prática espaçada melhora a retenção (Cepeda et al., 2006) | A revisão dá a terceira estrela |
| O gasto em caixas aleatórias está associado a jogo problemático (Zendle e Cairns, 2018) | Nada de recompensas sorteadas |

Limites da pesquisa: os artigos foram confirmados pelos resumos, não pelo texto integral. As páginas do blogue do Duolingo e da wiki do Clicker Heroes não puderam ser abertas, por isso o que se diz sobre esses dois jogos vem de fontes secundárias e de memória.

### Mecânicas propostas

1. **Estrelas de mestria**, de 0 a 3 por nível. Medem a qualidade, não a quantidade.
2. **XP e patente**, com patentes inspiradas num centro de operações de segurança: Estagiário, Analista L1, Analista L2, Analista L3, Incident Responder, Arquiteto.
3. ***Loot* útil e garantido.** Cada lição dá um cartão de consulta; cada boss de zona guarda o teu script numa caixa de ferramentas e devolve uma *flag* ao estilo CTF; cada boss de mundo acrescenta um nó ao diagrama do teu laboratório.
4. **Ritmo semanal**, com congelamentos e modo de pausa.
5. **Revisão espaçada**, que é a única via para a terceira estrela.

Fica de fora, por agora, a moeda com loja: é a mecânica mais dispensável e a que mais trabalho dá a equilibrar. Pode entrar mais tarde.

### Tabela de recompensas

| Evento | Estrelas | XP | *Loot* |
| --- | --- | --- | --- |
| Lição com 70% ou mais resolvido | 1 | 10 | Cartão de consulta |
| Lição com tudo resolvido e, no máximo, uma falha à primeira | 2 | mais 10 | |
| Revisão acertada com intervalo de 10 ou mais dias (e uma máquina, nas lições que as têm) | 3 | mais 10 | |
| Boss de zona | | 60, mais 20 se for à primeira | Script na caixa de ferramentas e *flag* |
| Boss de mundo entregue ao tutor | | 400 | Nó do laboratório e título |
| Sessão de revisão concluída | | conta uma vez por semana para o objetivo semanal | |

Total: cerca de 13 400 XP, dos quais 6 120 em lições, 3 280 em bosses de zona e 4 000 em bosses de mundo. Patentes aos 0, 1 500, 4 000, 7 500, 10 500 e 13 000 XP.

### Regras contra o abuso

- Repetir um nível paga só a diferença para o melhor resultado guardado; um nível já dominado dá 0.
- As revisões só pagam quando estão vencidas.
- Falhar um boss de zona obriga a 3 revisões antes de nova tentativa.
- Os saldos calculam-se a partir de um registo de eventos a que só se acrescenta.

### Regras contra o esgotamento

- Objetivo semanal escolhido por ti; por omissão, 6 níveis por semana.
- Um congelamento ganho a cada 4 semanas cumpridas, no máximo 2, aplicado automaticamente.
- Uma semana não cumprida repara-se com 2 níveis extra na seguinte. O jogo diz "não cumprida", nunca "falhada", e só fala em reparação quando há semanas seguidas a salvar.
- Entregar um boss de mundo vale o objetivo inteiro dessa semana.
- Quando não há nenhum nível por concluir, a semana fica em pausa automaticamente.
- Modo de pausa para férias, sem penalização.
- O ecrã destaca o total de semanas ativas, que nunca desce.
- Depois de 90 minutos seguidos, o jogo sugere parar. Não há bónus por maratona.

### O que tem de ser guardado

| Entidade | Campos principais |
| --- | --- |
| Perfil | versão do formato, data de criação, XP, objetivo semanal, pausa, congelamentos, título ativo |
| Nível | tipo, melhor número de estrelas, melhor pontuação, tentativas, primeira conclusão, última vez jogado, tempo gasto |
| Boss de mundo | data de entrega, caminho do trabalho, nota do tutor |
| Revisão | nível, intervalo (1, 3, 10 ou 30 dias), data em que vence, perguntas já feitas, máquina por resolver |
| Inventário | cartões, ferramentas, *flags*, títulos, nós do laboratório |
| Semana | níveis feitos, sessões, minutos, cumprida, congelamento usado, reparada |
| Registo | data, evento, referência, variação de XP |

### Fontes

1. Deci, Koestner e Ryan (1999), *Psychological Bulletin*: https://pubmed.ncbi.nlm.nih.gov/10589297/
2. Sailer e Homner (2020), *Educational Psychology Review*: https://link.springer.com/article/10.1007/s10648-019-09498-w
3. Mekler et al. (2017), *Computers in Human Behavior*: https://glassmanlab.seas.harvard.edu/annotated_works/mekler17.pdf
4. Sailer, Hense, Mayr e Mandl (2017), *Computers in Human Behavior*: https://opus.bibliothek.uni-augsburg.de/opus4/frontdoor/index/index/docId/109059
5. Silverman e Barasch (2023), *Journal of Consumer Research*: https://udspace.udel.edu/items/42ce576b-8e1f-429a-8541-e29e48dbcfbb
6. Zendle e Cairns (2018), *PLOS ONE*: https://eprints.whiterose.ac.uk/139116/
7. Cepeda et al. (2006), *Psychological Bulletin*: https://pubmed.ncbi.nlm.nih.gov/16719566/

## 9. Fases de construção

| Fase | Conteúdo | Critério de saída |
| --- | --- | --- |
| 0 | Decisões fechadas | Secção 10 sem perguntas por responder |
| 1 | Motor mínimo: carregar conteúdo, lição com escolha múltipla e resposta curta, guardar progresso | Consegues jogar 2 níveis de teste do princípio ao fim |
| 2 | Snippets de Python, bosses de zona, mapa | Mundo 1 jogável (15 níveis) |
| 3 | Bosses de mundo com entrega ao tutor, revisão, estatísticas | Mundo 1 concluído por ti, com o primeiro boss avaliado |
| 4 | Recompensas | Secção 8 implementada |
| 5 | Conteúdo dos mundos 2 a 10, um de cada vez | Cada mundo fica pronto antes de lá chegares |

## 10. Decisões

### Tomadas

| Decisão | Escolha |
| --- | --- |
| Interface | Terminal rica, com Textual |
| Quem constrói | O Claude escreve o motor e o conteúdo |
| Língua do conteúdo | Português, com os termos técnicos em inglês |
| Limite de tempo nos bosses de zona | Sem limite |
| Tamanho do Mundo 1 | 15 níveis em 3 zonas (lições 1 a 4, boss 5; lições 6 a 9, boss 10; lições 11 a 14, boss de mundo 15), para cada lição caber em 10 a 15 minutos |
| Soluções de referência | Ficam em `conteudo/mundo-XX/solucoes/`; o jogo nunca as lê nem mostra |
| Relatório dos testes de código | Mostra, por teste falhado, a chamada feita, o esperado e o obtido, e a linha do ficheiro nas exceções; o jogo avisa que o `print()` não é mostrado |

### Tomadas (recompensas)

| Decisão | Escolha |
| --- | --- |
| Moeda e loja | Ficam para mais tarde |
| Objetivo semanal | Medido em níveis; por omissão, 6 por semana. A entrega de um boss de mundo vale o objetivo inteiro da semana; sem níveis por concluir, a semana fica em pausa |
| Semana que não chega ao objetivo | Chama-se "não cumprida", nunca "falhada"; sem linha de reparação quando não há semanas seguidas |
| Terceira estrela | Só pela revisão espaçada, com intervalo de 10 dias ou mais |
| Narrativa | Sem narrativa por agora |
| Recompensas aleatórias, tabelas classificativas, notificações | Não |
