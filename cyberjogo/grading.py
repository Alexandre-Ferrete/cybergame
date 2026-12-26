"""Correção dos exercícios e pontuação de uma lição. Só funções puras."""

import re
import unicodedata

from .model import Exercise

PASS_RATIO = 0.7
TWO_STAR_RATIO = 0.9
# Pontuação que não conta quando está no fim de uma resposta escrita.
_FINAL_PUNCTUATION = ".,;:!?"


def normalise(text: str) -> str:
    """Ignora maiúsculas, acentos, espaços a mais e pontuação final ao comparar respostas."""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(without_accents.split()).rstrip(_FINAL_PUNCTUATION + " ")


def grade(exercise: Exercise, answer) -> bool:
    """Diz se a resposta está certa.

    choice: índice da opção; truefalse: bool; short: texto;
    order: sequência de itens pela ordem dada pelo jogador;
    mission: o texto colado (com patterns) ou True (com confirm);
    shell: o texto escrito.
    Os exercícios code são corrigidos por runner.run_checks.
    """
    if exercise.type == "code":
        raise ValueError("um exercício code corrige-se com runner.run_checks")
    if exercise.type == "lab":
        raise ValueError("um laboratório corrige-se com lab.Machine.check")
    if exercise.type == "mission":
        return _grade_mission(exercise, answer)
    if exercise.type == "shell":
        return _grade_shell(exercise, answer)
    if exercise.type == "choice":
        return answer == exercise.answer
    if exercise.type == "truefalse":
        return answer is exercise.answer
    if exercise.type == "short":
        return normalise(answer) in {normalise(a) for a in exercise.answers}
    return tuple(answer) == exercise.items


def _grade_mission(exercise: Exercise, answer) -> bool:
    if exercise.confirm:
        return answer is True
    if not isinstance(answer, str) or not answer.strip():
        return False
    flags = re.IGNORECASE | re.MULTILINE
    return all(re.search(pattern, answer, flags) for pattern in exercise.patterns)


def _grade_shell(exercise: Exercise, answer) -> bool:
    """Certo se igual a uma das respostas aceites ou se todos os patterns aparecem."""
    if not isinstance(answer, str) or not answer.strip():
        return False
    if normalise(answer) in {normalise(a) for a in exercise.answers}:
        return True
    collapsed = " ".join(answer.split())
    return bool(exercise.patterns) and all(
        re.search(pattern, collapsed, re.IGNORECASE) for pattern in exercise.patterns
    )


def parse_order(text: str, shown: tuple[str, ...]) -> tuple[str, ...] | None:
    """Converte "3 1 2" nos itens correspondentes da lista mostrada.

    Com 9 itens ou menos aceita também os algarismos todos juntos ("312").
    Devolve None se o texto não for uma permutação válida de 1..n.
    """
    compact = text.strip()
    if len(shown) <= 9 and len(compact) == len(shown) and compact.isascii() and compact.isdigit():
        parts = list(compact)
    else:
        parts = text.replace(",", " ").split()
    try:
        positions = [int(part) for part in parts]
    except ValueError:
        return None
    if sorted(positions) != list(range(1, len(shown) + 1)):
        return None
    return tuple(shown[p - 1] for p in positions)


def correct_answer_text(exercise: Exercise) -> str:
    if exercise.type in ("code", "mission", "lab"):
        raise ValueError("o jogo nunca mostra a solução de um exercício code, mission ou lab")
    if exercise.type == "choice":
        return exercise.options[exercise.answer]
    if exercise.type == "truefalse":
        return "Verdadeiro" if exercise.answer else "Falso"
    if exercise.type in ("short", "shell"):
        return exercise.answers[0]
    return " → ".join(exercise.items)


def ratio(first_try_correct: int, total: int) -> float:
    return first_try_correct / total if total else 0.0


def stars(score: float) -> int:
    """Estrelas ganhas numa lição. A terceira só vem da revisão espaçada."""
    if score >= TWO_STAR_RATIO:
        return 2
    if score >= PASS_RATIO:
        return 1
    return 0
