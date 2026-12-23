"""Construtores partilhados pelos testes do raid (especificação da fase 2, V8.5).

O exemplo normativo de V8.5 é construído aqui de duas formas: como dataclasses de
`cyberjogo.raid` (para os testes do motor) e como texto TOML e dicionário (para
`raid_content.parse_scenario` e `load_raids`). Os ids, os números e as listas são
os de V8.5; os textos são livres, mas cumprem os limites de V8.4.

Os módulos do jogo são importados dentro das funções, para que a falta de um
módulo faça falhar só os testes que precisam dele.
"""

import copy
import dataclasses
import itertools
import tomllib
from pathlib import Path

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo" / "cyber"
WHERE = "pasta-de-teste/raids/exemplo.toml"

# Rascunhos de V8.5 usados com frequência.
LOG_INV = ("c_log", "c_inv")
LOG_WPA3 = ("c_log", "c_wpa3")
CONTROLS = ("c_log", "c_wpa3", "c_usb", "c_inv", "c_bkp")
ACTION_ORDER = ("ver_wifi", "ver_inventario", "ver_pc", "mudar_wifi", "desligar_pc",
                "isolar_nas", "repor_copia")


def raid():
    from cyberjogo import raid as module

    return module


def raid_content():
    from cyberjogo import raid_content as module

    return module


def content():
    from cyberjogo import content as module

    return module


# --------------------------------------------------------------------------
# Textos do exemplo (livres, dentro dos limites de V8.4)
# --------------------------------------------------------------------------

TITLE = "Exemplo normativo"
BRIEFING = "Um escritório pequeno pediu uma auditoria à rede. Tens quatro turnos."

DEVICE_NAMES = {"router": "Router", "pc": "PC", "nas": "NAS", "imp": "Impressora"}

CONTROL_TEXTS = {
    "c_log": ("Registo do router", "Guarda o registo de ligações do router."),
    "c_wpa3": ("WPA3", "WiFi com WPA3 em vez de WPA2."),
    "c_usb": ("Bloqueio USB", "O PC não monta pens USB desconhecidas."),
    "c_inv": ("Inventário", "Lista dos MAC address conhecidos."),
    "c_bkp": ("Cópia de segurança", "Uma cópia diária do NAS."),
}

LABELS = {
    "ver_wifi": "Ver clientes WiFi",
    "ver_inventario": "Ver inventário",
    "ver_pc": "Ver dmesg do PC",
    "mudar_wifi": "Mudar a palavra-passe WiFi",
    "desligar_pc": "Desligar o PC",
    "isolar_nas": "Isolar o NAS",
    "repor_copia": "Repor a cópia do NAS",
}

WIFI_INTEL = "Cada cliente WiFi aparece com o seu MAC address e o endereço que o router lhe deu."
WIFI_V1_INTEL = "Um cliente conhecido aparece com o nome que o equipamento anuncia."
INV_INTEL = "O inventário diz que MAC address pertencem ao escritório."
PC_INTEL = "O dmesg mostra o que o kernel viu ligar ou desligar nas portas USB."

EVIDENCE = {
    ("ver_wifi", 0): "aa:bb:cc:dd:ee:01  192.168.1.23  desconhecido\n"
                     "aa:bb:cc:dd:ee:02  192.168.1.10  portatil-ana",
    ("ver_wifi", 1): "aa:bb:cc:dd:ee:02  192.168.1.10  portatil-ana",
    ("ver_inventario", 0): "pc     aa:bb:cc:dd:ee:03  sem registo",
    ("ver_inventario", 1): "todos os MAC address estão registados",
    ("ver_pc", 0): "usb 1-1: new high-speed USB device number 5",
    ("ver_pc", 1): "usb 1-1: USB disconnect, device number 4",
}

RESULTS = {
    "mudar_wifi": "Os clientes antigos perdem o acesso ao WiFi.",
    "desligar_pc": "O PC fica desligado e sem rede.",
    "isolar_nas": "O NAS deixa de responder na rede.",
    "repor_copia": "Os ficheiros voltam ao estado de ontem.",
}
DESLIGAR_LOSS = "O que estava na RAM do PC perdeu-se."

PROFILE_TEXTS = {
    "a": ("Vizinho curioso", ("Entra pelo WiFi do escritório.", "Procura ficheiros partilhados.")),
    "b": ("Pen esquecida", ("Deixa uma pen USB à porta.", "Espalha-se pela rede interna.")),
}

STEP_TEXTS = {
    # id: (text, weakness, loss, debt, alert, blocked_alert)
    "a1": ("Entrou na rede WiFi do escritório.", "A palavra-passe WiFi era fraca e antiga.",
           "", "A palavra-passe WiFi continua exposta.",
           "Um cliente novo ligou-se ao WiFi.", "Falhou uma ligação ao WiFi."),
    "a2": ("Abriu a partilha do NAS.", "A partilha do NAS não pedia palavra-passe.",
           "Copiou faturas do NAS.", "", "", ""),
    "a3": ("Cifrou os ficheiros do NAS.", "O NAS ficou ligado à rede.",
           "Ficheiros do NAS cifrados.", "Os ficheiros do NAS estão cifrados.", "", ""),
    "b1": ("Correu um programa a partir da pen.", "O PC montava qualquer pen USB.",
           "", "O PC tem um programa estranho.", "Uma pen USB foi ligada ao PC.", ""),
    "b2": ("Roubou palavras-passe guardadas no PC.", "O browser guardava palavras-passe.",
           "Palavras-passe do PC roubadas.", "", "", ""),
    "b3": ("Cifrou os ficheiros do NAS a partir do PC.", "O NAS aceitava ligações do PC.",
           "Ficheiros do NAS cifrados.", "Os ficheiros do NAS estão cifrados.", "", ""),
}


# --------------------------------------------------------------------------
# O exemplo como dataclasses
# --------------------------------------------------------------------------

def _step(module, step_id, device, damage=0, compromises=(), blocked_by=(), delayed_by=(),
          alert_if=()):
    text, weakness, loss, debt, alert, blocked_alert = STEP_TEXTS[step_id]
    return module.Step(
        id=step_id, text=text, weakness=weakness, device=device, damage=damage, loss=loss,
        debt=debt, compromises=compromises, blocked_by=blocked_by, delayed_by=delayed_by,
        alert=alert, blocked_alert=blocked_alert, alert_if=alert_if,
    )


def example_scenario():
    """O cenário de V8.5 como `raid.Scenario`."""
    module = raid()
    V, A = module.Variant, module.Action
    devices = tuple(module.Device(id=key, name=name) for key, name in DEVICE_NAMES.items())
    controls = tuple(module.Control(id=key, name=name, text=text)
                     for key, (name, text) in CONTROL_TEXTS.items())
    actions = (
        A(id="ver_wifi", kind="investigate", label=LABELS["ver_wifi"], device="router", cost=1,
          variants=(
              V(when=("step:a1",), evidence=EVIDENCE["ver_wifi", 0], intel=WIFI_INTEL,
                marks=(("router", "suspect"),)),
              V(when=(), evidence=EVIDENCE["ver_wifi", 1], intel=WIFI_V1_INTEL,
                marks=(("router", "clean"),)),
          )),
        A(id="ver_inventario", kind="investigate", label=LABELS["ver_inventario"],
          device="router", cost=1, requires=("control:c_inv",),
          variants=(
              V(when=("profile:b",), evidence=EVIDENCE["ver_inventario", 0], intel=INV_INTEL,
                marks=(("pc", "suspect"),)),
              V(when=(), evidence=EVIDENCE["ver_inventario", 1], intel=INV_INTEL, marks=()),
          )),
        A(id="ver_pc", kind="investigate", label=LABELS["ver_pc"], device="pc", cost=1,
          variants=(
              V(when=("step:b1", "!done:desligar_pc"), evidence=EVIDENCE["ver_pc", 0],
                intel=PC_INTEL, marks=(("pc", "suspect"),)),
              V(when=(), evidence=EVIDENCE["ver_pc", 1], intel=PC_INTEL,
                marks=(("pc", "clean"),)),
          )),
        A(id="mudar_wifi", kind="contain", label=LABELS["mudar_wifi"], device="router", cost=2,
          result=RESULTS["mudar_wifi"], resolves=("a1",)),
        A(id="desligar_pc", kind="contain", label=LABELS["desligar_pc"], device="pc", cost=1,
          result=RESULTS["desligar_pc"], isolates=("pc",), damage=1, loss=DESLIGAR_LOSS),
        A(id="isolar_nas", kind="contain", label=LABELS["isolar_nas"], device="nas", cost=2,
          requires=("done:ver_wifi",), result=RESULTS["isolar_nas"], isolates=("nas",)),
        A(id="repor_copia", kind="contain", label=LABELS["repor_copia"], device="nas", cost=1,
          requires=("control:c_bkp",), result=RESULTS["repor_copia"], resolves=("a3", "b3")),
    )
    profile_a = module.Profile(
        id="a", name=PROFILE_TEXTS["a"][0], tactics=PROFILE_TEXTS["a"][1],
        steps=(
            _step(module, "a1", "router", delayed_by=("control:c_wpa3",),
                  alert_if=("control:c_log",)),
            _step(module, "a2", "nas", damage=1, blocked_by=("done:mudar_wifi",)),
            _step(module, "a3", "nas", damage=2, compromises=("nas",),
                  blocked_by=("done:isolar_nas",)),
        ),
    )
    profile_b = module.Profile(
        id="b", name=PROFILE_TEXTS["b"][0], tactics=PROFILE_TEXTS["b"][1],
        steps=(
            _step(module, "b1", "pc", compromises=("pc",), blocked_by=("done:desligar_pc",),
                  delayed_by=("control:c_usb",)),
            _step(module, "b2", "pc", damage=1, blocked_by=("done:desligar_pc",)),
            _step(module, "b3", "nas", damage=2, compromises=("nas",),
                  blocked_by=("done:isolar_nas",)),
        ),
    )
    return module.Scenario(
        id="exemplo", title=TITLE, briefing=BRIEFING, turns=4, action_points=2,
        contained_max_damage=1, devices=devices, controls=controls, actions=actions,
        profiles=(profile_a, profile_b),
    )


# --------------------------------------------------------------------------
# Variantes do exemplo (dataclasses), para os casos que o exemplo não cobre
# --------------------------------------------------------------------------

def replace_action(scenario, action_id, **changes):
    actions = tuple(dataclasses.replace(a, **changes) if a.id == action_id else a
                    for a in scenario.actions)
    return dataclasses.replace(scenario, actions=actions)


def replace_step(scenario, step_id, **changes):
    profiles = []
    for profile in scenario.profiles:
        steps = tuple(dataclasses.replace(s, **changes) if s.id == step_id else s
                      for s in profile.steps)
        profiles.append(dataclasses.replace(profile, steps=steps))
    return dataclasses.replace(scenario, profiles=tuple(profiles))


def rename_profiles(scenario, names: dict):
    """Troca os ids dos perfis (e os tokens `profile:` das variantes).

    Os ids `a` e `b` são letras que aparecem em qualquer frase; os testes que
    procuram o id do perfil numa frase usam ids longos.
    """
    def token(text):
        negated = text.startswith("!")
        body = text[1:] if negated else text
        prefix, _, ident = body.partition(":")
        if prefix == "profile" and ident in names:
            body = f"profile:{names[ident]}"
        return ("!" if negated else "") + body

    actions = []
    for action in scenario.actions:
        variants = tuple(dataclasses.replace(v, when=tuple(token(t) for t in v.when))
                         for v in action.variants)
        actions.append(dataclasses.replace(action, variants=variants))
    profiles = tuple(dataclasses.replace(p, id=names.get(p.id, p.id)) for p in scenario.profiles)
    return dataclasses.replace(scenario, actions=tuple(actions), profiles=profiles)


def all_drafts():
    return tuple(itertools.combinations(CONTROLS, 2))


# --------------------------------------------------------------------------
# Procura exaustiva própria (para comparar com `find_plan`)
# --------------------------------------------------------------------------

def done_token_ids(scenario) -> set:
    """Ids de ações que aparecem num token `done:` em qualquer lista do cenário."""
    found = set()
    lists = []
    for action in scenario.actions:
        lists.append(action.requires)
        lists += [v.when for v in action.variants]
    for profile in scenario.profiles:
        for step in profile.steps:
            lists += [step.blocked_by, step.delayed_by, step.alert_if]
    for tokens in lists:
        for text in tokens:
            body = text.lstrip("!")
            if body.startswith("done:"):
                found.add(body.split(":", 1)[1])
    return found


def _turn_sequences(module, candidates, state):
    """Sequências de ações (sem repetir) que se podem fazer num turno, a partir de `state`."""
    results = [((), state)]
    frontier = [((), state)]
    while frontier:
        next_frontier = []
        for seq, current in frontier:
            for action in candidates:
                if action.id in seq or action.id in current.done:
                    continue
                if module.action_status(current, action.id) != "available":
                    continue
                item = (seq + (action.id,), module.act(current, action.id))
                next_frontier.append(item)
                results.append(item)
        frontier = next_frontier
    return results


def enumerate_finals(scenario, draft, profile_ids, kinds=("investigate", "contain")):
    """Todos os planos válidos jogados ao mesmo tempo contra os perfis de `profile_ids`.

    Devolve pares `(plano, estados finais)`, com um estado final por perfil, pela
    ordem de `profile_ids`. Os planos não repetem ações, só usam ações dos tipos de
    `kinds` e deixam de fora as ações `investigate` que nenhum token `done:` refere
    (V8.3 diz que isso não altera o desfecho).

    Respeita o fim antecipado de V8.3: o raid de cada perfil acaba quando acabar, e
    os turnos seguintes do plano já não lhe dizem respeito. A validade de uma ação
    só depende de `done` e dos pontos de ação, que são iguais em todos os perfis
    ainda em jogo, por isso as sequências de cada turno vêm de qualquer um deles.
    Usa só `new_raid`, `raid_actions`, `action_status`, `act` e `end_turn`.
    """
    module = raid()
    relevant = done_token_ids(scenario)
    candidates = [a for a in module.raid_actions(scenario, draft)
                  if a.kind in kinds and (a.kind == "contain" or a.id in relevant)]
    finals = []

    def walk(states, prefix):
        live = [s for s in states if not s.finished]
        if not live:
            finals.append((prefix, states))
            return
        for seq, _ in _turn_sequences(module, candidates, live[0]):
            following = []
            for state in states:
                if not state.finished:
                    for action_id in seq:
                        state = module.act(state, action_id)
                    state = module.end_turn(state)
                following.append(state)
            walk(tuple(following), prefix + (seq,))

    walk(tuple(module.new_raid(scenario, p, draft) for p in profile_ids), ())
    return finals


def meets(outcome, target):
    """A condição de `find_plan` para um perfil (V8.3)."""
    if target == "nao_comprometido":
        return outcome != "comprometido"
    return outcome == target


def brute_force_exists(scenario, draft, profile_ids, target, kinds=("investigate", "contain")):
    """Há um plano com que todos os perfis de `profile_ids` chegam a `target`?"""
    module = raid()
    for _plan, states in enumerate_finals(scenario, draft, profile_ids, kinds):
        if all(meets(module.outcome(s), target) for s in states):
            return True
    return False


# --------------------------------------------------------------------------
# O exemplo como TOML e como dicionário
# --------------------------------------------------------------------------

def _q(text: str) -> str:
    """Texto TOML de uma linha, entre aspas, com as mudanças de linha escapadas."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _step_toml(step_id, device, damage=0, compromises=None, blocked_by=None, delayed_by=None,
               alert_if=None):
    text, weakness, loss, debt, alert, blocked_alert = STEP_TEXTS[step_id]
    lines = ["[[profiles.steps]]", f"id = {_q(step_id)}", f"text = {_q(text)}",
             f"weakness = {_q(weakness)}", f"device = {_q(device)}"]
    if damage:
        lines += [f"damage = {damage}", f"loss = {_q(loss)}"]
    if debt:
        lines.append(f"debt = {_q(debt)}")
    for key, value in (("compromises", compromises), ("blocked_by", blocked_by),
                       ("delayed_by", delayed_by)):
        if value:
            lines.append(f"{key} = [{', '.join(_q(v) for v in value)}]")
    if alert:
        lines.append(f"alert = {_q(alert)}")
    if blocked_alert:
        lines.append(f"blocked_alert = {_q(blocked_alert)}")
    if alert_if:
        lines.append(f"alert_if = [{', '.join(_q(v) for v in alert_if)}]")
    return "\n".join(lines)


def example_toml(scenario_id: str = "exemplo") -> str:
    """O cenário de V8.5 como texto TOML (o mesmo que `example_scenario`)."""
    parts = [
        f"id = {_q(scenario_id)}",
        f"title = {_q(TITLE)}",
        f"briefing = {_q(BRIEFING)}",
        "turns = 4",
        "action_points = 2",
        "contained_max_damage = 1",
    ]
    for key, name in DEVICE_NAMES.items():
        parts.append(f"[[devices]]\nid = {_q(key)}\nname = {_q(name)}")
    for key, (name, text) in CONTROL_TEXTS.items():
        parts.append(f"[[controls]]\nid = {_q(key)}\nname = {_q(name)}\ntext = {_q(text)}")
    parts.append(
        "[[actions]]\nid = \"ver_wifi\"\nkind = \"investigate\"\n"
        f"label = {_q(LABELS['ver_wifi'])}\ndevice = \"router\"\ncost = 1\n"
        f"intel = {_q(WIFI_INTEL)}\n"
        "[[actions.variants]]\nwhen = [\"step:a1\"]\n"
        f"evidence = {_q(EVIDENCE['ver_wifi', 0])}\nmarks = {{ router = \"suspect\" }}\n"
        "[[actions.variants]]\n"
        f"evidence = {_q(EVIDENCE['ver_wifi', 1])}\nintel = {_q(WIFI_V1_INTEL)}\n"
        "marks = { router = \"clean\" }"
    )
    parts.append(
        "[[actions]]\nid = \"ver_inventario\"\nkind = \"investigate\"\n"
        f"label = {_q(LABELS['ver_inventario'])}\ndevice = \"router\"\ncost = 1\n"
        "requires = [\"control:c_inv\"]\n"
        f"intel = {_q(INV_INTEL)}\n"
        "[[actions.variants]]\nwhen = [\"profile:b\"]\n"
        f"evidence = {_q(EVIDENCE['ver_inventario', 0])}\nmarks = {{ pc = \"suspect\" }}\n"
        "[[actions.variants]]\n"
        f"evidence = {_q(EVIDENCE['ver_inventario', 1])}"
    )
    parts.append(
        "[[actions]]\nid = \"ver_pc\"\nkind = \"investigate\"\n"
        f"label = {_q(LABELS['ver_pc'])}\ndevice = \"pc\"\ncost = 1\n"
        f"intel = {_q(PC_INTEL)}\n"
        "[[actions.variants]]\nwhen = [\"step:b1\", \"!done:desligar_pc\"]\n"
        f"evidence = {_q(EVIDENCE['ver_pc', 0])}\nmarks = {{ pc = \"suspect\" }}\n"
        "[[actions.variants]]\n"
        f"evidence = {_q(EVIDENCE['ver_pc', 1])}\nmarks = {{ pc = \"clean\" }}"
    )
    parts.append(
        "[[actions]]\nid = \"mudar_wifi\"\nkind = \"contain\"\n"
        f"label = {_q(LABELS['mudar_wifi'])}\ndevice = \"router\"\ncost = 2\n"
        f"result = {_q(RESULTS['mudar_wifi'])}\nresolves = [\"a1\"]"
    )
    parts.append(
        "[[actions]]\nid = \"desligar_pc\"\nkind = \"contain\"\n"
        f"label = {_q(LABELS['desligar_pc'])}\ndevice = \"pc\"\ncost = 1\n"
        f"result = {_q(RESULTS['desligar_pc'])}\nisolates = [\"pc\"]\n"
        f"damage = 1\nloss = {_q(DESLIGAR_LOSS)}"
    )
    parts.append(
        "[[actions]]\nid = \"isolar_nas\"\nkind = \"contain\"\n"
        f"label = {_q(LABELS['isolar_nas'])}\ndevice = \"nas\"\ncost = 2\n"
        "requires = [\"done:ver_wifi\"]\n"
        f"result = {_q(RESULTS['isolar_nas'])}\nisolates = [\"nas\"]"
    )
    parts.append(
        "[[actions]]\nid = \"repor_copia\"\nkind = \"contain\"\n"
        f"label = {_q(LABELS['repor_copia'])}\ndevice = \"nas\"\ncost = 1\n"
        "requires = [\"control:c_bkp\"]\n"
        f"result = {_q(RESULTS['repor_copia'])}\nresolves = [\"a3\", \"b3\"]"
    )
    for profile_id, steps in (
        ("a", [
            _step_toml("a1", "router", delayed_by=["control:c_wpa3"], alert_if=["control:c_log"]),
            _step_toml("a2", "nas", damage=1, blocked_by=["done:mudar_wifi"]),
            _step_toml("a3", "nas", damage=2, compromises=["nas"], blocked_by=["done:isolar_nas"]),
        ]),
        ("b", [
            _step_toml("b1", "pc", compromises=["pc"], blocked_by=["done:desligar_pc"],
                       delayed_by=["control:c_usb"]),
            _step_toml("b2", "pc", damage=1, blocked_by=["done:desligar_pc"]),
            _step_toml("b3", "nas", damage=2, compromises=["nas"], blocked_by=["done:isolar_nas"]),
        ]),
    ):
        name, tactics = PROFILE_TEXTS[profile_id]
        parts.append(
            f"[[profiles]]\nid = {_q(profile_id)}\nname = {_q(name)}\n"
            f"tactics = [{', '.join(_q(t) for t in tactics)}]"
        )
        parts += steps
    return "\n\n".join(parts) + "\n"


def example_data() -> dict:
    """O exemplo como dicionário lido do TOML. Cada chamada devolve uma cópia nova."""
    return copy.deepcopy(tomllib.loads(example_toml()))


def action_data(data: dict, action_id: str) -> dict:
    return next(a for a in data["actions"] if a["id"] == action_id)


def profile_data(data: dict, profile_id: str) -> dict:
    return next(p for p in data["profiles"] if p["id"] == profile_id)


def step_data(data: dict, step_id: str) -> dict:
    for profile in data["profiles"]:
        for step in profile["steps"]:
            if step["id"] == step_id:
                return step
    raise KeyError(step_id)


def words(count: int, word: str = "rede") -> str:
    return " ".join([word] * count)
