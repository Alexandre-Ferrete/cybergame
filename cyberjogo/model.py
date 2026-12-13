"""Estruturas de dados do conteúdo: níveis, cartões e exercícios."""

from dataclasses import dataclass, field

LEVEL_KINDS = ("lesson", "zone_boss", "world_boss")
EXERCISE_TYPES = ("choice", "truefalse", "short", "order")


@dataclass(frozen=True)
class Link:
    label: str
    url: str


@dataclass(frozen=True)
class Card:
    title: str
    text: str


@dataclass(frozen=True)
class Exercise:
    type: str
    prompt: str
    explanation: str = ""
    options: tuple[str, ...] = ()   # choice
    answer: int | bool | None = None  # choice: índice (base 0); truefalse: bool
    answers: tuple[str, ...] = ()   # short: respostas aceites
    items: tuple[str, ...] = ()     # order: itens pela ordem certa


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
