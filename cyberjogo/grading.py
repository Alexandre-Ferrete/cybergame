"""Correção dos exercícios e pontuação de uma lição. Só funções puras."""

from .model import Exercise

PASS_RATIO = 0.7
TWO_STAR_RATIO = 0.9


def normalise(text: str) -> str:
    """Ignora maiúsculas e espaços a mais ao comparar respostas escritas."""
    return " ".join(text.casefold().split())


def grade(exercise: Exercise, answer) -> bool:
    """Diz se a resposta está certa.

    choice: índice da opção; truefalse: bool; short: texto;
    order: sequência de itens pela ordem dada pelo jogador.
    """
    if exercise.type == "choice":
        return answer == exercise.answer
    if exercise.type == "truefalse":
        return answer is exercise.answer
    if exercise.type == "short":
        return normalise(answer) in {normalise(a) for a in exercise.answers}
    return tuple(answer) == exercise.items


def parse_order(text: str, shown: tuple[str, ...]) -> tuple[str, ...] | None:
    """Converte "3 1 2" nos itens correspondentes da lista mostrada.

    Devolve None se o texto não for uma permutação válida de 1..n.
    """
    try:
        positions = [int(part) for part in text.replace(",", " ").split()]
    except ValueError:
        return None
    if sorted(positions) != list(range(1, len(shown) + 1)):
        return None
    return tuple(shown[p - 1] for p in positions)


def correct_answer_text(exercise: Exercise) -> str:
    if exercise.type == "choice":
        return exercise.options[exercise.answer]
    if exercise.type == "truefalse":
        return "Verdadeiro" if exercise.answer else "Falso"
    if exercise.type == "short":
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
