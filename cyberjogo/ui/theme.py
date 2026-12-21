"""Paleta da consola: cinco cores fixas, cada uma com um significado (V7.8).

Os ecrãs novos só usam estas cores. Este módulo não importa nenhum outro da interface.
"""

PALETTE = {
    "safe": "#5fd787",     # seguro ou feito
    "current": "#5fd7ff",  # o que está em curso ou escolhido
    "threat": "#ff5f5f",   # ameaça ou erro
    "frame": "#8a8fa8",    # molduras e texto secundário
    "text": "#d7d7d7",     # texto normal
}

LABELS = {"safe": "seguro", "current": "atual", "threat": "ameaça", "frame": "moldura", "text": "texto"}


def style(name: str, bold: bool = False) -> str:
    """Estilo Rich com a cor da paleta; KeyError para um nome que não existe."""
    colour = PALETTE[name]
    return f"bold {colour}" if bold else colour
