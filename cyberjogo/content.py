"""Carrega e valida os ficheiros de conteúdo (um TOML por nível)."""

import dataclasses
import ipaddress
import keyword
import re
import tomllib
import unicodedata
from pathlib import Path

from . import art, practice
from .model import (
    DIAGRAM_KINDS,
    EXERCISE_TYPES,
    LEVEL_FORMATS,
    LEVEL_KINDS,
    SHELL_EXPECTS,
    Boss,
    Card,
    Check,
    Command,
    Diagram,
    Exercise,
    Goal,
    Guess,
    Host,
    Level,
    Link,
    Network,
    is_boss_number,
)

LEVEL_ID = re.compile(r"[a-z0-9][a-z0-9-]*")   # o id é usado em nomes de pastas
FLAG = re.compile(r"FLAG\{[A-Za-z0-9_-]+\}")
MAX_TIMEOUT = 60

# Formato case (V7.3): limites de palavras.
HOOK_MIN_WORDS = 20
HOOK_MAX_WORDS = 30
TEACH_MAX_WORDS = 45
CASE_PROMPT_MAX_WORDS = 40
TEASER_MAX_WORDS = 20
GUESS_PROMPT_MAX_WORDS = 30
HOOK_AND_GUESS_MAX_WORDS = 45
CONSEQUENCE_MAX_WORDS = 25
PROMPT_MAX_WORDS = {"mission": 90, "code": 150, "lab": 60}   # os outros tipos: CASE_PROMPT_MAX_WORDS

# Formato case: outros limites.
MAX_MINUTES = 60
GUESS_MAX_OPTIONS = 4
CASE_CHOICE_MAX_OPTIONS = 4
EVIDENCE_MAX_LINES = 12
DIAGRAM_MIN_LABELS = 2
DIAGRAM_MAX_LABELS = 6
BOXES_MAX_LABELS = 4
BAR_MAX_VALUE = 1000
GOAL_MAX_WORDS = 16
LAB_MAX_HOSTS = 4
LAB_NETWORKS = ipaddress.ip_network("10.0.0.0/8")
HOST_NAME = re.compile(r"[a-z][a-z0-9-]{0,19}")
DIAGRAM_FIELDS = {
    "boxes": {"kind", "labels", "notes", "arrows", "caption"},
    "chain": {"kind", "labels", "caption"},
    "bars": {"kind", "labels", "values", "notes", "caption"},
}
DEFAULT_HOST = "analista@soc:~$"
HOST_MAX_CHARS = 24
SHELL_MAX_COMMANDS = 4
SHELL_MAX_LINES = 14
RESULT_MAX_LINES = 8

# Campos que só existem no formato case.
CASE_LEVEL_FIELDS = ("ticket", "hook", "teaser", "guess")
CASE_EXERCISE_FIELDS = ("teach", "diagram", "evidence")


class ContentError(Exception):
    """Erro num ficheiro de conteúdo. A mensagem indica o ficheiro e o campo."""


def _require(data: dict, key: str, kind: type, where: str):
    if key not in data:
        raise ContentError(f"{where}: falta o campo '{key}'")
    value = data[key]
    # bool é subclasse de int: um 'true' não pode passar por número.
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise ContentError(f"{where}: o campo '{key}' tem de ser do tipo {kind.__name__}")
    return value


def _text(data: dict, key: str, where: str) -> str:
    """Texto obrigatório e não vazio (ignorando espaços)."""
    value = _require(data, key, str, where)
    if not value.strip():
        raise ContentError(f"{where}: o campo '{key}' não pode estar vazio")
    return value


def _positive_int(data: dict, key: str, where: str) -> int:
    value = _require(data, key, int, where)
    if value < 1:
        raise ContentError(f"{where}: o campo '{key}' tem de ser maior ou igual a 1")
    return value


def _text_list(data: dict, key: str, where: str, minimum: int) -> tuple[str, ...]:
    value = _require(data, key, list, where)
    if len(value) < minimum or not all(isinstance(v, str) and v.strip() for v in value):
        raise ContentError(
            f"{where}: '{key}' tem de ser uma lista com pelo menos {minimum} textos não vazios"
        )
    return tuple(value)


def _optional_text_list(data: dict, key: str, where: str) -> tuple[str, ...]:
    return _text_list(data, key, where, 0) if key in data else ()


def _tables(data: dict, key: str, where: str) -> list[dict]:
    """Lista opcional de tabelas (cartões, exercícios, ligações)."""
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ContentError(f"{where}: '{key}' tem de ser uma lista de tabelas")
    return value


def word_count(text: str) -> int:
    return len(text.split())


def _check_words(text: str, key: str, where: str, minimum: int, maximum: int) -> None:
    count = word_count(text)
    if not minimum <= count <= maximum:
        raise ContentError(
            f"{where}: '{key}' tem {count} palavras e tem de ter entre {minimum} e {maximum}"
        )


def _check_total_words(texts, keys: str, where: str, maximum: int) -> None:
    """Limite de palavras de vários campos juntos (keys já vem com os nomes entre plicas)."""
    count = sum(word_count(text) for text in texts)
    if count > maximum:
        raise ContentError(f"{where}: {keys} juntos têm {count} palavras e o máximo é {maximum}")


def _check_lines(text: str, key: str, where: str, max_lines: int) -> None:
    """Texto monoespaçado: no máximo max_lines linhas de no máximo art.MAX_WIDTH caracteres."""
    lines = text.splitlines()
    if len(lines) > max_lines:
        raise ContentError(f"{where}: '{key}' tem {len(lines)} linhas e o máximo é {max_lines}")
    for line in lines:
        if len(line) > art.MAX_WIDTH:
            raise ContentError(
                f"{where}: '{key}' tem uma linha com {len(line)} caracteres e o máximo é {art.MAX_WIDTH}"
            )


def _optional_str(data: dict, key: str, where: str) -> str:
    return _require(data, key, str, where) if key in data else ""


def _reject(data: dict, keys, where: str, reason: str) -> None:
    for key in keys:
        if key in data:
            raise ContentError(f"{where}: o campo '{key}' não é permitido {reason}")


def _parse_checks(data: dict, where: str) -> tuple[Check, ...]:
    raw_checks = _require(data, "checks", list, where)
    if not raw_checks or not all(isinstance(raw, dict) for raw in raw_checks):
        raise ContentError(f"{where}: 'checks' tem de ser uma lista com pelo menos 1 tabela")
    checks = []
    for number, raw in enumerate(raw_checks, start=1):
        spot = f"{where}, check {number} de 'checks'"
        args = _require(raw, "args", list, spot)
        if "expected" not in raw:
            raise ContentError(f"{spot}: falta o campo 'expected'")
        name = raw.get("name", f"Teste {number}")
        if not isinstance(name, str):
            raise ContentError(f"{spot}: o campo 'name' tem de ser texto")
        checks.append(Check(name, tuple(args), raw["expected"]))
    return tuple(checks)


def _parse_timeout(data: dict, where: str) -> float:
    value = data.get("timeout", 5.0)
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not 0 < value <= MAX_TIMEOUT:
        raise ContentError(
            f"{where}: 'timeout' tem de ser um número maior que 0 e no máximo {MAX_TIMEOUT}"
        )
    return float(value)


def _parse_example(data: dict, where: str) -> str:
    example = _optional_str(data, "example", where).strip("\n")
    if example and (len(example.splitlines()) > EXAMPLE_MAX_LINES or max(map(len, example.splitlines())) > EXAMPLE_MAX_WIDTH):
        raise ContentError(f"{where}: 'example' tem de caber em {EXAMPLE_MAX_LINES} linhas de {EXAMPLE_MAX_WIDTH} caracteres")
    return example


def _parse_code(data: dict, where: str, prompt: str, explanation: str) -> Exercise:
    function = _require(data, "function", str, where)
    if not function.isidentifier() or keyword.iskeyword(function):
        raise ContentError(f"{where}: 'function' tem de ser um nome de função Python válido")
    starter = _require(data, "starter", str, where)
    try:
        if not data.get("com_erro", False):       # há exercícios que são mesmo descobrir o erro
            compile(starter, "<starter>", "exec")
    except (SyntaxError, ValueError) as exc:
        raise ContentError(f"{where}: o código de 'starter' não compila ({exc})") from exc
    if f"def {function}(" not in starter:
        raise ContentError(f"{where}: 'starter' tem de conter 'def {function}('")
    return Exercise(
        "code",
        prompt,
        explanation,
        function=function,
        starter=starter,
        checks=_parse_checks(data, where),
        hints=_optional_text_list(data, "hints", where),
        example=_parse_example(data, where),
        timeout=_parse_timeout(data, where),
    )


def _parse_patterns(data: dict, where: str) -> tuple[str, ...]:
    patterns = _optional_text_list(data, "patterns", where)
    for pattern in patterns:
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ContentError(
                f"{where}: 'patterns' tem uma expressão regular inválida, {pattern!r} ({exc})"
            ) from exc
    return patterns


def _parse_mission(data: dict, where: str, prompt: str, explanation: str) -> Exercise:
    target = _text(data, "target", where)
    patterns = _parse_patterns(data, where)
    confirm = data.get("confirm", False)
    if not isinstance(confirm, bool):
        raise ContentError(f"{where}: o campo 'confirm' tem de ser true ou false")
    # Exatamente uma das formas: texto colado (patterns) ou confirmação (confirm).
    if bool(patterns) == confirm:
        raise ContentError(
            f"{where}: a missão tem de ter 'patterns' (pelo menos 1) ou 'confirm' = true, e não os dois"
        )
    return Exercise(
        "mission",
        prompt,
        explanation,
        hints=_optional_text_list(data, "hints", where),
        target=target,
        patterns=patterns,
        confirm=confirm,
    )


def _single_line(text: str) -> bool:
    return "\n" not in text and "\r" not in text


def _parse_host(data: dict, where: str) -> str:
    host = data.get("host", DEFAULT_HOST)
    if not isinstance(host, str) or not 1 <= len(host) <= HOST_MAX_CHARS or not _single_line(host):
        raise ContentError(
            f"{where}: 'host' tem de ser uma linha de texto com 1 a {HOST_MAX_CHARS} caracteres"
        )
    return host


def _parse_commands(data: dict, where: str, host: str) -> tuple[Command, ...]:
    raw_commands = _require(data, "commands", list, where)
    if not 1 <= len(raw_commands) <= SHELL_MAX_COMMANDS or not all(
        isinstance(raw, dict) for raw in raw_commands
    ):
        raise ContentError(
            f"{where}: 'commands' tem de ser uma lista de 1 a {SHELL_MAX_COMMANDS} tabelas"
        )
    commands, total_lines = [], 0
    for number, raw in enumerate(raw_commands, start=1):
        spot = f"{where}, comando {number} de 'commands'"
        command_input = _text(raw, "input", spot)
        if not _single_line(command_input):
            raise ContentError(f"{spot}: 'input' tem de ser uma só linha")
        shown = f"{host} {command_input}"
        if len(shown) > art.MAX_WIDTH:
            raise ContentError(
                f"{spot}: 'host', espaço e 'input' têm {len(shown)} caracteres e o máximo é {art.MAX_WIDTH}"
            )
        output = _optional_str(raw, "output", spot)
        _check_lines(output, "output", spot, SHELL_MAX_LINES)
        total_lines += 1 + len(output.splitlines())
        commands.append(Command(command_input, output))
    if total_lines > SHELL_MAX_LINES:
        raise ContentError(
            f"{where}: 'commands' mostra {total_lines} linhas (comandos e 'output') e o máximo é {SHELL_MAX_LINES}"
        )
    return tuple(commands)


def _parse_files(data: dict, where: str, expect: str) -> dict[str, str]:
    """`files`: os ficheiros de um terminal a fingir que responde. A primeira resposta tem de funcionar nele."""
    if "files" not in data:
        return {}
    files = _require(data, "files", dict, where)
    if not files or not all(isinstance(text, str) for text in files.values()) or expect != "command" or "patterns" in data:
        raise ContentError(f"{where}: 'files' tem de ter textos por nome, com 'expect' command e sem 'patterns'")
    if not practice.run(files, practice.HOME, _text_list(data, "answers", where, 1)[0]).did:
        raise ContentError(f"{where}: a primeira de 'answers' não funciona com estes 'files'")
    return dict(files)


def _parse_shell(data: dict, where: str, prompt: str, explanation: str) -> Exercise:
    _reject(data, ("hints", "target", "confirm", "evidence"), where, "num exercício shell")
    host = _parse_host(data, where)
    commands = _parse_commands(data, where, host)
    expect = _require(data, "expect", str, where)
    if expect not in SHELL_EXPECTS:
        raise ContentError(f"{where}: 'expect' tem de ser um de {', '.join(SHELL_EXPECTS)}")
    result = _optional_str(data, "result", where)
    _check_lines(result, "result", where, RESULT_MAX_LINES)
    files = _parse_files(data, where, expect)
    return Exercise(
        "shell",
        prompt,
        explanation,
        answers=_text_list(data, "answers", where, 1),
        patterns=_parse_patterns(data, where),
        host=host,
        commands=commands,
        expect=expect,
        result=result,
        files=files,
    )


def _parse_network(data: dict, where: str) -> Network | None:
    """`network`, `address` e `hosts`: as três ou nenhuma."""
    present = [key for key in ("network", "address", "hosts") if key in data]
    if not present:
        return None
    if len(present) < 3:
        raise ContentError(f"{where}: 'network', 'address' e 'hosts' vão sempre juntos")
    try:
        subnet = ipaddress.ip_network(_text(data, "network", where))
    except ValueError as exc:
        raise ContentError(f"{where}: 'network' inválido ({exc})") from None
    if not subnet.subnet_of(LAB_NETWORKS):
        raise ContentError(f"{where}: 'network' tem de ficar dentro de {LAB_NETWORKS}")
    hosts, used = [], set()

    def address(raw: dict, spot: str) -> str:
        text = _text(raw, "address", spot)
        try:
            place = int(ipaddress.ip_address(text)) - int(subnet.network_address)
        except ValueError:
            place = -1
        # Ficam de fora a rede, o primeiro endereço (reservado pelo Docker) e o de difusão.
        if not 1 < place < subnet.num_addresses - 1 or text in used:
            raise ContentError(f"{spot}: 'address' repetido, reservado ou fora de {subnet}: {text!r}")
        used.add(text)
        return text

    own = address(data, where)
    for number, raw in enumerate(_tables(data, "hosts", where), start=1):
        spot = f"{where}, máquina {number} de 'hosts'"
        name = _text(raw, "name", spot)
        if not HOST_NAME.fullmatch(name) or name in {host.name for host in hosts}:
            raise ContentError(f"{spot}: 'name' inválido ou repetido: {name!r}")
        router = raw.get("router", False)
        if not isinstance(router, bool):
            raise ContentError(f"{spot}: 'router' tem de ser true ou false")
        hosts.append(Host(name, address(raw, spot), _text(raw, "setup", spot), router))
    if not 1 <= len(hosts) <= LAB_MAX_HOSTS:
        raise ContentError(f"{where}: 'hosts' tem de ter de 1 a {LAB_MAX_HOSTS} máquinas")
    return Network(str(subnet), own, tuple(hosts))


EXAMPLE_MAX_LINES, EXAMPLE_MAX_WIDTH = 22, 76


def _parse_lab(data: dict, where: str, prompt: str, explanation: str) -> Exercise:
    _reject(data, ("answers", "patterns", "target", "confirm"), where, "num exercício lab")
    network = _parse_network(data, where)
    cluster = data.get("cluster", False)
    if not isinstance(cluster, bool) or (cluster and network):
        raise ContentError(f"{where}: 'cluster' é true ou false, e não se junta a 'network'")
    goals = []
    for number, raw in enumerate(_tables(data, "goals", where), start=1):
        spot = f"{where}, objetivo {number} de 'goals'"
        name = _text(raw, "name", spot)
        _check_words(name, "name", spot, 1, GOAL_MAX_WORDS)
        host = _optional_str(raw, "host", spot)
        if host and host not in ({found.name for found in network.hosts} if network else ()):
            raise ContentError(f"{spot}: 'host' não é uma das máquinas de 'hosts': {host!r}")
        goals.append(Goal(name, _text(raw, "test", spot), host))
    if not goals:
        raise ContentError(f"{where}: um exercício lab tem de ter pelo menos 1 tabela em 'goals'")
    example = _parse_example(data, where)
    return Exercise("lab", prompt, explanation, hints=_optional_text_list(data, "hints", where), example=example,
                    setup=_text(data, "setup", where), goals=tuple(goals), network=network, cluster=cluster)


def _check_diagram_text(text: str, key: str, where: str) -> None:
    """Cada carácter de um diagrama ocupa exatamente uma coluna."""
    for char in text:
        if (
            unicodedata.category(char) == "Cc"
            or unicodedata.east_asian_width(char) in ("W", "F")
            or unicodedata.combining(char)
        ):
            raise ContentError(
                f"{where}: '{key}' tem um carácter que não ocupa uma coluna ({char!r}): "
                "sem mudanças de linha, tabulações, caracteres largos nem combinatórios"
            )


def _diagram_notes(raw: dict, where: str, labels: tuple[str, ...]) -> tuple[str, ...]:
    if "notes" not in raw:
        return ()
    notes = _require(raw, "notes", list, where)
    if len(notes) != len(labels) or not all(isinstance(note, str) for note in notes):
        raise ContentError(f"{where}: 'notes' tem de ter um texto por cada label de 'labels'")
    return tuple(notes)


def _diagram_values(raw: dict, where: str, labels: tuple[str, ...]) -> tuple[int, ...]:
    values = _require(raw, "values", list, where)
    valid = all(
        isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= BAR_MAX_VALUE for v in values
    )
    if len(values) != len(labels) or not valid:
        raise ContentError(
            f"{where}: 'values' tem de ter um inteiro de 1 a {BAR_MAX_VALUE} por cada label de 'labels'"
        )
    return tuple(values)


def _parse_diagram(raw: dict, where: str) -> Diagram:
    """Tabela de diagrama ([guess.diagram] ou [exercises.diagram])."""
    kind = _require(raw, "kind", str, where)
    if kind not in DIAGRAM_KINDS:
        raise ContentError(f"{where}: 'kind' de diagrama desconhecido: '{kind}'")
    extra = sorted(set(raw) - DIAGRAM_FIELDS[kind])
    if extra:
        raise ContentError(f"{where}: o campo '{extra[0]}' não pertence a um diagrama '{kind}'")
    labels = _text_list(raw, "labels", where, DIAGRAM_MIN_LABELS)
    maximum = BOXES_MAX_LABELS if kind == "boxes" else DIAGRAM_MAX_LABELS
    if len(labels) > maximum:
        raise ContentError(
            f"{where}: 'labels' tem {len(labels)} textos e um diagrama '{kind}' aceita no máximo {maximum}"
        )
    notes = _diagram_notes(raw, where, labels)
    values = _diagram_values(raw, where, labels) if kind == "bars" else ()
    arrows = raw.get("arrows", True)
    if not isinstance(arrows, bool):
        raise ContentError(f"{where}: o campo 'arrows' tem de ser true ou false")
    caption = _optional_str(raw, "caption", where)
    for key, texts in (("labels", labels), ("notes", notes), ("caption", (caption,))):
        for text in texts:
            _check_diagram_text(text, key, where)
    diagram = Diagram(kind, labels, notes, values, arrows, caption)
    try:
        art.diagram_lines(diagram)
    except ValueError as exc:
        raise ContentError(f"{where}: o diagrama não cabe no ecrã ({exc})") from exc
    return diagram


def _optional_diagram(data: dict, where: str) -> Diagram | None:
    if "diagram" not in data:
        return None
    raw = _require(data, "diagram", dict, where)
    return _parse_diagram(raw, f"{where}, tabela 'diagram'")


def _case_fields(exercise: Exercise, data: dict, where: str) -> Exercise:
    """Regras de um exercício num nível case e os campos teach, diagram e evidence."""
    explanation = _text(data, "explanation", where)
    maximum = PROMPT_MAX_WORDS.get(exercise.type, CASE_PROMPT_MAX_WORDS)
    _check_words(exercise.prompt, "prompt", where, 0, maximum)
    if exercise.type == "choice" and len(exercise.options) > CASE_CHOICE_MAX_OPTIONS:
        raise ContentError(
            f"{where}: 'options' tem {len(exercise.options)} opções e o máximo é {CASE_CHOICE_MAX_OPTIONS}"
        )
    teach = _optional_str(data, "teach", where)
    _check_total_words((explanation, teach), "'explanation' e 'teach'", where, TEACH_MAX_WORDS)
    evidence = _optional_str(data, "evidence", where)
    _check_lines(evidence, "evidence", where, EVIDENCE_MAX_LINES)
    return dataclasses.replace(
        exercise, teach=teach, diagram=_optional_diagram(data, where), evidence=evidence
    )


def parse_exercise(data: dict, where: str, case: bool = False) -> Exercise:
    kind = _require(data, "type", str, where)
    if kind not in EXERCISE_TYPES:
        raise ContentError(f"{where}: 'type' de exercício desconhecido: '{kind}'")
    if not case:
        if kind in ("shell", "lab"):
            raise ContentError(f"{where}: o 'type' {kind} só é permitido em níveis case")
        _reject(data, CASE_EXERCISE_FIELDS, where, "num nível classic")
    exercise = _parse_by_type(data, where, kind)
    return _case_fields(exercise, data, where) if case else exercise


def _parse_by_type(data: dict, where: str, kind: str) -> Exercise:
    prompt = _require(data, "prompt", str, where)
    explanation = data.get("explanation", "")
    if not isinstance(explanation, str):
        raise ContentError(f"{where}: o campo 'explanation' tem de ser texto")

    if kind == "shell":
        return _parse_shell(data, where, prompt, explanation)
    if kind == "lab":
        return _parse_lab(data, where, prompt, explanation)
    if kind == "choice":
        options = _text_list(data, "options", where, 2)
        answer = _require(data, "answer", int, where)
        if not 0 <= answer < len(options):
            raise ContentError(f"{where}: 'answer' tem de ser um índice entre 0 e {len(options) - 1}")
        return Exercise(kind, prompt, explanation, options=options, answer=answer)
    if kind == "truefalse":
        return Exercise(kind, prompt, explanation, answer=_require(data, "answer", bool, where))
    if kind == "short":
        return Exercise(kind, prompt, explanation, answers=_text_list(data, "answers", where, 1))
    if kind == "code":
        return _parse_code(data, where, prompt, explanation)
    if kind == "mission":
        return _parse_mission(data, where, prompt, explanation)
    items = _text_list(data, "items", where, 2)
    if len(set(items)) != len(items):
        raise ContentError(f"{where}: os itens de 'items' não podem repetir-se")
    return Exercise(kind, prompt, explanation, items=items)


def _parse_emblem(raw: dict, where: str) -> tuple[str, ...]:
    rows = _require(raw, "emblem", list, where)
    try:
        art.emblem_lines(rows)
    except ValueError as exc:
        raise ContentError(f"{where}: 'emblem' inválido ({exc})") from exc
    return tuple(rows)


def _parse_boss(data: dict, kind: str, where: str, case: bool) -> Boss | None:
    if kind == "lesson":
        if "boss" in data:
            raise ContentError(f"{where}: uma lição não pode ter a tabela 'boss'")
        return None
    raw = _require(data, "boss", dict, where)
    spot = f"{where}, tabela 'boss'"
    if not case:
        _reject(raw, ("emblem",), spot, "num nível classic")
    if kind == "zone_boss":
        tool = _text(raw, "tool", spot)
        flag = _require(raw, "flag", str, spot)
        if not FLAG.fullmatch(flag):
            raise ContentError(f"{spot}: 'flag' tem de ter a forma FLAG{{letras, algarismos, _ ou -}}")
        emblem = _parse_emblem(raw, spot) if case else ()
        return Boss(tool=tool, flag=flag, emblem=emblem)
    return Boss(
        statement=_text(raw, "statement", spot),
        criteria=_text_list(raw, "criteria", spot, 1),
        lab_node=_text(raw, "lab_node", spot),
        title=_text(raw, "title", spot),
    )


def _parse_exercises(data: dict, kind: str, where: str, case: bool) -> tuple[Exercise, ...]:
    exercises = tuple(
        parse_exercise(raw, f"{where}, exercício {i}", case=case)
        for i, raw in enumerate(_tables(data, "exercises", where), start=1)
    )
    if kind == "world_boss":
        if exercises:
            raise ContentError(f"{where}: um boss de mundo não pode ter exercícios (campo 'exercises')")
        return exercises
    if not exercises:
        raise ContentError(f"{where}: o nível não tem exercícios (campo 'exercises')")
    functions = [ex.function for ex in exercises if ex.type == "code"]
    for function in functions:
        if functions.count(function) > 1:
            raise ContentError(
                f"{where}: há mais de um exercício code com a 'function' {function!r}"
            )
    if case and kind == "zone_boss":
        codes = [i for i, ex in enumerate(exercises) if ex.type == "code"]
        labs = all(ex.type == "lab" for ex in exercises)
        if codes != [len(exercises) - 1] and not labs:
            raise ContentError(
                f"{where}: um boss de zona case tem exatamente um exercício de 'type' code "
                "e é o último de 'exercises'"
            )
    return exercises


def _parse_format(data: dict, kind: str, where: str) -> str:
    level_format = data.get("format", "classic")
    if not isinstance(level_format, str) or level_format not in LEVEL_FORMATS:
        raise ContentError(f"{where}: 'format' tem de ser um de {', '.join(LEVEL_FORMATS)}")
    if level_format == "case" and kind == "world_boss":
        raise ContentError(f"{where}: um nível de 'kind' world_boss não pode ter 'format' case")
    return level_format


def _parse_minutes(data: dict, where: str, required: bool) -> int:
    if "minutes" not in data and not required:
        return 0
    minutes = _require(data, "minutes", int, where)
    if not 1 <= minutes <= MAX_MINUTES:
        raise ContentError(f"{where}: 'minutes' tem de ser um inteiro de 1 a {MAX_MINUTES}")
    return minutes


def _parse_guess(data: dict, where: str, hook: str) -> Guess:
    raw = _require(data, "guess", dict, where)
    spot = f"{where}, tabela 'guess'"
    prompt = _require(raw, "prompt", str, spot)
    _check_words(prompt, "prompt", spot, 1, GUESS_PROMPT_MAX_WORDS)
    _check_total_words((hook, prompt), "'hook' e 'prompt'", spot, HOOK_AND_GUESS_MAX_WORDS)
    options = _text_list(raw, "options", spot, 2)
    if len(options) > GUESS_MAX_OPTIONS:
        raise ContentError(f"{spot}: 'options' tem {len(options)} opções e o máximo é {GUESS_MAX_OPTIONS}")
    consequences = _require(raw, "consequences", list, spot)
    if len(consequences) != len(options) or not all(isinstance(c, str) for c in consequences):
        raise ContentError(f"{spot}: 'consequences' tem de ter um texto por cada opção de 'options'")
    for consequence in consequences:
        _check_words(consequence, "consequences", spot, 1, CONSEQUENCE_MAX_WORDS)
    teach = _require(raw, "teach", str, spot)
    _check_words(teach, "teach", spot, 1, TEACH_MAX_WORDS)
    for consequence in consequences:
        _check_total_words((consequence, teach), "'consequences' e 'teach'", spot, TEACH_MAX_WORDS)
    best = None
    if "best" in raw:
        best = _require(raw, "best", int, spot)
        if not 0 <= best < len(options):
            raise ContentError(f"{spot}: 'best' tem de ser um índice entre 0 e {len(options) - 1}")
    return Guess(prompt, options, tuple(consequences), teach, _optional_diagram(raw, spot), best)


def _parse_review(data: dict, where: str, kind: str) -> tuple[Exercise, ...]:
    """Perguntas de escolha que só saem na revisão espaçada: não contam para o nível nem para a ficha."""
    raws = _tables(data, "review", where)
    if raws and kind != "lesson":
        raise ContentError(f"{where}: 'review' só existe nas lições")
    found = []
    for i, raw in enumerate(raws, start=1):
        spot = f"{where}, pergunta de revisão {i}"
        unknown = sorted(set(raw) - {"prompt", "options", "answer", "explanation"})
        if unknown:
            raise ContentError(f"{spot}: campos desconhecidos: {', '.join(unknown)}")
        options = _text_list(raw, "options", spot, 3)
        answer = _require(raw, "answer", int, spot)
        if not 0 <= answer < len(options) or len(set(options)) != len(options):
            raise ContentError(f"{spot}: 'answer' tem de apontar para uma das 'options', todas diferentes")
        found.append(Exercise("choice", _text(raw, "prompt", spot), _text(raw, "explanation", spot), options=options,
                              answer=answer))
    return tuple(found)


def _parse_case_fields(data: dict, where: str) -> dict:
    """Campos de topo de um nível case, prontos para passar a Level."""
    hook = _require(data, "hook", str, where)
    _check_words(hook, "hook", where, HOOK_MIN_WORDS, HOOK_MAX_WORDS)
    teaser = _optional_str(data, "teaser", where)
    _check_words(teaser, "teaser", where, 0, TEASER_MAX_WORDS)
    return {
        "ticket": _positive_int(data, "ticket", where),
        "hook": hook,
        "teaser": teaser,
        "guess": _parse_guess(data, where, hook),
    }


def parse_level(data: dict, where: str) -> Level:
    level_id = _require(data, "id", str, where)
    if not LEVEL_ID.fullmatch(level_id):
        raise ContentError(
            f"{where}: 'id' só pode ter letras minúsculas, algarismos e hífenes, sem começar por hífen"
        )
    world = _positive_int(data, "world", where)
    number = _positive_int(data, "number", where)
    title = _require(data, "title", str, where)
    kind = _require(data, "kind", str, where)
    if kind not in LEVEL_KINDS:
        raise ContentError(f"{where}: 'kind' desconhecido '{kind}'")
    if is_boss_number(number) != (kind != "lesson"):
        raise ContentError(
            f"{where}: 'kind' não condiz com o número {number}: os múltiplos de 5 são "
            "zone_boss ou world_boss e os restantes são lesson"
        )
    roadmap = _require(data, "roadmap", str, where)
    reference = _text(data, "reference", where) if kind == "lesson" else ""
    level_format = _parse_format(data, kind, where)
    case = level_format == "case"
    if case:
        case_fields = _parse_case_fields(data, where)
    else:
        _reject(data, CASE_LEVEL_FIELDS, where, "num nível classic")
        case_fields = {}
    minutes = _parse_minutes(data, where, required=case)

    cards = []
    for i, raw in enumerate(_tables(data, "cards", where), start=1):
        spot = f"{where}, cartão {i}"
        cards.append(Card(_require(raw, "title", str, spot), _require(raw, "text", str, spot)))

    links = []
    for i, raw in enumerate(_tables(data, "links", where), start=1):
        spot = f"{where}, ligação {i}"
        links.append(Link(_require(raw, "label", str, spot), _require(raw, "url", str, spot)))

    return Level(
        id=level_id,
        world=world,
        number=number,
        title=title,
        kind=kind,
        roadmap=roadmap,
        cards=tuple(cards),
        exercises=_parse_exercises(data, kind, where, case),
        links=tuple(links),
        reference=reference,
        boss=_parse_boss(data, kind, where, case),
        format=level_format,
        minutes=minutes,
        review=_parse_review(data, where, kind),
        **case_fields,
    )


def _check_unique(loaded: list[tuple[Path, Level]]) -> None:
    ids, numbers, tickets = {}, {}, {}
    for path, level in loaded:
        if level.format == "case":
            if level.ticket in tickets:
                raise ContentError(
                    f"{path}: 'ticket' repetido: {level.ticket} (também em {tickets[level.ticket]})"
                )
            tickets[level.ticket] = path
        if level.id in ids:
            raise ContentError(f"{path}: 'id' de nível repetido: '{level.id}' (também em {ids[level.id]})")
        if level.number in numbers:
            raise ContentError(
                f"{path}: 'number' de nível repetido: {level.number} (também em {numbers[level.number]})"
            )
        ids[level.id] = path
        numbers[level.number] = path


def _check_world_bosses(loaded: list[tuple[Path, Level]]) -> None:
    """Em cada mundo há no máximo um boss de mundo, e é o nível com o maior número."""
    last_number = {}
    for _path, level in loaded:
        last_number[level.world] = max(level.number, last_number.get(level.world, 0))
    seen = {}
    for path, level in loaded:
        if level.kind != "world_boss":
            continue
        if level.world in seen:
            raise ContentError(
                f"{path}: o mundo {level.world} tem mais de um boss de mundo (o outro está em {seen[level.world]})"
            )
        if level.number != last_number[level.world]:
            raise ContentError(
                f"{path}: o boss de mundo tem de ser o último nível do mundo {level.world}"
            )
        seen[level.world] = path


def _check_reviewable(loaded: list[tuple[Path, Level]]) -> None:
    """A revisão espaçada precisa de perguntas: uma lição só com exercícios práticos usa o palpite."""
    for path, level in loaded:
        if (level.kind == "lesson" and level.guess is not None and level.guess.best is None
                and all(exercise.type in ("lab", "code", "mission") for exercise in level.exercises)):
            raise ContentError(f"{path}: sem perguntas para a revisão espaçada; "
                               "marca em [guess] a opção certa, com 'best'")


OWN_FILES = ("area.toml", "narrativa.toml", "roadmap.toml")     # cada um tem o seu leitor


def load_levels(root: Path) -> list[Level]:
    """Lê todos os níveis de uma pasta, ordenados pelo número do nível."""
    # Os cenários de raid (V8.4), as revisões, as intros e as etiquetas têm pasta e leitor próprios.
    others = (root / "raids", root / "revisoes", root / "intros", root / "etiquetas")
    files = sorted(path for path in root.glob("**/*.toml")
                   if path.name not in OWN_FILES and not any(path.is_relative_to(folder) for folder in others))
    if not files:
        raise ContentError(f"{root}: não há ficheiros de conteúdo (.toml)")

    loaded = []
    for path in files:
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            raise ContentError(f"{path}: TOML inválido ({exc})") from exc
        except OSError as exc:
            # Uma pasta chamada "x.toml", falta de permissão de leitura, etc.
            reason = exc.strerror or type(exc).__name__
            raise ContentError(
                f"{path}: não foi possível ler o ficheiro ({reason})"
            ) from exc
        loaded.append((path, parse_level(data, str(path))))

    loaded.sort(key=lambda pair: pair[1].number)
    _check_unique(loaded)
    _check_world_bosses(loaded)
    _check_reviewable(loaded)
    return [level for _path, level in loaded]
