"""Diagramas e arte gerados por código. Funções puras que devolvem linhas de texto.

Cada carácter usado ocupa uma coluna no terminal. O conteúdo descreve o diagrama
(model.Diagram) e este módulo desenha-o; nenhuma moldura é desenhada à mão.
"""

from .model import Diagram

MAX_WIDTH = 72
BAR_WIDTH = 24
_GAP = 5                      # colunas entre duas caixas seguidas
_ARROW = " ──▶ "
EMBLEM_MAX_COLUMNS = 16
EMBLEM_MAX_ROWS = 8
_HALF_BLOCKS = {("#", "#"): "█", ("#", "."): "▀", (".", "#"): "▄", (".", "."): " "}


def _check_count(name: str, items, labels) -> None:
    if items and len(items) != len(labels):
        raise ValueError(f"'{name}' tem {len(items)} elementos e 'labels' tem {len(labels)}")


def boxes_lines(labels, notes=(), arrows=True) -> tuple[str, ...]:
    """Caixas lado a lado, ligadas por setas (ou só separadas por espaços)."""
    _check_count("notes", notes, labels)
    notes = tuple(notes) or ("",) * len(labels)
    widths = [max(len(label), len(note)) + 2 for label, note in zip(labels, notes)]
    gap = " " * _GAP
    top = gap.join("┌" + "─" * w + "┐" for w in widths)
    bottom = gap.join("└" + "─" * w + "┘" for w in widths)
    label_line = (_ARROW if arrows else gap).join(
        "│" + label.center(w) + "│" for label, w in zip(labels, widths)
    )
    lines = [top, label_line]
    if any(notes):
        lines.append(gap.join("│" + note.center(w) + "│" for note, w in zip(notes, widths)))
    lines.append(bottom)
    return tuple(lines)


def chain_lines(labels) -> tuple[str, ...]:
    """Cadeia vertical de passos numerados, ligados por setas para baixo."""
    lines = []
    for number, label in enumerate(labels, start=1):
        if number > 1:
            lines.append("   ▼")
        lines.append(f"{number:>2} ● {label}")
    return tuple(lines)


def bars_lines(labels, values, notes=()) -> tuple[str, ...]:
    """Barras horizontais proporcionais aos valores; o maior ocupa BAR_WIDTH."""
    if len(values) != len(labels):
        raise ValueError("'values' tem de ter um inteiro por label")
    _check_count("notes", notes, labels)
    if any(value < 1 for value in values):
        raise ValueError("os valores de 'values' têm de ser maiores ou iguais a 1")
    notes = tuple(notes) or ("",) * len(labels)
    label_width = max(len(label) for label in labels)
    top = max(values)
    lines = []
    for label, value, note in zip(labels, values, notes):
        bar = "█" * max(1, round(value * BAR_WIDTH / top))
        line = label.ljust(label_width) + "  " + bar
        if note:
            line = line.ljust(label_width + 2 + BAR_WIDTH) + "  " + note
        lines.append(line)
    return tuple(lines)


def diagram_lines(diagram: Diagram) -> tuple[str, ...]:
    """Desenha um Diagram. ValueError se não couber em MAX_WIDTH ou estiver mal formado."""
    if diagram.kind == "boxes":
        lines = boxes_lines(diagram.labels, diagram.notes, diagram.arrows)
    elif diagram.kind == "chain":
        lines = chain_lines(diagram.labels)
    elif diagram.kind == "bars":
        lines = bars_lines(diagram.labels, diagram.values, diagram.notes)
    else:
        raise ValueError(f"tipo de diagrama desconhecido: '{diagram.kind}'")
    if diagram.caption:
        lines += (diagram.caption,)
    widest = max(len(line) for line in lines)
    if widest > MAX_WIDTH:
        raise ValueError(f"o diagrama tem {widest} colunas e o máximo é {MAX_WIDTH}")
    return lines


def progress_bar(done: int, total: int, width: int) -> str:
    """Barra de `width` caracteres; só fica cheia quando done == total."""
    if total < 1 or width < 1 or not 0 <= done <= total:
        raise ValueError("progress_bar precisa de total >= 1, width >= 1 e 0 <= done <= total")
    filled = width * done // total
    return "█" * filled + "░" * (width - filled)


def track_line(misses: int, limit: int) -> str:
    """Pista do intruso num boss: avança uma casa por erro até chegar ao alvo."""
    if misses < 0 or limit < 0:
        raise ValueError("track_line precisa de misses >= 0 e limit >= 0")
    position = min(misses, limit + 1)
    cells = []
    for index in range(limit + 1):
        if index < position:
            cells.append("×")
        elif index == position:
            cells.append("▲")
        else:
            cells.append("·")
    cells.append("▲" if position == limit + 1 else "◆")
    return "─".join(cells)


def emblem_lines(rows) -> tuple[str, ...]:
    """Converte linhas de '#' e '.' em meios blocos: cada par de linhas dá uma linha."""
    rows = tuple(rows)
    if not 2 <= len(rows) <= EMBLEM_MAX_ROWS or len(rows) % 2:
        raise ValueError(f"o emblema tem de ter um número par de linhas, de 2 a {EMBLEM_MAX_ROWS}")
    if not all(isinstance(row, str) for row in rows):
        raise ValueError("as linhas do emblema têm de ser texto")
    width = len(rows[0])
    if not 1 <= width <= EMBLEM_MAX_COLUMNS or any(len(row) != width for row in rows):
        raise ValueError(
            f"as linhas do emblema têm de ter todas o mesmo comprimento, de 1 a {EMBLEM_MAX_COLUMNS}"
        )
    if any(set(row) - {"#", "."} for row in rows):
        raise ValueError("as linhas do emblema só podem ter '#' e '.'")
    return tuple(
        "".join(_HALF_BLOCKS[pair] for pair in zip(upper, lower))
        for upper, lower in zip(rows[::2], rows[1::2])
    )


def glyph_sample() -> tuple[str, ...]:
    """Linhas do ecrã de teste de caracteres: todos os símbolos e um exemplo de cada desenho."""
    return (
        "Molduras:  ┌─┐  ╭─╮",
        "           │ │  │ │",
        "           └─┘  ╰─╯",
        "Blocos:    █ ▓ ▒ ░ ▀ ▄ ▌ ▐",
        "Símbolos:  ▶ ▼ ● ◉ ○ ◆ ◇ ▲ × · ✔ ✘ ★ ☆",
        "",
        *boxes_lines(("RAM", "Disco"), ("volátil", "persistente")),
        "",
        *chain_lines(("Botão de ligar", "Firmware", "Bootloader")),
        "",
        *bars_lines(("NFC", "Bluetooth", "WiFi"), (1, 10, 50), ("cm", "", "dezenas de m")),
        "",
        "Progresso: " + progress_bar(3, 5, 20),
        "Intruso:   " + track_line(2, 3),
        "",
        *emblem_lines(("#..##..#", "########", ".######.", "..####..")),
    )
