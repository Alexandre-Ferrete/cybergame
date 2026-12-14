"""Ecrã do boss de mundo: enunciado, ficheiro de entrega e registo da entrega."""

from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, Static

from .. import delivery, rewards, workspace
from ..model import Level
from .lesson import link_lines, open_in_editor, rank_line, week_line


def date_text(stamp: str) -> str:
    """Dia da entrega (AAAA-MM-DD): os primeiros 10 caracteres da data guardada."""
    return str(stamp)[:10]


class WorldBossScreen(Screen):
    """Boss de mundo: o trabalho é feito fora do jogo e avaliado pelo tutor."""

    DEFAULT_CSS = """
    WorldBossScreen #where, WorldBossScreen #hint { padding: 0 2; color: $text-muted; }
    /* width 100%: com 1fr, a margem lateral dos campos encolhia o texto 4 colunas. */
    WorldBossScreen #scroll { padding: 1 2; width: 100%; height: 1fr; }
    WorldBossScreen #title { text-style: bold; margin-bottom: 1; }
    WorldBossScreen #feedback { margin-top: 1; }
    WorldBossScreen .field { height: 1; margin: 0 2; }
    WorldBossScreen .field Static { width: 22; color: $text-muted; }
    WorldBossScreen .field Input { width: 1fr; }
    """

    BINDINGS = [
        Binding("enter", "advance", "Voltar ao mapa"),
        Binding("f4", "editor", "Editor"),
        # Duas ações para a mesma tecla: só uma está ativa de cada vez (ver check_action).
        Binding("f5", "deliver", "Marcar como entregue"),
        Binding("f5", "update", "Guardar nota e comentário"),
        Binding("escape", "leave", "Sair"),
        Binding("pageup", "scroll(-10)", show=False, priority=True),
        Binding("pagedown", "scroll(10)", show=False, priority=True),
    ]

    def __init__(self, level: Level) -> None:
        super().__init__()
        self.level = level
        self.phase = "open"
        self.delivery_path: Path | None = None
        self.delivered = False                          # já havia uma entrega quando o ecrã abriu
        self.confirm_pending = False                    # o F5 seguinte entrega mesmo sem resposta no ficheiro
        self.outcome: dict | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="where")
        with VerticalScroll(id="scroll"):
            yield Static(id="title")
            yield Static(id="body")
            yield Static(id="feedback")
        with Horizontal(classes="field", id="grade-row"):
            yield Static("Nota do tutor:")
            yield Input(id="grade", placeholder="opcional", compact=True)
        with Horizontal(classes="field", id="note-row"):
            yield Static("Comentário do tutor:")
            yield Input(id="note", placeholder="opcional", compact=True)
        yield Static(id="hint")
        yield Footer()

    def on_mount(self) -> None:
        self.delivery_path = workspace.delivery_file(self.app.state_path, self.level)
        delivery.write_delivery(self.delivery_path, self.level)
        stored = self.app.state["world_bosses"].get(self.level.id)
        self.delivered = bool(stored)
        if stored:
            self.query_one("#grade", Input).value = stored.get("grade", "")
            self.query_one("#note", Input).value = stored.get("note", "")
        else:
            self._hide_fields()  # não há nota de um trabalho que ainda não foi entregue

        self.query_one("#where", Static).update(
            Text(f"Nível {self.level.number} · {self.level.title} · Boss de mundo")
        )
        self.query_one("#title", Static).update(Text(self.level.title))
        self.query_one("#body", Static).update(Text("\n".join(self._open_lines(stored))))
        if self.delivered:
            self._set_hint("F5 guarda nota e comentário · Tab muda de campo · F4 ficheiro · PgDn desce")
        else:
            self._set_hint("F4 ficheiro · F5 marca como entregue · PgDn desce")
        self.refresh_bindings()
        # Num boss já entregue vem-se cá escrever a nota: o que se teclar não se pode perder.
        self.query_one("#grade" if self.delivered else "#scroll").focus()

    # --- apresentação -----------------------------------------------------

    def _set_hint(self, hint: str) -> None:
        self.query_one("#hint", Static).update(Text(hint))

    def _hide_fields(self) -> None:
        for selector in ("#grade-row", "#note-row", "#grade", "#note"):
            self.query_one(selector).display = False

    def _has_answer(self) -> bool:
        """O ficheiro de entrega existe e já não é só o modelo criado pelo jogo."""
        try:
            text = self.delivery_path.read_text(encoding="utf-8")
        except OSError:
            return False
        except UnicodeDecodeError:
            return True  # não é o modelo: alguém escreveu lá outra coisa
        return text.strip() != delivery.delivery_text(self.level).strip()

    def _open_lines(self, stored: dict | None) -> list[str]:
        boss = self.level.boss
        if stored:
            lines = [
                f"Trabalho entregue em {date_text(stored.get('delivered_at'))}.",
                "",
                "Quando o tutor responder, escreve a nota e o comentário nos campos em baixo "
                "(Tab muda de campo) e carrega em F5 para os guardar. Não há XP novo.",
                "",
                "O ficheiro que entregaste:",
                str(self.delivery_path),
                "",
            ]
        else:
            lines = [
                "O teu ficheiro de entrega:",
                str(self.delivery_path),
                "",
                "Escreve a resposta nesse ficheiro, envia-o ao tutor e carrega em F5 para o marcar como entregue. "
                "Quando o tutor responder, volta aqui para registar a nota e o comentário. "
                "A entrega vale o objetivo da semana.",
                "",
            ]
        for card in self.level.cards:
            lines += [card.title, card.text.strip(), ""]
        lines += ["Enunciado", boss.statement.strip(), "", "Critérios"]
        lines += [f"  - {criterion}" for criterion in boss.criteria]
        return lines

    def _result_lines(self) -> list[str]:
        outcome = self.outcome
        boss = self.level.boss
        stored = self.app.state["world_bosses"][self.level.id]
        if not outcome["first_time"]:
            lines = ["Nota e comentário guardados. Não há XP novo: o boss já estava entregue."]
        else:
            lines = [f"Trabalho marcado como entregue.   XP ganho: {outcome['xp']}"]
        lines += [f"Entregue em {date_text(stored['delivered_at'])}.", f"Ficheiro: {stored['path']}"]
        if stored["grade"]:
            lines.append(f"Nota do tutor: {stored['grade']}")
        if stored["note"]:
            lines.append(f"Comentário do tutor: {stored['note']}")
        if outcome["loot"]:
            lines += ["", "Novo no teu inventário (tecla i no mapa):"]
        for item in outcome["loot"]:
            if item["kind"] == "lab_node":
                lines.append(f"  Nó do laboratório: {boss.lab_node}")
            elif item["kind"] == "title":
                lines.append(f"  Título: {boss.title} (fica ativo)")
        rank_up = rank_line(outcome)
        if rank_up:
            lines += ["", rank_up]
        lines += ["", week_line(self.app.state, outcome)]
        if outcome["first_time"]:
            lines += [
                "Entregar um boss de mundo vale o objetivo inteiro da semana.",
                "",
                "Não te esqueças de enviar o ficheiro ao tutor.",
            ]
        return lines + link_lines(self.level)

    def action_scroll(self, lines: int) -> None:
        self.query_one("#scroll", VerticalScroll).scroll_relative(y=lines, animate=False)

    # --- teclas -----------------------------------------------------------

    def check_action(self, action: str, parameters: tuple) -> bool:
        if action == "editor":
            return self.phase == "open"
        if action == "deliver":
            return self.phase == "open" and not self.delivered
        if action == "update":
            return self.phase == "open" and self.delivered
        if action == "advance":
            return self.phase == "done"
        return True

    def action_editor(self) -> None:
        if self.phase != "open":
            return
        problem = open_in_editor(self.app, self.delivery_path)
        if self.delivered:
            message = problem or "Editor fechado."
        else:
            message = problem or "Editor fechado. Quando enviares o ficheiro ao tutor, carrega em F5."
        self.query_one("#feedback", Static).update(Text(message))
        self.query_one("#scroll", VerticalScroll).scroll_end(animate=False)

    def action_update(self) -> None:
        """Guarda a nota e o comentário de um boss já entregue (o mesmo registo, sem XP novo)."""
        if self.phase == "open":
            self._record()

    def action_deliver(self) -> None:
        """Marca como entregue. Com o ficheiro ainda sem resposta, só o segundo F5 entrega."""
        if self.phase != "open":
            return
        if not self.confirm_pending and not self._has_answer():
            self.confirm_pending = True
            self.query_one("#feedback", Static).update(Text(
                "O ficheiro de entrega ainda não tem resposta. "
                "Carrega em F5 outra vez para o marcar como entregue na mesma, ou em F4 para o abrir."
            ))
            self.query_one("#scroll", VerticalScroll).scroll_end(animate=False)
            return
        self._record()

    def _record(self) -> None:
        state = self.app.state
        self.outcome = rewards.record_world_boss(
            state,
            self.level.id,
            self.app.clock(),
            grade=self.query_one("#grade", Input).value.strip(),
            note=self.query_one("#note", Input).value.strip(),
            path=str(self.delivery_path),
        )
        self.app.sync_week()
        self.app.save_state()  # se falhar, a aplicação avisa e o ecrã segue na mesma

        self.phase = "done"
        self.refresh_bindings()
        self._hide_fields()
        self.query_one("#where", Static).update(Text(f"Nível {self.level.number} · {self.level.title} · Resultado"))
        title = "Boss de mundo entregue" if self.outcome["first_time"] else "Nota e comentário guardados"
        self.query_one("#title", Static).update(Text(title))
        self.query_one("#body", Static).update(Text("\n".join(self._result_lines())))
        self.query_one("#feedback", Static).update(Text())
        self._set_hint("Enter para voltar ao mapa · PgUp/PgDn deslocam o texto")
        scroll = self.query_one("#scroll", VerticalScroll)
        scroll.scroll_home(animate=False)
        scroll.focus()

    def action_advance(self) -> None:
        if self.phase == "done":
            self.dismiss()

    def action_leave(self) -> None:
        self.dismiss()
