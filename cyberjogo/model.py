"""Estruturas de dados do conteúdo: níveis, cartões e exercícios."""

import re
from dataclasses import dataclass, field

LEVEL_KINDS = ("lesson", "zone_boss", "world_boss")
EXERCISE_TYPES = ("choice", "truefalse", "short", "order", "code", "mission", "shell", "lab")
LEVEL_FORMATS = ("classic", "case")
DIAGRAM_KINDS = ("boxes", "chain", "bars")
SHELL_EXPECTS = ("command", "answer")
ZONE_SIZE = 5


def is_boss_number(number: int) -> bool:
    """O último nível de cada zona é um boss."""
    return number % ZONE_SIZE == 0


def zone_number(number: int) -> int:
    """Zona a que o nível pertence: níveis 1 a 5 dão 1, 6 a 10 dão 2."""
    return (number - 1) // ZONE_SIZE + 1


@dataclass(frozen=True)
class Link:
    label: str
    url: str


@dataclass(frozen=True)
class Card:
    title: str
    text: str


@dataclass(frozen=True)
class Check:
    """Um teste de um exercício code: chama a função com args e compara com expected."""

    name: str
    args: tuple          # argumentos posicionais da chamada
    expected: object     # valor esperado (valor TOML: str, int, float, bool, list, dict)


@dataclass(frozen=True)
class Goal:
    """Um objetivo de um laboratório: cumprido se `test` terminar com código 0 dentro da máquina."""

    name: str
    test: str
    host: str = ""                   # onde corre o teste; vazio: na máquina do jogador


@dataclass(frozen=True)
class Host:
    """Outra máquina na rede de um laboratório."""

    name: str
    address: str
    setup: str
    router: bool = False             # reencaminha pacotes


@dataclass(frozen=True)
class Network:
    """A rede privada de um laboratório, sem saída."""

    subnet: str
    address: str                     # da máquina do jogador
    hosts: tuple[Host, ...]


@dataclass(frozen=True)
class Diagram:
    """Diagrama esquemático descrito no conteúdo e desenhado por art.diagram_lines."""

    kind: str                        # um de DIAGRAM_KINDS
    labels: tuple[str, ...]
    notes: tuple[str, ...] = ()      # boxes e bars: um texto por label (ou vazio)
    values: tuple[int, ...] = ()     # bars: um inteiro por label
    arrows: bool = True              # boxes: setas entre caixas seguidas
    caption: str = ""


@dataclass(frozen=True)
class Command:
    """Uma linha do terminal simulado de um exercício shell."""

    input: str
    output: str = ""


@dataclass(frozen=True)
class Guess:
    """Palpite de abertura de um nível case. Não conta para a nota."""

    prompt: str
    options: tuple[str, ...]
    consequences: tuple[str, ...]    # uma por opção
    teach: str
    diagram: Diagram | None = None
    best: int | None = None          # a opção certa, para a revisão espaçada; None: não serve de pergunta


@dataclass(frozen=True)
class Boss:
    statement: str = ""              # world_boss
    criteria: tuple[str, ...] = ()   # world_boss
    lab_node: str = ""               # world_boss
    title: str = ""                  # world_boss
    tool: str = ""                   # zone_boss: nome da ferramenta
    flag: str = ""                   # zone_boss
    emblem: tuple[str, ...] = ()     # zone_boss case: linhas de '#' e '.'


@dataclass(frozen=True)
class Exercise:
    type: str
    prompt: str
    explanation: str = ""
    options: tuple[str, ...] = ()   # choice
    answer: int | bool | None = None  # choice: índice (base 0); truefalse: bool
    answers: tuple[str, ...] = ()   # short: respostas aceites
    items: tuple[str, ...] = ()     # order: itens pela ordem certa
    function: str = ""               # code: nome da função a implementar
    starter: str = ""                # code: esqueleto escrito no ficheiro do jogador
    checks: tuple[Check, ...] = ()   # code
    hints: tuple[str, ...] = ()      # code e mission: pistas, pela ordem em que são dadas
    timeout: float = 5.0             # code: segundos para a execução completa
    target: str = ""                 # mission: onde a tarefa pode ser feita (MIS-03)
    patterns: tuple[str, ...] = ()   # mission: expressões regulares
    confirm: bool = False            # mission: aceita-se a confirmação do jogador
    teach: str = ""                  # case: teoria mostrada depois da decisão
    diagram: Diagram | None = None   # case: mostrado depois da decisão
    evidence: str = ""               # case: texto monoespaçado mostrado antes da decisão
    host: str = ""                   # shell: o que aparece antes de cada comando
    commands: tuple[Command, ...] = ()  # shell: guião já corrido
    expect: str = ""                 # shell: um de SHELL_EXPECTS
    result: str = ""                 # shell: saída mostrada depois de uma resposta certa
    setup: str = ""                  # lab: script que monta a avaria, como root
    goals: tuple[Goal, ...] = ()     # lab: o que tem de ficar verdade na máquina
    network: Network | None = None   # lab: as outras máquinas, se houver
    cluster: bool = False            # lab: a máquina leva um Kubernetes, e por isso mais memória
    example: str = ""                # lab e code: um caso parecido, resolvido, depois da última pista
    files: dict[str, str] = field(default_factory=dict)  # shell: terminal a fingir que responde e deixa errar

    @property
    def page(self) -> bool:
        """lab: a máquina serve um site (lab_image/liga-site), e o jogo mostra-o ao lado do VS Code."""
        return "liga-site" in self.setup

    @property
    def site_files(self) -> list[str]:
        """lab com página: os ficheiros de que o enunciado fala, pela ordem em que aparecem; sem nenhum, a página de entrada."""
        return re.findall(r"[\w-][\w/-]*\.(?:html|css|js|ts|txt)\b", self.prompt) or ["index.html"]


@dataclass(frozen=True)
class Level:
    id: str
    world: int
    number: int
    title: str
    kind: str
    roadmap: str
    cards: tuple[Card, ...] = ()
    exercises: tuple[Exercise, ...] = ()
    links: tuple[Link, ...] = field(default=())
    reference: str = ""              # cartão de consulta (só lições)
    boss: Boss | None = None
    format: str = "classic"          # um de LEVEL_FORMATS
    ticket: int = 0                  # case: número do pedido
    hook: str = ""                   # case: a situação que abre o nível
    minutes: int = 0                 # duração estimada (0: desconhecida)
    teaser: str = ""                 # case: anúncio mostrado no resultado do nível anterior
    guess: Guess | None = None       # case: palpite de abertura
    review: tuple[Exercise, ...] = ()  # perguntas que só aparecem na revisão espaçada
