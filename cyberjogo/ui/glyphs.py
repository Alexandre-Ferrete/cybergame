"""Ecrã de teste de caracteres e cores (V7.13), aberto com `--teste-glifos`.

Serve para o jogador confirmar o que o terminal dele mostra. As cores vêm só de `theme`.
"""

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Footer, Static

from .. import art
from . import theme

SWATCH = "████"
INSTRUCTIONS = (
    "Confirma três coisas: as linhas das molduras estão alinhadas, os blocos não têm falhas "
    "nem riscos entre eles, e vês 5 cores distintas na paleta. "
    "Setas para deslocar, q ou Escape para sair."
)


def palette_text() -> Text:
    """Uma linha por cor da paleta: o nome em português e uma amostra nessa cor."""
    text = Text()
    for name, label in theme.LABELS.items():
        if text:
            text.append("\n")
        text.append(f"{label:<9}", style=theme.style("text"))
        text.append(SWATCH, style=theme.style(name))
    return text


class GlyphApp(App):
    TITLE = "Cyberjogo: teste de caracteres"
    CSS = f"""
    #instructions {{ padding: 0 1; color: {theme.PALETTE["text"]}; }}
    #samples {{ height: auto; }}
    #glyphs {{ width: auto; padding: 0 1; color: {theme.PALETTE["text"]}; }}
    #palette {{
        width: 20; height: auto; padding: 0 1;
        border: round {theme.PALETTE["frame"]}; border-title-color: {theme.PALETTE["frame"]};
    }}
    """
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = [
        Binding("q", "quit", "Sair"),
        Binding("escape", "quit", "Sair"),
    ]

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="glyph-scroll"):
            yield Static(INSTRUCTIONS, id="instructions", markup=False)
            with Horizontal(id="samples"):
                yield Static(Text("\n".join(art.glyph_sample())), id="glyphs", markup=False)
                palette = Static(palette_text(), id="palette", markup=False)
                palette.border_title = "Paleta"
                yield palette
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#glyph-scroll").focus()
