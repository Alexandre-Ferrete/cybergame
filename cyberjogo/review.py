"""Revisão de turno: rever relatórios já fechados e encontrar o erro, se houver.

Lógica pura: não lê ficheiros nem o relógio, e não mexe no progresso.
"""

from dataclasses import dataclass

ROUND_SIZE = 5
APPROVE = 0                       # "linha" escolhida por quem aprova o relatório

# Pontos por (acertou, tinha a certeza). Dizer que se tem a certeza só compensa
# quando a probabilidade de acertar passa de 2/3 (4p - 2 > p).
POINTS = {(True, True): 2, (True, False): 1, (False, False): 0, (False, True): -2}
MAX_POINTS = max(POINTS.values())


@dataclass(frozen=True)
class Report:
    id: str
    level: str                    # id do nível que ensina o que é preciso saber
    title: str
    evidence: str
    lines: tuple[str, ...]
    wrong: int                    # número da linha errada, a contar de 1; APPROVE se estiver tudo certo
    correction: str               # o que a linha devia dizer; vazio se estiver tudo certo
    why: str
    consequence: str              # o que acontecia se seguisse assim; vazio se estiver tudo certo
    rule: str


@dataclass(frozen=True)
class Decision:
    report: Report
    line: int
    sure: bool

    @property
    def correct(self) -> bool:
        return self.line == self.report.wrong

    @property
    def points(self) -> int:
        return POINTS[self.correct, self.sure]

    @property
    def outcome(self) -> str:
        """caught, approved, missed (deixou passar), unfair (devolveu um certo) ou wrong_line."""
        if self.correct:
            return "approved" if self.line == APPROVE else "caught"
        if self.line == APPROVE:
            return "missed"
        return "unfair" if self.report.wrong == APPROVE else "wrong_line"


def decide(report: Report, line: int, sure: bool) -> Decision:
    if not APPROVE <= line <= len(report.lines):
        raise ValueError(f"linha inexistente: {line}")
    return Decision(report, line, sure)


def available(reports, passed_levels) -> list[Report]:
    return [report for report in reports if report.level in passed_levels]


def deal(reports, last_results: dict[str, bool], rng) -> list[Report]:
    """Uma ronda: primeiro os que nunca saíram, depois os falhados, depois os acertados.

    `last_results` diz, por id de relatório, se a última decisão estava certa.
    """
    order = list(reports)
    rng.shuffle(order)
    order.sort(key=lambda report: {None: 0, False: 1, True: 2}[last_results.get(report.id)])
    chosen = order[:ROUND_SIZE]
    rng.shuffle(chosen)           # a posição não pode dizer se é novo ou repetido
    return chosen


def tally(decisions) -> dict:
    sure = [decision for decision in decisions if decision.sure]
    return {
        "points": sum(decision.points for decision in decisions),
        "max_points": MAX_POINTS * len(decisions),
        "total": len(decisions),
        "correct": sum(decision.correct for decision in decisions),
        "sure": len(sure),
        "sure_correct": sum(decision.correct for decision in sure),
    }
