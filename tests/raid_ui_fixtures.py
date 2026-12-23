"""Cenários sintéticos do raid para os testes da interface e do registo (V8.2, V8.5, V8.10).

Os cenários são construídos diretamente com as dataclasses de `cyberjogo.raid` (V8.2),
sem passar pelo conteúdo. O módulo é importado dentro das funções, para que a falta
de `cyberjogo/raid.py` faça falhar só os testes que precisam dele.

Os textos são marcas reconhecíveis (por exemplo `EVID-W1A`), para que as verificações
sejam exatas. Nenhum texto usa palavras proibidas de V8.1, e só há caracteres ASCII.
"""

from pathlib import Path

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo" / "cyber"

ALLOWED_GLYPHS = "┌─┐│└┘╭╮╰╯█▓▒░▀▄▌▐▶▼●◉○◆◇▲×·★☆"   # V8.1
FORBIDDEN_WORDS = ("certo", "certa", "errado", "errada", "correto", "correta", "incorreto",
                   "incorreta", "pontuação")                  # V8.1
STATE_GLYPHS = {"unknown": "·", "clean": "○", "suspect": "◉", "compromised": "×", "isolated": "◇"}
STATE_WORDS = {"unknown": "por ver", "clean": "limpo", "suspect": "suspeito",
               "compromised": "comprometido", "isolated": "isolado"}
ACTION_KEYS = "123456789abc"                                   # V8.2


def raid():
    from cyberjogo import raid as module

    return module


def words(count: int, first: str, last: str, filler: str = "dados") -> str:
    """Texto de `count` palavras que começa por `first` e acaba em `last`.

    V8.4 limita as palavras, não o tamanho delas: o enchimento usa uma palavra de 5 letras,
    perto do tamanho médio de uma palavra em português.
    """
    assert count >= 2
    return " ".join([first] + [filler] * (count - 2) + [last])


# =============================================================================
# Exemplo normativo de V8.5 (ids, números e listas exatos; textos marcados)
# =============================================================================

EXAMPLE_ID = "exemplo"
EXAMPLE_TITLE = "TITULO-EXEMPLO"
EXAMPLE_BRIEFING = "BRIEFING-EXEMPLO o cliente pediu uma auditoria a rede do escritorio."

DEVICE_NAMES = {"router": "DEV-ROUTER", "pc": "DEV-PC", "nas": "DEV-NAS", "imp": "DEV-IMP"}
CONTROL_NAMES = {"c_log": "CTL-LOG-NOME", "c_wpa3": "CTL-WPA3-NOME", "c_usb": "CTL-USB-NOME",
                 "c_inv": "CTL-INV-NOME", "c_bkp": "CTL-BKP-NOME"}
CONTROL_TEXTS = {key: f"TXT-{key.upper()} o que este controlo mostra" for key in CONTROL_NAMES}

LABELS = {
    "ver_wifi": "LBL-VER-WIFI",
    "ver_inventario": "LBL-VER-INVENTARIO",
    "ver_pc": "LBL-VER-PC",
    "mudar_wifi": "LBL-MUDAR-WIFI",
    "desligar_pc": "LBL-DESLIGAR-PC",
    "isolar_nas": "LBL-ISOLAR-NAS",
    "repor_copia": "LBL-REPOR-COPIA",
}
RESULTS = {
    "mudar_wifi": "RES-MUDAR-WIFI",
    "desligar_pc": "RES-DESLIGAR-PC",
    "isolar_nas": "RES-ISOLAR-NAS",
    "repor_copia": "RES-REPOR-COPIA",
}
ACTION_LOSS = {"desligar_pc": "PERDA-DESLIGAR-PC"}

# Evidências e intel por (ação, variante).
EVIDENCE = {
    ("ver_wifi", 0): "EVID-W0A router 192.168.1.1\nEVID-W0B cliente novo 192.168.1.66",
    ("ver_wifi", 1): "EVID-W1A router 192.168.1.1\nEVID-W1B clientes conhecidos: 3",
    ("ver_inventario", 0): "EVID-I0A inventario com uma entrada a mais",
    ("ver_inventario", 1): "EVID-I1A inventario sem novidades",
    ("ver_pc", 0): "EVID-P0A usb 1-1: new device",
    ("ver_pc", 1): "EVID-P1A nada de invulgar no dmesg",
}
INTEL = {key: f"INTEL-{key[0].upper()}-{key[1]} explica o que esta saida quer dizer." for key in EVIDENCE}

TACTICS = {"a": ("TATICA-A1 entra pela rede sem fios", "TATICA-A2 procura ficheiros partilhados"),
           "b": ("TATICA-B1 usa uma pen USB", "TATICA-B2 fica no PC da rececao")}
PROFILE_NAMES = {"a": "PERFIL-A-NOME", "b": "PERFIL-B-NOME"}

STEP_IDS = ("a1", "a2", "a3", "b1", "b2", "b3")
STEP_TEXTS = {step: f"PASSO-{step.upper()}-TXT" for step in STEP_IDS}
STEP_WEAKNESS = {step: f"FRAQUEZA-{step.upper()}" for step in STEP_IDS}
STEP_DEBT = {"a1": "DIVIDA-A1", "a3": "DIVIDA-A3", "b1": "DIVIDA-B1", "b3": "DIVIDA-B3"}
STEP_LOSS = {"a2": "PERDA-A2", "a3": "PERDA-A3", "b2": "PERDA-B2", "b3": "PERDA-B3"}
ALERTS = {"a1": "ALERTA-A1 o router registou um cliente novo", "b1": "ALERTA-B1 o PC montou uma pen"}
BLOCKED_ALERTS = {"a1": "BLOQUEIO-A1 o router recusou uma ligacao"}


def _variant(action: str, index: int, when=(), marks=()):
    r = raid()
    return r.Variant(when=tuple(when), evidence=EVIDENCE[(action, index)], intel=INTEL[(action, index)],
                     marks=tuple(marks))


def example_scenario(pa: str = "a", pb: str = "b", b1_alert: bool = True, b2_blocked_alert: str = ""):
    """O cenário de V8.5: ids, números e listas da especificação; textos marcados.

    Os argumentos só servem para as variantes de `variant_scenario` (os ids dos perfis,
    o alerta de `b1` e um `blocked_alert` em `b2`); por omissão é o exemplo tal e qual.
    """
    r = raid()
    devices = tuple(r.Device(id=key, name=name) for key, name in DEVICE_NAMES.items())
    controls = tuple(r.Control(id=key, name=CONTROL_NAMES[key], text=CONTROL_TEXTS[key])
                     for key in CONTROL_NAMES)
    actions = (
        r.Action(id="ver_wifi", kind="investigate", label=LABELS["ver_wifi"], device="router", cost=1,
                 variants=(_variant("ver_wifi", 0, ("step:a1",), (("router", "suspect"),)),
                           _variant("ver_wifi", 1, (), (("router", "clean"),)))),
        r.Action(id="ver_inventario", kind="investigate", label=LABELS["ver_inventario"], device="router",
                 cost=1, requires=("control:c_inv",),
                 variants=(_variant("ver_inventario", 0, (f"profile:{pb}",), (("pc", "suspect"),)),
                           _variant("ver_inventario", 1))),
        r.Action(id="ver_pc", kind="investigate", label=LABELS["ver_pc"], device="pc", cost=1,
                 variants=(_variant("ver_pc", 0, ("step:b1", "!done:desligar_pc"), (("pc", "suspect"),)),
                           _variant("ver_pc", 1, (), (("pc", "clean"),)))),
        r.Action(id="mudar_wifi", kind="contain", label=LABELS["mudar_wifi"], device="router", cost=2,
                 result=RESULTS["mudar_wifi"], resolves=("a1",)),
        r.Action(id="desligar_pc", kind="contain", label=LABELS["desligar_pc"], device="pc", cost=1,
                 result=RESULTS["desligar_pc"], isolates=("pc",), damage=1, loss=ACTION_LOSS["desligar_pc"]),
        r.Action(id="isolar_nas", kind="contain", label=LABELS["isolar_nas"], device="nas", cost=2,
                 requires=("done:ver_wifi",), result=RESULTS["isolar_nas"], isolates=("nas",)),
        r.Action(id="repor_copia", kind="contain", label=LABELS["repor_copia"], device="nas", cost=1,
                 requires=("control:c_bkp",), result=RESULTS["repor_copia"], resolves=("a3", "b3")),
    )

    alerts = dict(ALERTS)
    blocked_alerts = dict(BLOCKED_ALERTS)
    if not b1_alert:
        del alerts["b1"]
    if b2_blocked_alert:
        blocked_alerts["b2"] = b2_blocked_alert

    def step(step_id, device, damage=0, compromises=(), blocked_by=(), delayed_by=(), alert_if=()):
        return r.Step(
            id=step_id, text=STEP_TEXTS[step_id], weakness=STEP_WEAKNESS[step_id], device=device,
            damage=damage, loss=STEP_LOSS.get(step_id, ""), debt=STEP_DEBT.get(step_id, ""),
            compromises=tuple(compromises), blocked_by=tuple(blocked_by), delayed_by=tuple(delayed_by),
            alert=alerts.get(step_id, ""), blocked_alert=blocked_alerts.get(step_id, ""),
            alert_if=tuple(alert_if),
        )

    profile_a = r.Profile(id=pa, name=PROFILE_NAMES["a"], tactics=TACTICS["a"], steps=(
        step("a1", "router", delayed_by=("control:c_wpa3",), alert_if=("control:c_log",)),
        step("a2", "nas", damage=1, blocked_by=("done:mudar_wifi",)),
        step("a3", "nas", damage=2, compromises=("nas",), blocked_by=("done:isolar_nas",)),
    ))
    profile_b = r.Profile(id=pb, name=PROFILE_NAMES["b"], tactics=TACTICS["b"], steps=(
        step("b1", "pc", compromises=("pc",), blocked_by=("done:desligar_pc",), delayed_by=("control:c_usb",)),
        step("b2", "pc", damage=1, blocked_by=("done:desligar_pc",)),
        step("b3", "nas", damage=2, compromises=("nas",), blocked_by=("done:isolar_nas",)),
    ))
    return r.Scenario(
        id=EXAMPLE_ID, title=EXAMPLE_TITLE, briefing=EXAMPLE_BRIEFING, turns=4, action_points=2,
        contained_max_damage=1, devices=devices, controls=controls, actions=actions,
        profiles=(profile_a, profile_b),
    )


# Variante do exemplo para três regras de V8.10 que o exemplo normativo não exercita:
# - os ids dos perfis são palavras que não aparecem em mais lado nenhum, para verificar
#   que nenhum texto dos ecrãs de draft e de raid contém o `id` do perfil;
# - `b1` não tem alerta: depois do turno 1 contra `b`, o `pc` está realmente comprometido
#   mas o jogador não o viu (continua `"unknown"`);
# - `b2` tem um `blocked_alert`, que só pode aparecer num `"delayed"`, nunca num `"blocked"`.
VARIANT_PROFILE_IDS = ("zzperfila", "zzperfilb")
B2_BLOCKED_ALERT = "BLOQUEIO-B2 o PC recusou a leitura"


def variant_scenario():
    return example_scenario(pa=VARIANT_PROFILE_IDS[0], pb=VARIANT_PROFILE_IDS[1], b1_alert=False,
                            b2_blocked_alert=B2_BLOCKED_ALERT)


# Teclas do draft no exemplo (posição em scenario.controls, a contar de 1).
CONTROL_KEYS = {"c_log": "1", "c_wpa3": "2", "c_usb": "3", "c_inv": "4", "c_bkp": "5"}
# Teclas das ações com o draft (c_log, c_inv): V8.5 diz que são 1 a 6, por esta ordem.
KEYS_LOG_INV = {"ver_wifi": "1", "ver_inventario": "2", "ver_pc": "3", "mudar_wifi": "4",
                "desligar_pc": "5", "isolar_nas": "6"}
# Com o draft (c_log, c_wpa3) não há ver_inventario nem repor_copia.
KEYS_LOG_WPA3 = {"ver_wifi": "1", "ver_pc": "2", "mudar_wifi": "3", "desligar_pc": "4", "isolar_nas": "5"}


# =============================================================================
# Cenário máximo: todos os textos nos limites de V8.4, para os testes de tamanho
# =============================================================================

MAX_ID = "maximo"
MAX_TITLE = "TITULO-MAXIMO"
MAX_BRIEFING = words(45, "BRIEFINI", "BRIEFFIM")
MAX_DEVICE_NAMES = tuple(f"EQUIP-000{n}" for n in range(1, 7))              # 10 caracteres
MAX_CONTROL_NAMES = tuple(f"NC{n}INI segurancas NC{n}FIM" for n in range(1, 7))   # 24 caracteres
MAX_CONTROL_TEXTS = tuple(words(12, f"CT{n}INI", f"CT{n}FIM") for n in range(1, 7))
MAX_LABELS = tuple(f"AC{n:02d}INI rede do quarto AC{n:02d}FIM" for n in range(1, 13))  # 30 caracteres
MAX_PROFILE_NAMES = tuple(f"PN{n}INI nome do atacante PN{n}FIM" for n in range(1, 3))  # 30 caracteres
MAX_TACTICS = tuple(tuple(words(12, f"TA{n}{k}INI", f"TA{n}{k}FIM") for k in range(1, 4)) for n in range(1, 3))
MAX_STEP_TEXTS = ("MAXPASSO-UM-TXT", "MAXPASSO-DOIS-TXT")
MAX_STEP_WEAKNESS = ("MAXFRAQUEZA-UM", "MAXFRAQUEZA-DOIS")


def evidence_line(tag: str, number: int) -> str:
    """Linha de evidência com exatamente 56 colunas (EVIDENCE_MAX_COLUMNS) e sem espaço no fim."""
    base = f"{tag} 192.168.1.{10 + number} dev eth0 lladdr 08:00:27:4e:66:{number:02x}"
    line = base.ljust(55, ".") + "Z"
    assert len(line) == 56, line
    return line


EVIDENCE_4_LINES = tuple(evidence_line(f"EV4L{n}", n) for n in range(1, 5))
EVIDENCE_6_LINES = tuple(evidence_line(f"EV6L{n}", n) for n in range(1, 7))
INTEL_4 = words(45, "INTEL4INI", "INTEL4FIM")
INTEL_6 = words(45, "INTEL6INI", "INTEL6FIM")
# Intel de 45 palavras (o limite de V8.4, que conta palavras e não o tamanho delas) feita de
# palavras compridas: com as 6 linhas da evidência, não cabe em 24 linhas com nenhuma
# disposição (a 80 colunas dá pelo menos 2 palavras por linha, ou seja 23 linhas de intel),
# por isso o painel da evidência tem de deslocar a 80x24.
INTEL_SCROLL = words(45, "INTELLONGOINI" + "x" * 17, "INTELLONGOFIM" + "x" * 17, filler="enchimento" * 3)
MAX_SHORT_EVIDENCE = tuple(f"EVCURTA{n:02d} linha unica" for n in range(1, 13))
# Teclas das duas ações das evidências compridas.
KEY_EVIDENCE_4 = "1"
KEY_EVIDENCE_6 = "2"


def maximal_scenario(intel_6: str = INTEL_6):
    """6 equipamentos, 6 controlos, 3 táticas, 12 ações visíveis em qualquer draft, textos nos limites.

    `intel_6` é a intel da evidência de 6 linhas (tecla `KEY_EVIDENCE_6`).
    """
    r = raid()
    devices = tuple(r.Device(id=f"d{n}", name=MAX_DEVICE_NAMES[n - 1]) for n in range(1, 7))
    controls = tuple(r.Control(id=f"c{n}", name=MAX_CONTROL_NAMES[n - 1], text=MAX_CONTROL_TEXTS[n - 1])
                     for n in range(1, 7))
    actions = []
    for n in range(1, 13):
        action_id = f"acao{n:02d}"
        device = f"d{(n - 1) % 6 + 1}"
        if n == 1:
            variant = r.Variant(when=(), evidence="\n".join(EVIDENCE_4_LINES), intel=INTEL_4,
                                marks=((device, "suspect"),))
        elif n == 2:
            variant = r.Variant(when=(), evidence="\n".join(EVIDENCE_6_LINES), intel=intel_6,
                                marks=((device, "suspect"),))
        else:
            variant = r.Variant(when=(), evidence=MAX_SHORT_EVIDENCE[n - 1], intel=f"INTELCURTA{n:02d} nota",
                                marks=())
        if n <= 8:
            actions.append(r.Action(id=action_id, kind="investigate", label=MAX_LABELS[n - 1], device=device,
                                    cost=1, variants=(variant,)))
        else:
            actions.append(r.Action(id=action_id, kind="contain", label=MAX_LABELS[n - 1], device=device,
                                    cost=1, result=f"RESULTADO{n:02d} feito no equipamento"))
    profiles = []
    for n in range(1, 3):
        steps = (
            r.Step(id=f"p{n}_um", text=MAX_STEP_TEXTS[0], weakness=MAX_STEP_WEAKNESS[0], device="d3",
                   alert=f"ALERTAMAX{n} um equipamento mudou"),
            r.Step(id=f"p{n}_dois", text=MAX_STEP_TEXTS[1], weakness=MAX_STEP_WEAKNESS[1], device="d4",
                   damage=1, loss=f"PERDAMAX{n} ficheiros copiados"),
        )
        profiles.append(r.Profile(id=f"pm{n}", name=MAX_PROFILE_NAMES[n - 1], tactics=MAX_TACTICS[n - 1],
                                  steps=steps))
    return r.Scenario(
        id=MAX_ID, title=MAX_TITLE, briefing=MAX_BRIEFING, turns=8, action_points=4, contained_max_damage=5,
        devices=devices, controls=controls, actions=tuple(actions), profiles=tuple(profiles),
    )


def real_scenario():
    """O primeiro cenário do conteúdo entregue (V8.6)."""
    from cyberjogo import raid_content

    scenarios = raid_content.load_raids(REAL_CONTENT)
    assert scenarios, "o conteúdo entregue não tem cenários de raid (V8.6)"
    return scenarios[0]


# =============================================================================
# Abrir o raid na aplicação
# =============================================================================

def build_raid_app(case, scenario, survey: bool = False, raid_round: int = 0):
    """Aplicação de teste (ui_helpers.make_app, via UICase.build) com um só cenário de raid."""
    from tests import ui_helpers as ui

    app = case.build(ui.synthetic_world(), survey=survey)
    app.raids = [scenario]
    app.raid_round = raid_round
    return app


def draft_class():
    from cyberjogo.ui.raid import RaidDraftScreen

    return RaidDraftScreen


def raid_class():
    from cyberjogo.ui.raid import RaidScreen

    return RaidScreen


def end_class():
    from cyberjogo.ui.raid import RaidEndScreen

    return RaidEndScreen


def map_class():
    from cyberjogo.ui.app import MapScreen

    return MapScreen


async def press(pilot, *keys) -> None:
    for key in keys:
        await pilot.press(key)
        await pilot.pause()
    await pilot.pause()


async def open_draft(pilot, app):
    """No mapa, carrega em `r` e devolve o ecrã de draft."""
    from tests import ui_helpers as ui

    cls = draft_class()
    await ui.settle(pilot)
    await pilot.press("r")
    arrived = await ui.wait_until(pilot, lambda: isinstance(app.screen, cls), seconds=5.0)
    assert arrived, f"r no mapa não abriu o draft: {type(app.screen).__name__}"
    await ui.settle(pilot)
    return app.screen


async def open_raid(pilot, app, control_keys=("1", "4")):
    """Abre o draft, escolhe os controlos pelas teclas dadas e confirma com enter."""
    from tests import ui_helpers as ui

    await open_draft(pilot, app)
    await press(pilot, *control_keys)
    cls = raid_class()
    await pilot.press("enter")
    arrived = await ui.wait_until(pilot, lambda: isinstance(app.screen, cls), seconds=5.0)
    assert arrived, f"enter no draft não abriu o raid: {type(app.screen).__name__}"
    await ui.settle(pilot)
    return app.screen


async def play_turns(pilot, app, plan, turns: int):
    """Joga um plano de teclas (um tuplo de teclas por turno) e passa os turnos que faltam.

    Para logo que o ecrã final aparece: o raid pode acabar antes de `turns` (V8.3, `end_turn`
    ponto 5), e as teclas que sobram já não são do raid.
    """
    from tests import ui_helpers as ui

    cls = end_class()
    for index in range(turns):
        if isinstance(app.screen, cls):
            break
        keys = plan[index] if index < len(plan) else ()
        await press(pilot, *keys)
        await pilot.press("enter")
        await ui.settle(pilot)
    return app.screen


# =============================================================================
# Leitura do que está desenhado
# =============================================================================

def rendered_lines(app) -> list:
    """As linhas do ecrã tal como estão desenhadas agora (o que o jogador vê sem deslocar).

    Usa o compositor do Textual, porque V8.10 diz que os testes leem o texto desenhado.
    """
    return [strip.text for strip in app.screen._compositor.render_strips()]


def rendered_text(app) -> str:
    return "\n".join(rendered_lines(app))


def drawn(app, selector: str) -> str:
    """Texto desenhado dentro da região do widget (cortada pelo ecrã)."""
    screen = app.screen
    widget = screen.query_one(selector)
    if not widget.display:
        return ""
    region = widget.region.intersection(screen.region)
    lines = rendered_lines(app)
    return "\n".join(lines[y][region.x:region.right] for y in range(region.y, region.bottom) if y < len(lines))


def raid_events(app) -> list:
    """Os eventos do raid (e as respostas `survey`) do registo da aplicação, pela ordem."""
    from cyberjogo import events

    kinds = set(events.RAID_KINDS) | {"survey"}
    return [event for event in events.read(app.events_path) if event["kind"] in kinds]


def fields_of(event: dict) -> dict:
    """Os campos próprios de um evento (sem `ts`, `kind` e `level`)."""
    return {key: value for key, value in event.items() if key not in ("ts", "kind", "level")}
