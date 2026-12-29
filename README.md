# Cyberjogo

Jogo local, em Python, para aprender por níveis, seguindo os roadmaps do roadmap.sh. É um só jogo com várias áreas: Cibersegurança, DevOps, Back end e Front end, e lugar guardado para AI Engineer. Cada área é feita de capítulos. Os comuns fazem-se uma só vez, contam em todas as áreas que os pedem e podem ser saltados. Um só jogador, sem ligação à internet.

Estado: Cibersegurança e DevOps têm o Mundo 1 completo, com 15 níveis em 3 zonas (12 lições, 2 bosses de zona e 1 boss de mundo), um raid e a revisão de turno. Os capítulos comuns são dez. O primeiro, "Do zero", é para quem nunca tocou na área: 8 lições curtas, sem instalar nada. Os outros nove (Linux, Redes, Servidores web e correio, Infraestrutura como código e Kubernetes, Observar e recuperar, Cloud e virtualização, Defesa e resposta, Normas, equipas e rumo, Plataformas e entrega) têm 90 níveis em 18 zonas, com 261 [máquinas ou redes verdadeiras](docs/laboratorio.md) para arranjar. O que cada roadmap já tem no jogo está em [docs/roadmap.md](docs/roadmap.md).

## Instalar

Precisa de Python 3.11 ou mais recente. Os comandos correm na pasta do repositório.

1. Cria primeiro o ambiente virtual:

   ```bash
   python3 -m venv .venv
   ```

2. Instala as dependências no ambiente:

   ```bash
   .venv/bin/pip install -r requirements.txt
   ```

3. Arranca o jogo com o Python do ambiente:

   ```bash
   .venv/bin/python -m cyberjogo
   ```

No Windows (PowerShell), os comandos 2 e 3 são `.venv\Scripts\pip install -r requirements.txt` e `.venv\Scripts\python -m cyberjogo --web`.

### Quando falta o ensurepip (Debian e Ubuntu)

Se o primeiro comando responder que o ambiente virtual não foi criado porque o `ensurepip` não está disponível, falta o pacote `python3-venv` da versão de Python que estás a usar. Vê a versão e instala o pacote correspondente, por exemplo para o Python 3.12:

```bash
python3 --version
sudo apt install python3.12-venv
```

Troca `3.12` pela versão que o primeiro comando mostrar (a própria mensagem de erro costuma dizer o nome certo do pacote). Depois apaga a pasta `.venv` que ficou a meio e repete o passo 1:

```bash
rm -rf .venv
python3 -m venv .venv
```

### WSL2: ambiente virtual no sistema de ficheiros do Linux

No WSL2, um ambiente virtual criado no sistema de ficheiros do Linux (por exemplo em `~/.venvs/cyberjogo`) é muito mais rápido, a criar, a instalar e a arrancar, do que um criado em `/mnt/c/...`. O repositório pode ficar onde está; só o ambiente vai para a pasta do Linux. Na pasta do repositório:

```bash
python3 -m venv ~/.venvs/cyberjogo
~/.venvs/cyberjogo/bin/pip install -r requirements.txt
~/.venvs/cyberjogo/bin/python -m cyberjogo --web
```

Nesse caso, nos comandos deste ficheiro, troca `.venv/bin/` por `~/.venvs/cyberjogo/bin/`.

### Docker, para as máquinas dos capítulos comuns

Os níveis dos capítulos comuns acontecem em máquinas Linux que o jogo cria e apaga. Para isso é preciso o Docker; o resto do jogo funciona sem ele. No WSL2 com Ubuntu:

```bash
sudo apt update
```

```bash
sudo apt install docker.io docker-buildx
```

```bash
sudo usermod -aG docker $USER
```

O `docker-buildx` é preciso para preparar a máquina: sem ele, só o capítulo "Do zero" se faz até ao fim.

O último comando deixa o teu utilizador usar o Docker sem `sudo`. Quem está nesse grupo tem, na prática, poderes de administrador dentro do WSL. Para ter efeito, fecha o WSL, a partir do PowerShell, e volta a abri-lo:

```powershell
wsl --shutdown
```

Confirma com `docker run --rm hello-world`. Se responder que não consegue ligar ao Docker, arranca-o com `sudo service docker start`. O Docker Desktop, com a integração com o WSL ligada, também serve, e já traz o buildx.

No primeiro nível, o jogo pede para preparar a máquina: descarrega cerca de 1,1 GB e ocupa cerca de 3,8 GB. Volta a pedir quando uma versão nova do jogo muda a máquina, e apaga a anterior. Os níveis de Kubernetes precisam de 1 GB de memória livre.

## Jogar no browser

```bash
.venv/bin/python -m cyberjogo --web
```

Abre o endereço que aparece no terminal (`http://localhost:8765`). Com `--web 9000` usa outra porta. No WSL2, abre o mesmo endereço no browser do Windows.

O menu tem **Iniciar**, **Personagens** e **Sair**. Iniciar mostra o teu personagem, com os atributos de cada área ([docs/ficha.md](docs/ficha.md)), que podes personalizar em 13 partes, do sexo à roupa, e um livro que ganha uma página por cada nível que abres. "Jogar" entra na área; "← Personagem" volta. Sair fecha o jogo todo, como Ctrl+C no terminal.

Em **Personagens**, cada pessoa que usa o computador tem a sua personagem e o seu progresso ([docs/personagens.md](docs/personagens.md)). O que já tinhas jogado é da primeira.

Dentro de cada área, o jogo é um turno de trabalho: num SOC em Cibersegurança, numa equipa de operações em DevOps.

- **Manual** (tecla `M`): a teoria do nível, para consultares quando quiseres. Nos bosses traz também os cartões das lições da zona.
- **Intro de cada nível**: 2 a 4 imagens curtas, uma ideia em cada uma. Enter ou → avança, ← volta e `S` salta tudo. Ficam no manual, em "Em imagens". Se tens um nível a meio, voltas direto ao ticket.
- **Máquinas avariadas** (capítulos comuns): um terminal verdadeiro ao lado dos objetivos. Podes fazer o que quiseres lá dentro. F5 verifica, sem penalização; F2 dá uma pista; F6 passa do terminal para os botões e volta; "Recomeçar" dá-te uma máquina nova. Ctrl+Shift+C copia e Ctrl+Shift+V cola.
- **Roadmap**: na ficha de cada área, o mapa dos tópicos do roadmap.sh, com os que já aprendeste, os que já praticaste e os que o jogo ainda não tem.
- **Bosses de zona**: a barra de integridade mostra quantas falhas à primeira ainda cabem antes de perderes o bónus. Não há limite de tempo.
- **Código**: escreves no browser e o jogo grava sozinho no ficheiro do exercício. F5 testa, F2 dá uma pista, F8 adia. Se editares o mesmo ficheiro noutro editor, o jogo pergunta antes de escrever por cima.
- **Revisão de turno** (protótipo): um colega fechou tickets sozinho. Vês a evidência e o relatório dele, aprovas ou apontas a linha errada, e dizes se tens a certeza (+2 ou −2) ou se estás na dúvida (+1 ou 0). Cada ronda mistura 5 relatórios de níveis que já passaste e abre a partir de 5 disponíveis (níveis 1 e 2). O manual só abre depois de decidires. Não dá XP.
- **Revisão espaçada**: cada lição passada volta ao fim de 3, 10 e 30 dias, com perguntas que vão mudando. São até 5 de cada vez, de memória, em poucos minutos; dizes se tens a certeza e o manual só abre depois. Quando há algo para rever, o hub mostra "Rever agora". Nunca bloqueia nem tira nada.
- **Simulações Red Team**: o raid. Não dá XP nem mexe no progresso.

Não abras o jogo duas vezes ao mesmo tempo: cada um lê o progresso ao arrancar e grava por cima do outro.

**Segurança.** O jogo corre o código Python que escreves, por isso o servidor escuta só em `127.0.0.1`, recusa outros `Host`, exige um token novo em cada arranque e só aceita pedidos vindos da própria página. Nada é carregado da internet, com uma exceção: a preparação da máquina dos laboratórios, que só começa quando carregas no botão. Outros programas ou utilizadores da mesma máquina conseguem abrir a página: não o uses num computador partilhado.

Os ficheiros estão em `cyberjogo/web/`: `game.py` (adaptador sobre a lógica), `server.py` (FastAPI e segurança), `templates/` e `static/`. As personagens e falas de cada área estão em `conteudo/<área>/narrativa.toml`.

## Regras do jogo

### Níveis

- Um nível passa com pelo menos 70% dos exercícios resolvidos, à primeira ou não. Num boss, o exercício de código tem de ficar resolvido. A segunda estrela pede tudo resolvido e, no máximo, uma falha à primeira. A terceira ganha-se na [revisão espaçada](docs/revisao-espacada.md).
- Nas respostas escritas não contam as maiúsculas, os espaços a mais, os acentos nem a pontuação no fim.
- Um exercício falhado volta no fim do nível, até acertares. Um exercício prático que saltes duas vezes fica por resolver e já não volta, para nunca prender o nível.
- **Seguir em frente** deixa um nível por concluir, sem estrelas nem XP, e abre o seguinte. Podes voltar a ele quando quiseres. O projeto final de um capítulo só abre com os outros níveis todos concluídos.
- Nas máquinas, no código e nas missões podes verificar as vezes que quiseres: só saltar conta como falha. Uma máquina pode ser adiada uma vez sem contar, e as que já resolveste não se repetem quando voltas a um nível por passar. O jogo nunca mostra a solução, só pistas. No capítulo de Linux, depois da última pista há um caso parecido, resolvido.
- O progresso é guardado depois de cada resposta. Se saíres a meio, o nível continua onde ficou.
- **Boss de zona** (de 5 em 5 níveis): junta as 4 lições anteriores. O bónus de 20 XP é só para quem passa à primeira tentativa sem deixar a integridade chegar a zero.
- **Boss de mundo** (nível 15 de Cibersegurança e de DevOps): um trabalho maior, que entregas num ficheiro e é avaliado fora do jogo. Depois podes voltar lá para guardar a nota e o comentário.

| Nível | XP | Loot |
| --- | --- | --- |
| Lição | 10 por estrela | cartão de consulta |
| Boss de zona | 60, mais 20 se passar à primeira tentativa | ferramenta e flag |
| Boss de mundo | 400 | nó do laboratório e título |

A terceira estrela de uma lição pede uma resposta certa numa revisão com 10 dias ou mais de intervalo e, nas lições com máquinas, arranjar outra vez uma delas, nova e sem pistas. Dá os mesmos 10 XP, uma só vez. Os bosses não têm revisão.

Repetir um nível só paga a diferença para o melhor resultado. Não há recompensas aleatórias, e nada do que ganhaste é retirado.

### Objetivo semanal

A semana vai de segunda-feira a domingo. O objetivo é de 6 níveis e pode ser mudado (de 1 a 21).

- Entregar um boss de mundo cumpre o objetivo da semana inteira.
- A cada 4 semanas cumpridas ganhas um congelamento (máximo 2), que protege uma semana não cumprida.
- Uma semana não cumprida pode ser reparada na seguinte, fazendo o objetivo mais 2 níveis ou entregando um boss de mundo.
- Quando não há nenhum nível por concluir, as semanas ficam em pausa sozinhas.
- Uma semana não cumprida nunca retira XP nem o que já ganhaste.

### O raid (protótipo)

Em vez de responderes a perguntas, ages por turnos sobre uma rede simulada. Escolhes 2 controlos e, em cada turno, gastas pontos de ação a investigar ou a conter. O jogo só diz se decidiste bem no fim, com a linha do tempo. O perfil muda a cada raid terminado. Não há sorte nem tempo real, e não fica guardado se saíres a meio.

### Onde ficam os ficheiros

O progresso é separado: `~/.cyberjogo-base/` nos capítulos comuns, `~/.cyberjogo/` em Cibersegurança e `~/.devopsjogo/` em DevOps. Para experimentar sem mexer no teu, usa `--estados PASTA`. Em cada pasta:

```text
~/.cyberjogo/
├── progresso.json
├── exercicios.json                                 # resultados por exercício, para a ficha
├── eventos.jsonl                                   # registo de eventos
├── trabalho/<id do nível>/ex03_nome_da_funcao.py   # o teu código, um ficheiro por exercício
└── entregas/<id do nível>.md                       # entregas dos bosses de mundo
```

As outras personagens têm o mesmo em `~/.cyberjogo-base/jogadores/jogador-2/<área>/`, `jogador-3/`, etc.

O jogo nunca apaga nem substitui estes ficheiros (ao registo de eventos só acrescenta linhas).

### Registo de eventos

Para medir a experiência, o jogo escreve um registo local no ficheiro `eventos.jsonl`, ao lado do ficheiro de progresso (por exemplo `~/.cyberjogo/eventos.jsonl`). Cada linha é um evento em JSON, e o jogo só acrescenta linhas.

- Guarda: o instante de cada evento; o arranque do jogo; a entrada e a saída de cada nível (id do nível, formato, se foi retomado); cada ecrã mostrado (cartão, palpite, pergunta, feedback, perguntas finais, resultado, referência) e a sua posição; cada decisão (posição e tipo do exercício, certo ou errado, saltado, e no palpite o número da opção); o resultado (passou, percentagem, acertos à primeira, total); e as respostas de 1 a 5 às três perguntas.
- Não guarda: respostas escritas, texto colado, comandos, código, caminhos de ficheiros nem nomes. O jogo recusa gravar qualquer texto livre.
- Nada sai da máquina: o ficheiro fica no teu computador e o jogo não tem ligação à internet. O jogo nunca o lê para decidir nada.
- Para o apagar, basta apagar o ficheiro (o jogo começa um novo no arranque seguinte):

  ```bash
  rm ~/.cyberjogo/eventos.jsonl
  ```

No raid, o registo guarda: a abertura do draft (perfil), cada controlo escolhido, cada ação (turno, id da ação, se investiga ou contém e os PA que restam), cada fim de turno (o que o atacante fez e os PA por gastar), o fim (desfecho, dano e número de itens por resolver), a saída a meio e as respostas às três perguntas. Só guarda ids, nunca os textos do cenário.

O boss de mundo não escreve eventos, e um F5 que não passa, uma pista ou o editor aberto não contam como decisões. Uma tecla que não faz nada no raid também não escreve eventos.

### Resumo do registo

```bash
.venv/bin/python -m cyberjogo --resumo-registo
```

Mostra uma tabela com uma linha por nível jogado e termina, sem abrir o jogo e sem criar nem alterar nenhum ficheiro. Mostra Cibersegurança; para outra, junta `--area devops` ou `--area base`. As colunas:

| Coluna | O que é |
| --- | --- |
| Nível | id e título do nível |
| Formato | `case` (formato novo) ou `classic` (formato de sempre) |
| Tentativas | quantas vezes o nível foi aberto |
| 1.ª decisão (s) | segundos desde a abertura até à primeira decisão, na primeira vez que o nível foi aberto do início |
| Decisões/min | decisões por minuto de jogo |
| Tempo (s) | tempo de jogo, somado em todas as tentativas, até ao resultado ou à saída; cada pausa conta no máximo 5 minutos |
| Seguinte em 30 s | `sim` se, depois de passares, abriste outro nível até 30 segundos depois do resultado, sem fechar o jogo; `não` se não o fizeste |
| Continuar, Esforço, Aprendi | a última resposta a cada uma das três perguntas |

Um `-` quer dizer que não há valor (por exemplo, o nível ainda não foi passado ou a pergunta não foi respondida).

Se já jogaste algum raid, segue-se uma linha em branco e uma segunda tabela, com uma linha por raid aberto (sem raids no registo, a saída é só a dos níveis):

| Coluna | O que é |
| --- | --- |
| Raid | id do cenário |
| Perfil | id do perfil do atacante |
| Controlos | ids dos controlos escolhidos, ligados por `+` |
| Desfecho | contido, contido com perdas ou comprometido |
| Dano, Dívida | o dano no fim e o número de itens que ficaram por resolver |
| Turnos, Ações | turnos jogados (menos do que o máximo se o raid acabou antes) e ações feitas |
| Ações/min | ações por minuto de jogo |
| Tempo (s) | tempo de jogo até ao fim ou à saída; cada pausa conta no máximo 5 minutos |
| Repetiu em 30 s | `sim` se abriste outro raid até 30 segundos depois do fim (ou da última resposta às perguntas), sem abrir um nível nem fechar o jogo pelo meio; `não` se não; `-` se saíste a meio |
| Continuar, Esforço, Aprendi | a última resposta a cada uma das três perguntas |

## Testes

```bash
.venv/bin/python -m unittest
```

Para correr só uma parte, por exemplo: `.venv/bin/python -m unittest tests.test_weekly`.

## Conteúdo

Cada área é uma pasta de `conteudo/` ([docs/areas.md](docs/areas.md)) e cada nível é um ficheiro TOML dentro dela. Acrescentar um nível ou uma área não obriga a mexer no código. Os cenários de raid ficam à parte, em `conteudo/<área>/raids/`, um TOML por cenário. Para validar o conteúdo sem abrir o jogo:

```bash
.venv/bin/python -m cyberjogo --validar
```

O `--validar` também verifica o equilíbrio de cada cenário de raid (por exemplo, que há pares de controlos melhores e piores para cada perfil e que carregar nas teclas pela ordem não chega). As regras EQ7 e EQ8 verificam que é preciso ler as evidências: nenhuma sequência fixa serve para os dois perfis de uma família, e nenhuma sequência só de contenções evita `comprometido` contra todos os perfis. Um problema aparece como `Erro no conteúdo: raid <id>: EQ<n>: ...`. Sem problemas, mostra `Conteúdo válido: N níveis.` e, havendo cenários, `Raids válidos: M.`.

Tipos de exercício: `choice` (escolha múltipla), `truefalse`, `short` (resposta escrita), `order` (ordenar), `code` (função em Python corrigida por testes), `mission` (tarefa no teu próprio computador, validada pelo texto colado ou por confirmação), `shell` (terminal simulado: comandos e saídas escritos no nível, e respondes com um comando ou com o que leste na saída) e `lab` (uma máquina Linux verdadeira, corrigida pelo estado em que fica: [docs/laboratorio.md](docs/laboratorio.md)).

Um nível declara o formato com `format = "classic"` (o de sempre, e o valor por omissão) ou `format = "case"` (pedido, gancho, palpite de abertura, diagramas e evidência). Os níveis novos usam `case`.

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

[[exercises.checks]]
name = "Número par"
args = [4]
expected = true

[[exercises]]
type = "mission"
prompt = "Corre o comando hostname no teu terminal e cola aqui o resultado."
target = "O teu próprio computador"
patterns = ['\S+']
```

O código do jogador corre num processo separado, com tempo limite. Isto não é uma sandbox: o código corre com as tuas permissões, por isso pode ler e alterar os teus ficheiros como qualquer outro programa que corras. As missões indicam sempre o alvo permitido e só pedem ações em sistemas do próprio jogador. O formato completo está em `docs/especificacao-fase2.md`, e os ficheiros em `conteudo/cyber/mundo-01/` servem de exemplo.

## Estrutura

```text
cyberjogo/
├── cli.py          # argumentos e arranque
├── areas.py        # as áreas: nome, progresso, mundos e textos próprios
├── model.py        # nível, cartão, exercício, boss
├── content.py      # carrega e valida os TOML
├── art.py          # diagramas, barras e emblemas gerados por código
├── events.py       # registo de eventos e o seu resumo
├── grading.py      # correção e estrelas (funções puras)
├── runner.py       # corre o código do jogador num processo separado
├── workspace.py    # caminhos dos ficheiros do jogador
├── delivery.py     # ficheiro de entrega dos bosses de mundo
├── rewards.py      # XP, patentes e loot
├── weekly.py       # objetivo semanal, congelamentos e pausa
├── spaced.py       # revisão espaçada: datas e escolha da pergunta
├── progress.py     # desbloqueio, sessão a meio, guardar e ler
├── raid.py         # motor do raid: turnos, atacante, desfecho e equilíbrio
├── raid_balance.py # regras de equilíbrio extra, usadas no raid de DevOps
├── players.py      # as personagens deste computador e a pasta de cada uma
├── sheet.py        # a ficha do personagem
├── lab.py          # as máquinas dos laboratórios (Docker)
├── roadmap.py      # o mapa dos roadmaps
├── web/            # servidor, percurso por capítulos e páginas
└── raid_content.py # carrega e valida os cenários de raid
conteudo/
├── cyber/          # area.toml, narrativa.toml, mundo-01/, raids/, revisoes/, intros/ e etiquetas/
├── devops/         # o mesmo, para DevOps
├── backend/        # o mesmo, para Back end, ainda sem raids/ e revisoes/
├── frontend/       # o mesmo, para Front end, ainda sem raids/ e revisoes/
├── base/           # os capítulos comuns
└── ai-engineer/    # só area.toml: ainda sem conteúdo
docs/               # requisitos, especificação da fase 2, direção de design e design do raid
tests/
```

## Por fazer

- Bloqueio de 3 revisões depois de falhar um boss de zona.
- Estatísticas e exportação.
- Aviso dos 90 minutos.
- Loja.
- Mundos 2 a 10.
- Decidir, com o resultado da experiência, se o formato novo passa aos outros níveis.
