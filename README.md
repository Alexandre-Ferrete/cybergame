# Cyberjogo

Jogo local, em Python, para aprender cibersegurança por níveis, seguindo o roadmap de Cyber Security do roadmap.sh. Um só jogador, sem ligação à internet.

Estado: fase 2. O Mundo 1 (Fundamentos de TI) está completo, com 15 níveis em 3 zonas: 12 lições, 2 bosses de zona e 1 boss de mundo. Concluído por inteiro, com todas as estrelas disponíveis, dá 800 XP.

## Instalar

Precisa de Python 3.11 ou mais recente.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

No Windows (PowerShell), o segundo comando é `.venv\Scripts\pip install -r requirements.txt`.

## Jogar

```bash
.venv/bin/python -m cyberjogo
```

Joga-se só com o teclado. As teclas disponíveis aparecem sempre no rodapé.

### Mapa

| Tecla | O que faz |
| --- | --- |
| Setas, Enter | Escolher um nível e entrar |
| `i` | Inventário: cartões de consulta (com as ligações para aprofundar de cada lição), ferramentas, flags, laboratório e títulos |
| `s` | Objetivo semanal |
| `q` | Sair |

O mapa mostra os mundos, as zonas (5 níveis cada) e o estado de cada nível: estrelas numa lição concluída, `✔` num boss concluído, `▶` disponível, `–` bloqueado. O nível que deixaste a meio tem a indicação `a meio`. Um nível abre quando o anterior está concluído, e um nível concluído pode ser repetido. Por baixo do resumo há uma linha com a legenda destes símbolos.

As setas param em todos os níveis, também nos bloqueados, e só saltam os cabeçalhos dos mundos e das zonas. Enter num nível bloqueado não abre nada: o mapa mostra porquê, com o nível que é preciso concluir primeiro (por exemplo `Bloqueado: conclui primeiro o nível 4.`), e o aviso desaparece quando mudas de linha.

Se tiveres um nível a meio e fizeres Enter noutra lição ou boss de zona, o mapa avisa primeiro que essa sessão se perde quando responderes a uma pergunta do outro nível, e só abre com um segundo Enter. Mudar de linha desiste.

Se o progresso não puder ser gravado (disco cheio, permissões), o jogo não fecha: mostra um aviso com o caminho do ficheiro, continua com o que tem em memória e volta a tentar na gravação seguinte.

Ctrl+Q sai do jogo em qualquer ecrã. Ctrl+C não sai: mostra um aviso com as teclas para sair.

### Lição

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

O progresso fica em `~/.cyberjogo/progresso.json`. Para usar outro ficheiro: `--estado caminho.json`. Ao lado do ficheiro de estado ficam:

```text
~/.cyberjogo/
├── progresso.json
├── trabalho/<id do nível>/ex03_nome_da_funcao.py   # o teu código, um ficheiro por exercício
└── entregas/<id do nível>.md                       # entregas dos bosses de mundo
```

O jogo nunca apaga nem substitui estes ficheiros. Se faltar o ficheiro de um exercício de código, cria-o de novo com o código inicial.

Um ficheiro de progresso feito com a disposição anterior do Mundo 1 (10 níveis) não serve para os 15 níveis atuais. O jogo põe-no de lado, com outro nome na mesma pasta e sem o apagar, avisa no mapa e começa um progresso novo.

## Testes

```bash
.venv/bin/python -m unittest
```

A suite completa (cerca de 1800 testes) demora perto de 10 minutos, quase tudo nos testes da interface. Para correr só uma parte, por exemplo: `.venv/bin/python -m unittest tests.test_weekly`.

## Conteúdo

Cada nível é um ficheiro TOML em `conteudo/`. Acrescentar um nível não obriga a mexer no código. Para validar o conteúdo sem abrir o jogo:

```bash
.venv/bin/python -m cyberjogo --validar
```

Tipos de exercício: `choice` (escolha múltipla), `truefalse`, `short` (resposta escrita), `order` (ordenar), `code` (função em Python corrigida por testes) e `mission` (tarefa no teu próprio computador, validada pelo texto colado ou por confirmação).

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

O código do jogador corre num processo separado, com tempo limite. Isto não é uma sandbox: o código corre com as tuas permissões, por isso pode ler e alterar os teus ficheiros como qualquer outro programa que corras. As missões indicam sempre o alvo permitido e só pedem ações em sistemas do próprio jogador. O formato completo está em `docs/especificacao-fase2.md`, e os ficheiros em `conteudo/mundo-01/` servem de exemplo.

## Estrutura

```text
cyberjogo/
├── cli.py          # argumentos e arranque
├── model.py        # nível, cartão, exercício, boss
├── content.py      # carrega e valida os TOML
├── grading.py      # correção e estrelas (funções puras)
├── runner.py       # corre o código do jogador num processo separado
├── workspace.py    # caminhos dos ficheiros do jogador
├── delivery.py     # ficheiro de entrega dos bosses de mundo
├── rewards.py      # XP, patentes e loot
├── weekly.py       # objetivo semanal, congelamentos e pausa
├── progress.py     # desbloqueio, sessão a meio, guardar e ler
└── ui/
    ├── app.py        # aplicação, mapa, inventário e objetivo semanal
    ├── lesson.py     # lições e bosses de zona
    └── worldboss.py  # bosses de mundo
conteudo/
└── mundo-01/       # um TOML por nível, e solucoes/ (usadas só pelos testes)
docs/               # requisitos e especificação da fase 2
tests/
```

## Por fazer

- Revisão espaçada e terceira estrela.
- Bloqueio de 3 revisões depois de falhar um boss de zona.
- Estatísticas e exportação.
- Aviso dos 90 minutos.
- Loja.
- Mundos 2 a 10.
