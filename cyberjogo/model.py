"""Estruturas de dados do conteúdo: níveis, cartões e exercícios."""

from dataclasses import dataclass, field

LEVEL_KINDS = ("lesson", "zone_boss", "world_boss")
EXERCISE_TYPES = ("choice", "truefalse", "short", "order", "code", "mission")
ZONE_SIZE = 5
WORLD_NAMES = {
    1: "Fundamentos de TI", 2: "Sistemas operativos e linha de comandos", 3: "Redes",
    4: "Ferramentas de rede e diagnóstico", 5: "Conceitos de segurança e criptografia",
    6: "Ataques", 7: "Defesa, deteção e resposta", 8: "Cloud",
    9: "Normas, equipas e rumo", 10: "Final",
}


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
class Boss:
    statement: str = ""              # world_boss
    criteria: tuple[str, ...] = ()   # world_boss
    lab_node: str = ""               # world_boss
    title: str = ""                  # world_boss
    tool: str = ""                   # zone_boss: nome da ferramenta
    flag: str = ""                   # zone_boss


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
