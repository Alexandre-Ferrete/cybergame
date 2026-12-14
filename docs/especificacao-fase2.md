# Cyberjogo: especificação da fase 2

Versão 3 (as alterações da revisão da ronda 1 estão marcadas com **[v2]** e as da ronda 2 com **[v3]**). Este documento é o contrato único da fase 2. Os testes e o código são escritos a partir dele, de forma independente. Em caso de dúvida vale o que aqui está; o que aqui não está não deve ser testado nem assumido. Os requisitos de origem estão em `docs/requisitos.md` (os IDs entre parênteses referem-se a esse documento).

## 0. Âmbito e convenções

Dentro do âmbito: exercícios `code` e `mission`, bosses de zona e de mundo, recompensas (estrelas, XP, patentes, loot, objetivo semanal, registo), guardar a meio da lição (PRG-05), interface para tudo isto, Mundo 1 completo (10 níveis).

Fora do âmbito (não implementar, não testar): revisão espaçada e terceira estrela, regra "falhar um boss de zona obriga a 3 revisões", loja, narrativa, estatísticas (EST-01, EST-02), aviso dos 90 minutos, tempo gasto por nível.

Convenções gerais:

- Identificadores em inglês; texto para o jogador e comentários em português europeu; sem travessões no texto para o jogador.
- Só biblioteca padrão. O Textual só pode ser importado dentro de `cyberjogo/ui/`.
- As funções de lógica não leem o relógio: recebem `now` (`datetime`) ou `today` (`date`). Tal como na fase 1, as funções que registam resultados alteram o dicionário de estado recebido; não fazem I/O (exceto `progress.load`, `progress.save`, `runner`, `delivery.write_delivery`).
- Datas e horas guardadas: `now.isoformat(timespec="seconds")`. Dias: `date.isoformat()`.
- Dependências entre módulos (sem ciclos): `model` não importa nada do jogo; `content`, `grading`, `runner`, `delivery`, `workspace` importam só `model`; `weekly` não importa nada do jogo; `rewards` importa só `weekly`; `progress` importa `model`, `weekly` e `rewards`; a UI importa tudo.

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

## 4. `cyberjogo/runner.py` (COD-02, COD-03)

```python
STATUSES = ("passed", "failed", "timeout", "error")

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
def run_checks(path: Path, exercise: Exercise, python: str | None = None) -> RunReport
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

### 6.1 Formato, versão 2

```json
{
  "schema_version": 2,
  "created_at": "2026-01-05T10:00:00",
  "xp": 0,
  "levels": {
    "m01-n001": {"best_stars": 2, "best_score": 1.0, "attempts": 1,
                 "first_passed_at": "…", "last_played_at": "…"}
  },
  "world_bosses": {
    "m01-n010": {"delivered_at": "…", "path": "…", "grade": "", "note": ""}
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

- `SCHEMA_VERSION = 2`.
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

## 9. Interface (`cyberjogo/ui/`)

Ficheiros: `ui/app.py` (`GameApp`, `MapScreen`, `InventoryScreen`, `WeeklyScreen`), `ui/lesson.py` (`LessonScreen`, `stars_text`), `ui/worldboss.py` (`WorldBossScreen`). `ui/app.py` importa dos outros dois e volta a exportar `LessonScreen`, `WorldBossScreen` e `stars_text` (o import `from cyberjogo.ui.app import GameApp, LessonScreen, MapScreen` continua a funcionar). `lesson.py` e `worldboss.py` não importam `app.py`; usam `self.app.levels`, `self.app.state`, `self.app.state_path` e `self.app.clock()`.

Os atributos e ids abaixo são a superfície de teste; o aspeto visual é livre.

### 9.1 `GameApp(levels, state, state_path, warning=None)`

- Atributos: `levels`, `state`, `state_path`, `warning`, e `clock`, uma função sem argumentos que devolve um `datetime` (por omissão `datetime.now`). **Todos** os ecrãs obtêm a hora por `self.app.clock()`; os testes substituem-na.
- **[v2]** Atributo `rng`: um `random.Random` (por omissão `random.Random()`, sem semente fixa), usado pelo `LessonScreen` para baralhar as opções; os testes substituem-no. A paleta de comandos do Textual fica desligada (`ENABLE_COMMAND_PALETTE = False`), porque está em inglês.
- **[v2]** Os ecrãs podem voltar a fazer `weekly.roll` quando abrem (uma sessão que atravessa a meia-noite de domingo); gravam só se alguma semana tiver sido fechada.
- Ao arrancar faz `weekly.roll(state["weekly"], clock().date())`; só grava o estado se alguma semana tiver sido fechada. Abre o `MapScreen`.

### 9.2 `MapScreen` (PRG-01)

- `#summary` (`Static`) e atributo `summary: str` com o mesmo texto simples. Contém: a patente (`rewards.rank`), o XP, o que falta para a patente seguinte, níveis concluídos `c/t`, a semana no formato `Semana: <feitos>/<objetivo>` (por exemplo `Semana: 3/6`), o número de congelamentos, o total de semanas ativas, a palavra `Pausa` quando a pausa está ligada, o título ativo quando existe, e o aviso (`warning`) quando existe.
- `#levels` (`OptionList`): uma linha de cabeçalho por mundo (`Mundo N · nome` de `WORLD_NAMES`) e por zona (`Zona N`, `model.zone_number`), como opções desativadas com ids `world-<N>` e `zone-<N>`; uma opção por nível com `id = level.id`, desativada se o nível estiver bloqueado. A linha do nível mostra o número, o título, o tipo (Lição, Boss, Boss de mundo) e o estado: estrelas se for uma lição concluída, `✔` se for um boss concluído, `▶` disponível, `–` bloqueado. **[v2]** O nível com uma sessão a meio utilizável (`progress.get_session`) tem ainda o texto `a meio` na sua linha.
- Ao abrir e ao regressar de outro ecrã, o mapa é redesenhado e fica realçado o primeiro nível disponível e ainda não concluído (ou o primeiro nível, se não houver nenhum).
- Teclas: setas e `enter` (abre `LessonScreen(level)` para `lesson` e `zone_boss`, `WorldBossScreen(level)` para `world_boss`); `i` abre `InventoryScreen`; `s` abre `WeeklyScreen`; `q` sai.

### 9.3 `InventoryScreen` e `WeeklyScreen`

- `InventoryScreen`: atributo `text: str` com tudo o que mostra. Secções: cartões de consulta (título do nível e `reference`), ferramentas (`boss.tool` e a pasta `workspace.tool_dir`), flags (`boss.flag`), laboratório (`boss.lab_node`), títulos (`boss.title`, com o ativo assinalado). Ids que não existam no conteúdo carregado são ignorados. `escape` volta ao mapa.
- `WeeklyScreen`: atributo `text: str`; mostra objetivo, feitos esta semana, alvo de reparação quando existe, congelamentos, semanas seguidas, total de semanas ativas e estado da pausa. Teclas: `a` aumenta o objetivo em 1, `d` diminui em 1 (nos limites não faz nada), `p` liga ou desliga a pausa, `escape` volta ao mapa. Cada alteração grava o estado de imediato.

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
- `f8`: salta o exercício: conta como falhado (`missed`), vai para o fim da fila, fase `"feedback"` com a indicação de que volta no fim. A explicação e a solução não são mostradas.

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

### 9.5 `WorldBossScreen(level)` (BOS-02, BOS-03)

- Atributos: `level`; `phase` em `"open"`, `"done"`; `delivery_path: Path`; `outcome: dict | None`.
- Ao abrir: `delivery_path = workspace.delivery_file(state_path, level)` e `delivery.write_delivery(delivery_path, level)`. Mostra o enunciado, os critérios, o caminho do ficheiro de entrega e, se já foi entregue, a data.
- **[v3]** Widget `#feedback` (`Static`), onde aparece o caminho do ficheiro de entrega quando `f4` não consegue abrir o editor (secção 9.4).
- Campos `#grade` e `#note` (`Input`), opcionais, preenchidos com os valores guardados quando já houve entrega.
- `f5`: `outcome = rewards.record_world_boss(state, level.id, now, grade=<#grade>, note=<#note>, path=str(delivery_path))`, grava o estado, fase `"done"` e mostra o resultado (XP, nó do laboratório, título). Serve tanto para marcar como entregue como para atualizar a nota mais tarde.
- `f4`: abre o ficheiro de entrega no editor (mesma regra do `code`).
- `enter` na fase `"done"` e `escape` em qualquer fase voltam ao mapa. `escape` na fase `"open"` não regista nada.
- **[v2]** `grade` e `note` são passados sem espaços nas pontas (`.strip()`). Como os campos vêm preenchidos com os valores guardados, uma chamada posterior substitui sempre `grade`, `note` e `path` pelos valores recebidos (leitura literal da secção 7). O ecrã pode mostrar os cartões do nível antes do enunciado. Quando o boss já foi entregue, o texto do ecrã contém a data de entrega (os primeiros 10 caracteres de `delivered_at`, `AAAA-MM-DD`) e as instruções falam em guardar a nota e o comentário, não em entregar de novo.

## 10. Conteúdo do Mundo 1

Ficheiros `conteudo/mundo-01/nivel-NNN.toml`, ids `m01-nNNN`, `world = 1`.

| N | Tipo | Tema | Tópico do roadmap (`roadmap`) | Obrigatório |
| --- | --- | --- | --- | --- |
| 1 | lesson | O que há dentro de um computador (existe) | Computer Hardware Components | acrescentar `reference` |
| 2 | lesson | Ligações sem fios (existe) | Connection Types and their function | acrescentar `reference` |
| 3 | lesson | Bits, bytes e hexadecimal | Fundamental IT Skills (**[v3]**: era Computer Hardware Components, que não inclui este tema; é um pré-requisito acrescentado pelo jogo) | pelo menos 1 `code` |
| 4 | lesson | Ligações com fios e portas físicas | Connection Types and their function | |
| 5 | zone_boss | Junta os níveis 1 a 4 | Fundamental IT Skills | 8 a 12 exercícios, pelo menos 1 `code` |
| 6 | lesson | Método de diagnóstico de problemas | OS-Independent Troubleshooting | |
| 7 | lesson | Diagnóstico na prática no teu computador | OS-Independent Troubleshooting | pelo menos 1 `mission` com `patterns` |
| 8 | lesson | Suites de produtividade e contas na cloud | Understand Basics of Popular Suites | |
| 9 | lesson | Noções básicas de redes | Basics of Computer Networking | pelo menos 1 `code` |
| 10 | world_boss | Inventário e plano de diagnóstico do teu computador | Fundamental IT Skills | |

Regras: cada lição tem 2 a 4 cartões (**[v2]**: eram 2 ou 3) e 4 a 8 exercícios; os exercícios dos níveis 1 e 2 não mudam; toda a lição tem `reference` e pelo menos uma ligação; as missões só pedem ações no computador do próprio jogador; as flags não se repetem; cada `code` e cada missão com `patterns` tem ficheiro de solução (secção 2.4); o `starter` de um `code` não passa os seus checks.

**[v2]** Regras acrescentadas depois da revisão do conteúdo:

- Como as opções `choice` são baralhadas no ecrã, nenhuma opção pode referir-se à posição de outra ("as duas anteriores", "todas as acima", "nenhuma das anteriores").
- Nos níveis 3 a 9 em conjunto, os exercícios `truefalse` têm pelo menos 40% de respostas `true` e pelo menos 40% de `false`.
- Os checks têm de rejeitar as soluções erradas mais prováveis. Casos obrigatórios (argumento único, valor esperado):
  - nível 5, `normalise_mac`, esperado `""` para: `"00:1a:2b:3c:4d:5e:6f"`, `"000:1a:2b:3c:4d:5e"`, `"0:01a:2b:3c:4d:5e"`, `"+a:1a:2b:3c:4d:5e"`, `""`;
  - nível 9, `is_valid_ipv4`, esperado `false` para: `"1.2.3.4.5"`, `" 1.2.3.4"`, `"1_0.2.3.4"`, `"-1.2.3.4"`, `""`, `"1.2.3."`.
- Tudo o que o boss de mundo pede tem de ter sido ensinado antes ou vir com um ponto de partida no enunciado. O nível 9 tem um cartão e uma `mission` sobre ver a configuração de rede do próprio computador (endereço IP, default gateway, servidores DNS), com os comandos por sistema operativo. O enunciado do nível 10 contém `ipconfig` e `ip addr` (comandos de partida por sistema) e a palavra `WSL` (quem usa WSL2 faz o inventário no Windows anfitrião).
- O nível 3 ensina num cartão a regra posicional (ler um número binário de 4 bits e um hexadecimal de 2 dígitos) e tem pelo menos um exercício de binário para hexadecimal antes de o boss de zona o pedir.
- Nas missões que pedem para correr Python, o próprio enunciado (não só uma pista) diz que o comando pode ser `python3`, `python` ou `py`.

**[v3]** Regras acrescentadas depois da revisão da ronda 2:

- Cartões: cada cartão de uma lição do Mundo 1 tem no máximo 130 palavras (`len(text.split())`), para caber num terminal de 80x24 e ficar por um conceito (LIC-01). O que não couber vai para o `reference`, para a explicação de um exercício ou sai.
- Missões: no enunciado de uma missão, cada linha que começa (ignorando espaços) por `python3 ` tem no máximo 64 caracteres, para não ser partida em duas num terminal de 80 colunas.
- Casos obrigatórios acrescentados aos checks (argumento único, valor esperado):
  - nível 5, `normalise_mac`, esperado `""` para: `"00:1a:2b:3c:4d: e"` (espaço dentro de um grupo) e `"00:1a:2b:3c:4d:5e\n"` (mudança de linha no fim);
  - nível 9, `is_valid_ipv4`, esperado `false` para: `"1.2.3.4 "` (espaço no fim), `"1.2.3.4\n"` (mudança de linha no fim) e `"١.2.3.4"` (algarismo que não é ASCII: `isdecimal()` e `\d` aceitam-no). Como estas armadilhas são difíceis para quem sabe pouco Python, uma das pistas desse exercício tem de nomear o problema sem dar a solução (há caracteres que `isdigit()` aceita e que não são os algarismos de 0 a 9).
- Missão do nível 9 (ver a configuração de rede): os `patterns` têm de rejeitar o que o enunciado proíbe. `grading.grade` dá errado para cada um destes textos: `127.0.0.1`, `    inet 127.0.0.1/8 scope host lo`, `999.999.999.999`, `255.255.255.0`; e dá certo para cada um destes: `    inet 192.168.1.23/24 brd 192.168.1.255 scope global wlan0`, `   IPv4 Address. . . . . . . . . . . : 192.168.1.23(Preferred)`, `   Endereço IPv4. . . . . . . . . . : 10.0.0.5`, `	inet 172.20.3.4 netmask 0xffff0000 broadcast 172.20.255.255`. O enunciado dessa missão traz ele próprio os comandos (o jogador já não consegue voltar ao cartão) e contém `WSL` (quem usa WSL2 corre `ipconfig /all` no PowerShell do Windows).
- Nível 3: há pelo menos um exercício `short` cujo enunciado contém um número binário de 8 bits escrito como dois grupos de 4 (`[01]{4} ?[01]{4}`) e cuja lista de respostas aceites contém esse valor em hexadecimal com dois dígitos (com `normalise`).
- Cobertura do tópico "OS-Independent Troubleshooting" (o boss de mundo sugere o cenário "os sites não abrem mas o WiFi está ligado"): um cartão do nível 9 contém `ping` e `nslookup` e ensina a separar "sem ligação" de "DNS avariado" (ping ao próprio default gateway, depois resolver um nome); um cartão do nível 6 ou do nível 7 diz onde ficam os logs do sistema e contém `journalctl` e `Visualizador de Eventos`. O que o jogador é mandado executar continua a ter como alvo só o seu computador e o seu router.
- Onde aparecer `resolvectl`, aparece no mesmo texto a alternativa `/etc/resolv.conf` (o `resolvectl` só existe com o systemd-resolved, que falta em muitas instalações de WSL2).

## 11. Por fazer depois desta fase

**[v3]** Da revisão da ronda 2: ver a teoria (cartões ou cartão de consulta) durante os exercícios e ao retomar uma lição; segunda tecla para F2, F4, F5 e F8 (há terminais que apanham as teclas de função); duração estimada por nível no mapa e mais exercícios de aplicação nos níveis 1 e 2 (hoje fixos); pausa antes de o segundo `enter` fechar o ecrã de resultado; isolar o processo do código do jogador num grupo de processos próprio; fibra ótica, ligações móveis e dispositivos de entrada e saída no conteúdo; LibreOffice.

**[v2]** Uma sessão a meio por nível (hoje só há uma, e começar outro nível apaga-a); recomeçar uma lição a meio; confirmação antes de marcar o boss de mundo como entregue; mostrar o stdout do jogador nos exercícios `code`; escolha do título ativo no inventário; patente máxima só alcançável com a terceira estrela. Revisão espaçada e terceira estrela; bloqueio de 3 revisões depois de falhar um boss de zona; estatísticas e exportação; aviso dos 90 minutos; loja; mundos 2 a 10.
