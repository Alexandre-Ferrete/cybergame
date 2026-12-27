# Cyberjogo

Jogo local, em Python, para aprender por níveis, seguindo os roadmaps do roadmap.sh. É um só jogo com várias áreas: Cibersegurança e DevOps, e lugar guardado para Back end, Front end e AI Engineer. Cada área é feita de capítulos. Os comuns (Linux e Redes) fazem-se uma só vez, contam em todas as áreas que os pedem e podem ser saltados. Um só jogador, sem ligação à internet.

Estado: Cibersegurança e DevOps têm o Mundo 1 completo, com 15 níveis em 3 zonas (12 lições, 2 bosses de zona e 1 boss de mundo), um raid e a revisão de turno. Os capítulos comuns são dois, Linux e Redes: 20 níveis em 4 zonas, com 61 [máquinas ou redes verdadeiras](docs/laboratorio.md) para arranjar. O que cada roadmap já tem no jogo está em [docs/roadmap.md](docs/roadmap.md).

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
   .venv/bin/python -m cyberjogo --web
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

### Docker, para as máquinas dos níveis de Linux e de redes

Os níveis de Linux e de redes acontecem em máquinas Linux que o jogo cria e apaga. Para isso é preciso o Docker; o resto do jogo funciona sem ele. No WSL2 com Ubuntu:

```bash
sudo apt update
```

```bash
sudo apt install docker.io
```

```bash
sudo usermod -aG docker $USER
```

O último comando deixa o teu utilizador usar o Docker sem `sudo`. Quem está nesse grupo tem, na prática, poderes de administrador dentro do WSL. Para ter efeito, fecha o WSL, a partir do PowerShell, e volta a abri-lo:

```powershell
wsl --shutdown
```

Confirma com `docker run --rm hello-world`. Se responder que não consegue ligar ao Docker, arranca-o com `sudo service docker start`. O Docker Desktop, com a integração com o WSL ligada, também serve.

No primeiro nível, o jogo pede para preparar a máquina: descarrega cerca de 100 MB e ocupa cerca de 350 MB. Volta a pedir quando uma versão nova do jogo muda a máquina.

## Jogar no browser

```bash
.venv/bin/python -m cyberjogo --web
```

Abre o endereço que aparece no terminal (`http://localhost:8765`). `--web 9000` usa outra porta. No WSL2, abre o mesmo endereço no browser do Windows.

O menu tem **Iniciar** e **Sair**. Iniciar mostra o teu personagem, com os atributos de cada área ([docs/ficha.md](docs/ficha.md)) e um livro que ganha uma página por cada nível que abres. "Jogar" entra na área; "← Personagem" volta. Sair fecha o jogo todo, como Ctrl+C no terminal.

Dentro de cada área, o jogo é um turno de trabalho: num SOC em Cibersegurança, numa equipa de operações em DevOps.

- **Manual** (tecla `M`): a teoria do nível, para consultares quando quiseres. Nos bosses traz também os cartões das lições da zona.
- **Intro de cada nível**: 2 a 4 imagens curtas, uma ideia em cada uma. Enter ou → avança, ← volta e `S` salta tudo. Ficam no manual, em "Em imagens". Se tens um nível a meio, voltas direto ao ticket.
- **Máquinas avariadas** (Linux e Redes): um terminal verdadeiro ao lado dos objetivos. Podes fazer o que quiseres lá dentro. F5 verifica, sem penalização; F2 dá uma pista; "Recomeçar" dá-te uma máquina nova. Ctrl+Shift+C copia e Ctrl+Shift+V cola.
- **Roadmap**: na ficha de cada área, o mapa dos tópicos do roadmap.sh, com os que já aprendeste, os que já praticaste e os que o jogo ainda não tem.
- **Bosses de zona**: a barra de integridade mostra quantas falhas à primeira ainda cabem nos 70%. Não há limite de tempo.
- **Código**: escreves no browser e o jogo grava sozinho no ficheiro do exercício. F5 testa, F2 dá uma pista, F8 adia. Se editares o mesmo ficheiro noutro editor, o jogo pergunta antes de escrever por cima.
- **Revisão de turno** (protótipo): um colega fechou tickets sozinho. Vês a evidência e o relatório dele, aprovas ou apontas a linha errada, e dizes se tens a certeza (+2 ou −2) ou se estás na dúvida (+1 ou 0). Cada ronda mistura 5 relatórios de níveis que já passaste e abre a partir de 5 disponíveis (níveis 1 e 2). O manual só abre depois de decidires. Não dá XP.
- **Simulações Red Team**: o raid. Não dá XP nem mexe no progresso.

Não uses as duas versões ao mesmo tempo: cada uma lê o progresso ao arrancar e grava por cima da outra.

**Segurança.** O jogo corre o código Python que escreves, por isso o servidor escuta só em `127.0.0.1`, recusa outros `Host`, exige um token novo em cada arranque e só aceita pedidos vindos da própria página. Nada é carregado da internet, com uma exceção: a preparação da máquina dos laboratórios, que só começa quando carregas no botão. Outros programas ou utilizadores da mesma máquina conseguem abrir a página: não o uses num computador partilhado.

Os ficheiros estão em `cyberjogo/web/`: `game.py` (adaptador sobre a lógica), `server.py` (FastAPI e segurança), `templates/` e `static/`. As personagens e falas de cada área estão em `conteudo/<área>/narrativa.toml`.

## Jogar no terminal

```bash
.venv/bin/python -m cyberjogo
```

Abre a Cibersegurança. Para DevOps, junta `--area devops`. O terminal joga uma área de cada vez e não tem menu, ficha nem livro. As descrições abaixo usam os nomes da Cibersegurança; DevOps tem os seus.

Joga-se só com o teclado. As teclas disponíveis aparecem sempre no rodapé.

### Mapa

| Tecla | O que faz |
| --- | --- |
| Setas, Enter | Escolher um nível e entrar |
| `i` | Inventário: cartões de consulta (com as ligações para aprofundar de cada lição), ferramentas, flags, laboratório e títulos |
| `s` | Objetivo semanal |
| `r` | Raid (protótipo, ver [O raid](#o-raid-protótipo)) |
| `q` | Sair |

O mapa mostra os mundos, as zonas (5 níveis cada) e o estado de cada nível: estrelas numa lição concluída, `✔` num boss concluído, `▶` disponível, `–` bloqueado. Cada linha começa por um nó do caminho: `●` lição concluída, `◉` lição disponível, `○` lição bloqueada, `◆` boss concluído, `◇` boss por concluir. Por baixo da lista, um painel mostra o nível realçado: nos níveis do formato novo, o pedido (`PEDIDO #001`), o gancho e a duração estimada. O nível que deixaste a meio tem a indicação `a meio`. Um nível abre quando o anterior está concluído, e um nível concluído pode ser repetido. Por baixo do resumo há uma linha com a legenda destes símbolos.

As setas param em todos os níveis, também nos bloqueados, e só saltam os cabeçalhos dos mundos e das zonas. Enter num nível bloqueado não abre nada: o mapa mostra porquê, com o nível que é preciso concluir primeiro (por exemplo `Bloqueado: conclui primeiro o nível 4.`), e o aviso desaparece quando mudas de linha.

Se tiveres um nível a meio e fizeres Enter noutra lição ou boss de zona, o mapa avisa primeiro que essa sessão se perde quando responderes a uma pergunta do outro nível, e só abre com um segundo Enter. Mudar de linha desiste.

Se o progresso não puder ser gravado (disco cheio, permissões), o jogo não fecha: mostra um aviso com o caminho do ficheiro, continua com o que tem em memória e volta a tentar na gravação seguinte.

Ctrl+Q sai do jogo em qualquer ecrã. Ctrl+C não sai: mostra um aviso com as teclas para sair.

### Lição

Esta secção descreve as lições no formato de sempre (o nível 3 e os níveis 4 em diante, exceto o boss 5). Os níveis 1, 2 e 5 usam o formato novo, descrito em [A experiência](#a-experiência).

| Tecla | O que faz |
| --- | --- |
| Enter | Avançar nos cartões, responder e continuar |
| Seta para a esquerda | Voltar ao cartão anterior |
| Setas | Escolher uma opção nas perguntas de escolha e de verdadeiro ou falso |
| F5 | Verificar: corre os testes do teu código, valida o texto colado ou confirma a missão |
| F2 | Pedir a pista seguinte (sem penalização) |
| F4 | Abrir o ficheiro no editor |
| F8 | Saltar um exercício de código ou uma missão (conta como falhado e volta no fim; ao segundo salto já não volta) |
| Esc | Sair para o mapa |

- Uma lição passa com 70% de respostas certas à primeira; com 90% ganhas a segunda estrela. As lições têm 6 a 8 exercícios, por isso, na prática, a segunda estrela pede que não falhes nenhum à primeira.
- A terceira estrela vem da revisão, que ainda não existe: por agora o máximo são 2 estrelas.
- Nas respostas escritas não contam as maiúsculas, os espaços a mais, os acentos nem a pontuação no fim.
- Um exercício falhado volta a aparecer no fim da lição, até acertares (nos exercícios de código e nas missões, ver o segundo salto mais abaixo). Quando erras, o jogo mostra a resposta que deste e a resposta certa.
- Nas perguntas de escolha múltipla as opções são baralhadas de cada vez que a pergunta aparece. Nenhuma opção começa escolhida: o Enter só responde depois de escolheres uma com as setas.
- Nos exercícios de código e nas missões podes verificar com F5 as vezes que quiseres: só saltar (F8) conta como falha. O jogo nunca mostra a solução, só pistas.
- Um exercício de código ou uma missão que saltes volta no fim da lição. Se o saltares pela segunda vez, fica como falhado e já não volta: o nível pode acabar na mesma, e é a regra dos 70% que decide se passas. Vale também para os bosses de zona. Assim, um exercício prático nunca prende o nível.
- Quando um teste do teu código não passa, o relatório mostra o nome do teste, a chamada que foi feita (por exemplo `is_even(4)`), o valor esperado e o obtido. Se o código levantar uma exceção, mostra também o número da linha no teu ficheiro.
- Se saíres do exercício (Esc ou F8) ou do jogo enquanto os testes estão a correr, o teu programa é terminado logo, sem esperar pelo tempo limite.
- O que o teu código escrever com `print()` não é mostrado no jogo. Para veres esse texto, corre o ficheiro no teu terminal.
- As missões indicam sempre o alvo permitido. Umas pedem para colar o resultado de um comando, outras só para confirmar com F5. Com a caixa de colagem vazia, o F5 não faz nada.
- Se apagares por engano o ficheiro de um exercício de código, o F4 ou o F5 voltam a criá-lo com o código inicial. Nesse caso o F5 não corre os testes: carrega outra vez depois de escreveres o código.
- O progresso é guardado depois de cada resposta. Se saíres a meio, a lição continua onde ficou, já sem os cartões iniciais, e o ecrã avisa que estás a retomar.
- Só uma lição fica guardada a meio de cada vez: se responderes a uma pergunta de outro nível, a que estava a meio perde-se e recomeça do início. O mapa avisa antes de abrires esse outro nível.
- No fim, o resultado mostra o acerto à primeira, as estrelas, o XP, o que ganhaste e o estado da semana. Se não passares, diz o que faltou.
- Antes do resultado aparecem três perguntas rápidas sobre o nível (ver [A experiência](#a-experiência)).

### Editor

O F4 abre o ficheiro do exercício de código (ou o ficheiro de entrega de um boss de mundo) no teu editor. Usa a primeira destas variáveis de ambiente que estiver definida: `CYBERJOGO_EDITOR`, `VISUAL`, `EDITOR`. Para definir o editor só para o jogo:

```bash
CYBERJOGO_EDITOR="code -w" .venv/bin/python -m cyberjogo
```

Ou, para ficar definido na sessão do terminal:

```bash
export CYBERJOGO_EDITOR="code -w"
```

O valor é o comando do editor, com as opções que quiseres; o jogo acrescenta o caminho do ficheiro no fim. Com um editor gráfico, usa a opção que o faz esperar até fechares o ficheiro (no VS Code é `-w`); com `nano` ou `vim` basta o nome.

Sem nenhuma variável definida, ou se o editor não puder ser lançado, o jogo mostra o caminho do ficheiro e abres à mão.

### Bosses

- **Boss de zona** (níveis 5 e 10): junta as 4 lições anteriores e é corrigido pelo jogo, com as mesmas teclas de uma lição. Passa com 70% à primeira. Dá uma ferramenta e uma flag. O bónus de 20 XP é só para quem passa à primeira tentativa.
- **Boss de mundo** (último nível do mundo): um trabalho maior, avaliado pelo tutor fora do jogo. O jogo cria o ficheiro de entrega com o enunciado e os critérios; escreves lá a resposta (F4 abre o ficheiro no editor), envias ao tutor e marcas como entregue com F5. Se o ficheiro ainda não tiver resposta (está como o jogo o criou), o primeiro F5 só avisa, e é preciso carregar em F5 outra vez para entregar na mesma. Esc sai sem registar nada.
- Depois de entregue, o ecrã do boss de mundo mostra a data da entrega e os campos da nota e do comentário do tutor (antes da entrega não aparecem). Podes voltar lá para escrever a nota e o comentário do tutor e guardar com F5 (o ecrã abre já no campo da nota, e o Tab passa para o comentário): o que estiver nos dois campos substitui o que estava guardado.

### Recompensas

| Nível | XP | Loot |
| --- | --- | --- |
| Lição | 10 por estrela (máximo 2 estrelas nesta fase) | cartão de consulta |
| Boss de zona | 60, mais 20 se passar à primeira tentativa | ferramenta e flag |
| Boss de mundo | 400 | nó do laboratório e título |

Repetir um nível só paga a diferença para o melhor resultado. O XP dá patentes, de Estagiário (0 XP) a Arquiteto (13000 XP). Não há recompensas aleatórias, e nada do que ganhaste é retirado.

### Objetivo semanal

A semana vai de segunda-feira a domingo. O objetivo é de 6 níveis por semana e pode ser mudado (de 1 a 21) no ecrã `s`:

| Tecla | O que faz |
| --- | --- |
| `+` ou seta para a direita | Objetivo mais 1 |
| `-` ou seta para a esquerda | Objetivo menos 1 |
| `p` | Ligar ou desligar a pausa |
| Esc | Voltar ao mapa |

- Entregar um boss de mundo cumpre o objetivo da semana inteira, seja qual for o número de níveis feitos.
- A cada 4 semanas cumpridas ganhas um congelamento (máximo 2), que protege uma semana não cumprida.
- Uma semana não cumprida pode ser reparada na seguinte, fazendo o objetivo mais 2 níveis ou entregando um boss de mundo. O ecrã só mostra a linha de reparação quando há semanas seguidas a salvar.
- Pausa automática: quando não há nenhum nível por concluir, as semanas ficam em pausa sozinhas e não contam como não cumpridas. A pausa acaba quando houver níveis novos.
- As semanas seguidas só são contadas quando a semana fecha: durante a semana o contador não muda, mesmo com o objetivo já cumprido.
- Uma semana não cumprida nunca retira XP nem o que já ganhaste.

### Onde ficam os ficheiros

O progresso é separado por área: `~/.cyberjogo-base/` nos capítulos comuns, `~/.cyberjogo/` em Cibersegurança e `~/.devopsjogo/` em DevOps, as mesmas pastas de quando eram dois jogos. Para experimentar sem mexer no teu: `--web --estados PASTA` no browser, `--estado caminho.json` no terminal. Ao lado do ficheiro de estado ficam:

```text
~/.cyberjogo/
├── progresso.json
├── exercicios.json                                 # resultados por exercício, para a ficha
├── eventos.jsonl                                   # registo de eventos da experiência
├── trabalho/<id do nível>/ex03_nome_da_funcao.py   # o teu código, um ficheiro por exercício
└── entregas/<id do nível>.md                       # entregas dos bosses de mundo
```

O jogo nunca apaga nem substitui estes ficheiros (ao registo de eventos só acrescenta linhas). Se faltar o ficheiro de um exercício de código, cria-o de novo com o código inicial.

Um ficheiro de progresso feito com a disposição anterior do Mundo 1 (10 níveis) não serve para os 15 níveis atuais. O jogo põe-no de lado, com outro nome na mesma pasta e sem o apagar, avisa no mapa e começa um progresso novo.

## A experiência

O jogo está a testar um formato novo, inspirado nos jogos de simulação de hacking, do lado de quem defende: o ecrã é a consola de um analista de um SOC e tu és o estagiário novo de uma pequena empresa de segurança. Cada lição é um pedido (ticket) e o boss de zona é uma auditoria. A teoria chega em pedaços curtos, logo a seguir à decisão que explica, com diagramas gerados pelo jogo.

- Formato novo: os níveis 1 e 2 e o boss de zona do nível 5.
- Formato de sempre, para comparar: o nível 3 (e todos os outros).
- As regras não mudam: 70% à primeira para passar, as mesmas estrelas, o mesmo XP e o mesmo loot. Não há temporizadores, vidas nem recompensas aleatórias.

Depois de jogares estes níveis, o resumo do registo (mais abaixo) e as tuas respostas ajudam a decidir se o Mundo 2 é escrito neste formato.

### O raid (protótipo)

O raid é um modo de jogo à parte dos níveis. Em vez de responderes a perguntas, ages sobre a rede simulada de um cliente que te contratou, por turnos, contra um atacante que avança passo a passo. Serve para responder a uma pergunta: isto prende mais do que os níveis?

O cenário do protótipo chama-se "Intruso no escritório": a rede pequena de um escritório, com 5 ou 6 equipamentos.

- Abre com `r` no mapa, ou logo no arranque:

  ```bash
  .venv/bin/python -m cyberjogo --raid
  .venv/bin/python -m cyberjogo --raid PERFIL
  ```

  Com `PERFIL` (o id de um perfil de atacante do cenário) começas por esse perfil. Um id desconhecido dá um erro com a lista dos ids válidos.
- Primeiro vês o perfil do atacante e escolhes 2 controlos (o draft). Depois, em cada turno, gastas pontos de ação (PA) a investigar ou a conter, e no fim do turno o atacante avança, a não ser que o tenhas travado. Durante o raid o jogo nunca diz se uma ação foi boa ou má: mostra só o que revelou ou mudou. O balanço aparece no fim.
- Há 4 perfis de atacante, em 2 famílias. Os dois perfis de uma família têm o mesmo nome e as mesmas táticas no draft, mas planos diferentes: só as evidências mostram qual deles está a atacar.
- O raid acaba no último turno, ou antes: quando o atacante chega ao objetivo, ou quando fica travado e já não há nada por resolver.
- No fim vês o desfecho (contido, contido com perdas ou comprometido), em que turno acabou, o dano, o que ficou por resolver, a melhor jogada, a falha exposta e a linha do tempo de cada turno jogado. Depois vêm as mesmas três perguntas de 1 a 5.
- O perfil do atacante muda por rotação a cada raid terminado. Cada execução do jogo começa no primeiro perfil (ou no pedido com `--raid PERFIL`).
- Não há sorte nem tempo real. O raid não mexe no progresso: não dá XP nem loot, não conta para o objetivo semanal e não fica guardado se saíres a meio.

Teclas do draft:

| Tecla | O que faz |
| --- | --- |
| `1` a `6` | Escolher ou largar o controlo com esse número (no máximo 2) |
| Enter | Começar o raid, com 2 controlos escolhidos |
| Esc | Voltar ao mapa |

Teclas do raid:

| Tecla | O que faz |
| --- | --- |
| `1` a `9`, `a`, `b`, `c` | Fazer a ação com essa tecla (só as que estão no ecrã) |
| Enter | Terminar o turno |
| Setas para a esquerda e para a direita | Evidência anterior e seguinte |
| Setas para cima e para baixo | Deslocar o painel da evidência |
| Esc | Sair para o mapa (o raid perde-se) |

Teclas do ecrã final:

| Tecla | O que faz |
| --- | --- |
| `1` a `5` | Responder à pergunta (1 = nada, 5 = muito), só enquanto há perguntas |
| Enter | Saltar a pergunta; depois das perguntas, jogar outra vez com o perfil seguinte |
| Setas para cima e para baixo | Deslocar o ecrã |
| Esc | Voltar ao mapa |

O ecrã mostra sempre as teclas disponíveis nesse momento.

### Teclas do formato novo

| Tecla | O que faz |
| --- | --- |
| `1` a `4` | Responder logo, com um só toque, ao palpite de abertura e às perguntas de escolha (o número é o da opção no ecrã) |
| `v`, `f` | Verdadeiro ou falso (também `1` e `2`) |
| Enter | Continuar depois do feedback; responder nas perguntas escritas, de ordenar e de terminal simulado; no resultado de um nível passado, abrir o nível seguinte (noutro caso, voltar ao mapa) |
| `F1` ou `Ctrl+R` | Abrir a referência do nível (os cartões, o cartão de consulta e as ligações); fecha com Esc, `F1` ou `Ctrl+R` e volta tudo como estava |
| `F2`, `F4`, `F5`, `F8` | Como no formato de sempre, nos exercícios de código e nas missões |
| Esc | Sair para o mapa |

- O nível abre com uma situação e um palpite que não conta para a nota.
- Ao responder, a opção escolhida fica no ecrã com `✔` ou `✘`, e a certa fica assinalada. No topo vês a barra de progresso, o XP e os acertos seguidos à primeira.
- No boss do nível 5 vês os achados, o número de erros que ainda podes dar e a flag tapada, que só aparece no fim se passares. O exercício de código é o golpe final.
- Abrir a referência não conta como falha.

### Perguntas no fim de cada nível

Em todos os níveis com nota (formato novo e de sempre), depois de o resultado ficar gravado, o jogo faz três perguntas: "Queria continuar?", "Esforço?" e "Aprendi algo?". Respondes com `1` a `5` (1 = nada, 5 = muito). Enter salta a pergunta sem responder, e Esc volta ao mapa. As respostas não mudam o progresso.

### Opções da linha de comandos

- `--teste-glifos`: abre um ecrã de teste com os caracteres (blocos, meios-blocos, molduras) e as 5 cores da paleta, para confirmares que o teu terminal (por exemplo o Windows Terminal) os mostra bem: linhas alinhadas, blocos sem falhas e 5 cores diferentes. Sai com `q` ou Esc. Não lê o conteúdo nem o progresso.
- `--sem-animacao`: arranca o jogo sem os pequenos efeitos de realce (no máximo 0,3 segundos) que acompanham as respostas. O texto e o feedback aparecem exatamente da mesma forma.
- `--raid [PERFIL]`: arranca o jogo e abre logo o draft do raid (ver [O raid](#o-raid-protótipo)).
- `--validar`: valida os níveis e os cenários de raid e termina (ver [Conteúdo](#conteúdo)). Com cenários de raid, mostra uma segunda linha, `Raids válidos: N.`.

```bash
.venv/bin/python -m cyberjogo --teste-glifos
.venv/bin/python -m cyberjogo --sem-animacao
.venv/bin/python -m cyberjogo --raid
```

### Registo de eventos

Para medir a experiência, o jogo escreve um registo local no ficheiro `eventos.jsonl`, ao lado do ficheiro de progresso (por omissão `~/.cyberjogo/eventos.jsonl`; com `--estado`, na pasta desse ficheiro). Cada linha é um evento em JSON, e o jogo só acrescenta linhas.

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

Mostra uma tabela com uma linha por nível jogado e termina, sem abrir o jogo e sem criar nem alterar nenhum ficheiro. Usa o mesmo `--area` e `--estado` do jogo, se os tiveres mudado. As colunas:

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

Um `-` quer dizer que não há valor (por exemplo, o nível ainda não foi passado ou a pergunta não foi respondida). Para a comparação, olha sobretudo para os níveis 1, 2 e 5 contra o nível 3: menos segundos até à primeira decisão, mais decisões por minuto, mais `sim` e respostas mais altas em "Queria continuar?" são sinais a favor do formato novo.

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

Para o raid, compara com os níveis: mais ações por minuto, mais `sim` em "Repetiu em 30 s" e respostas mais altas em "Queria continuar?" são sinais de que o raid prende mais.

## Testes

```bash
.venv/bin/python -m unittest
```

A suite completa (3268 testes) demora perto de 15 minutos, quase tudo nos testes da interface. Para correr só uma parte, por exemplo: `.venv/bin/python -m unittest tests.test_weekly`.

## Conteúdo

Cada área é uma pasta de `conteudo/` ([docs/areas.md](docs/areas.md)) e cada nível é um ficheiro TOML dentro dela. Acrescentar um nível ou uma área não obriga a mexer no código. Os cenários de raid ficam à parte, em `conteudo/<área>/raids/`, um TOML por cenário. Para validar o conteúdo sem abrir o jogo:

```bash
.venv/bin/python -m cyberjogo --validar
```

O `--validar` também verifica o equilíbrio de cada cenário de raid (por exemplo, que há pares de controlos melhores e piores para cada perfil e que carregar nas teclas pela ordem não chega). As regras EQ7 e EQ8 verificam que é preciso ler as evidências: nenhuma sequência fixa serve para os dois perfis de uma família, e nenhuma sequência só de contenções evita `comprometido` contra todos os perfis. Um problema aparece como `Erro no conteúdo: raid <id>: EQ<n>: ...`. Sem problemas, mostra `Conteúdo válido: N níveis.` e, havendo cenários, `Raids válidos: M.`.

Tipos de exercício: `choice` (escolha múltipla), `truefalse`, `short` (resposta escrita), `order` (ordenar), `code` (função em Python corrigida por testes), `mission` (tarefa no teu próprio computador, validada pelo texto colado ou por confirmação) e `shell` (terminal simulado: comandos e saídas escritos no nível, e respondes com um comando ou com o que leste na saída; só nos níveis do formato novo).

Um nível declara o formato com `format = "classic"` (o de sempre, e o valor por omissão) ou `format = "case"` (o formato novo da experiência, com pedido, gancho, palpite de abertura, diagramas e evidência). Os níveis 1, 2 e 5 do Mundo 1 servem de exemplo do formato novo.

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
├── progress.py     # desbloqueio, sessão a meio, guardar e ler
├── raid.py         # motor do raid: turnos, atacante, desfecho e equilíbrio
├── raid_balance.py # regras de equilíbrio extra, usadas no raid de DevOps
├── sheet.py        # a ficha do personagem
├── web/            # servidor e páginas
├── raid_content.py # carrega e valida os cenários de raid
└── ui/
    ├── app.py        # aplicação, mapa, inventário e objetivo semanal
    ├── theme.py      # paleta de cores com significado
    ├── lesson.py     # lições e bosses de zona no formato de sempre
    ├── case.py       # níveis no formato novo e ecrã de referência
    ├── glyphs.py     # ecrã de teste de caracteres e cores
    ├── raid.py       # ecrãs do raid: draft, raid e fim
    └── worldboss.py  # bosses de mundo
conteudo/
├── cyber/          # area.toml, narrativa.toml, mundo-01/, raids/, revisoes/, intros/ e etiquetas/
├── devops/         # o mesmo, para DevOps
└── backend/        # só area.toml: ainda sem conteúdo
docs/               # requisitos, especificação da fase 2, direção de design e design do raid
tests/
```

## Por fazer

- Revisão espaçada e terceira estrela.
- Bloqueio de 3 revisões depois de falhar um boss de zona.
- Estatísticas e exportação.
- Aviso dos 90 minutos.
- Loja.
- Mundos 2 a 10.
- Decidir, com o resultado da experiência, se o formato novo passa aos outros níveis.
