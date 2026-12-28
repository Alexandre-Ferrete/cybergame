"""Correção dos exercícios e pontuação de uma lição. Só funções puras."""

import re
import unicodedata

from . import practice
from .model import Exercise

PASS_RATIO = 0.7          # parte dos exercícios que tem de ficar resolvida, à primeira ou não
TWO_STAR_MISSES = 1       # falhas à primeira que ainda dão a segunda estrela
# Pontuação que não conta quando está no fim de uma resposta escrita.
_FINAL_PUNCTUATION = ".,;:!?"


def normalise(text: str) -> str:
    """Ignora maiúsculas, acentos, espaços a mais e pontuação final ao comparar respostas."""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(without_accents.split()).rstrip(_FINAL_PUNCTUATION + " ")


def _bare(text: str) -> str:
    """A resposta sem o que se escreve à volta dela: aspas, o artigo e o ./ de um ficheiro."""
    return re.sub(r"^(?:(?:o|a|os|as|e|em|no|na) )?(?:\./)?", "", normalise(text).strip("\"'`"))


def _accepted(exercise: Exercise, answer: str) -> bool:
    accepted = {normalise(a) for a in exercise.answers}
    return normalise(answer) in accepted or (exercise.expect != "command" and _bare(answer) in accepted)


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
        return _accepted(exercise, answer)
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
    if exercise.files:
        return practice.solves(exercise.files, exercise.answers[0], practice.run(exercise.files, practice.HOME, answer))
    if _accepted(exercise, answer):
        return True
    collapsed = " ".join(answer.split())
    return bool(exercise.patterns) and all(
        re.search(pattern, collapsed, re.IGNORECASE) for pattern in exercise.patterns
    )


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


def passed(unsolved: int, total: int) -> bool:
    """Passa quem resolve a parte pedida dos exercícios. Errar primeiro e acertar depois conta como resolver."""
    return total > 0 and ratio(total - unsolved, total) >= PASS_RATIO


def stars(missed: int, unsolved: int, total: int) -> int:
    """Estrelas ganhas numa lição. `missed`: falhados à primeira; `unsolved`: os que ficaram por resolver.
    A terceira só vem da revisão espaçada."""
    if not passed(unsolved, total):
        return 0
    return 2 if missed <= TWO_STAR_MISSES and not unsolved else 1
