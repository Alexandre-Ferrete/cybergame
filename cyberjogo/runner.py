"""Corre o código do jogador num processo separado e corrige-o (COD-02, COD-03).

O jogo nunca importa nem executa o ficheiro do jogador no seu próprio processo.
O processo filho recebe os checks num ficheiro temporário e escreve o resultado
noutro. O stdout e o stderr do filho são deitados fora, por isso nada do que o
jogador imprimir consegue alterar o resultado.
"""

import json
import pickle
import re
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .model import Exercise

STATUSES = ("passed", "failed", "timeout", "error", "cancelled")

# Tamanho máximo de cada repr e de cada texto de exceção mostrados ao jogador.
REPR_LIMIT = 200
# Nenhum detail nem message passa deste tamanho.
_TEXT_LIMIT = 1000

_CANCELLED = "A execução dos testes foi cancelada antes de terminar."
# Intervalo entre verificações do cancelamento enquanto se espera pelo processo filho.
_POLL_SECONDS = 0.05

_UNFINISHED = "O programa terminou antes de os testes acabarem (por exemplo com os._exit)."

# Programa que corre no processo filho. Argumentos: ficheiro do jogador, ficheiro
# com o pedido (pickle escrito pelo jogo) e ficheiro onde fica o resultado (JSON).
# O jogo só lê JSON vindo do filho, nunca pickle.
_CHILD = r'''
import json, os, pickle, sys

player_path, request_path, result_path = sys.argv[1:4]
limit = int(sys.argv[4])
sys.argv = [player_path]


def finish(result):
    with open(result_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle)
    # Sai já: threads ou atexit do código do jogador não podem prender o processo.
    os._exit(0)


def error_name(exc):
    return type(exc).__name__


def cut(text):
    """Corta o texto ao limite: os primeiros limite - 3 caracteres e reticências."""
    return text if len(text) <= limit else text[:limit - 3] + "..."


def short_text(function, value):
    """repr ou str do valor, já cortado; nunca levanta exceção."""
    try:
        return cut(function(value))
    except BaseException as exc:
        return "<" + error_name(exc) + ">"


def to_lists(value):
    """Converte tuplos em listas, também dentro de listas, tuplos e dicionários."""
    if isinstance(value, (list, tuple)):
        return [to_lists(item) for item in value]
    if isinstance(value, dict):
        return {key: to_lists(item) for key, item in value.items()}
    return value


def player_line(exc):
    """Linha do último frame do traceback que pertence ao ficheiro do jogador, ou None."""
    line = None
    tb = exc.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == player_path:
            line = tb.tb_lineno
        tb = tb.tb_next
    return line


def import_line(exc):
    """Linha de um erro ao carregar o ficheiro: a do SyntaxError, se for no ficheiro do jogador."""
    if isinstance(exc, SyntaxError) and exc.filename == player_path:
        return exc.lineno
    return player_line(exc)


def run_check(function, args, expected):
    try:
        got = to_lists(function(*args))
        if got == expected:
            return {"passed": True}
        return {"passed": False, "expected": short_text(repr, expected), "got": short_text(repr, got)}
    except BaseException as exc:
        return {"passed": False, "exception": error_name(exc), "text": short_text(str, exc),
                "line": player_line(exc)}


with open(request_path, "rb") as handle:
    request = pickle.load(handle)

namespace = {"__name__": "jogador", "__file__": player_path}
try:
    with open(player_path, "rb") as handle:
        source = handle.read()
    exec(compile(source, player_path, "exec"), namespace)
except BaseException as exc:
    finish({"kind": "import_error", "exception": error_name(exc), "text": short_text(str, exc),
            "line": import_line(exc)})

function = namespace.get(request["function"])
if function is None:
    finish({"kind": "missing"})
if not callable(function):
    finish({"kind": "not_callable"})

finish({"kind": "checks",
        "results": [run_check(function, args, expected) for args, expected in request["checks"]]})
'''


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str      # "" se passou
    call: str = ""   # a chamada feita, por exemplo is_even(4)
    note: str = ""   # o erro explicado a quem começa


@dataclass(frozen=True)
class RunReport:
    status: str
    results: tuple[CheckResult, ...]
    message: str     # texto para o jogador; "" quando status é "passed" ou "failed"

    @property
    def passed(self) -> bool:
        return self.status == "passed"


def ensure_file(path: Path, exercise: Exercise) -> bool:
    """Cria o ficheiro do jogador com o esqueleto, se ainda não existir."""
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(exercise.starter.encode("utf-8"))
    return True


def run_checks(
    path: Path,
    exercise: Exercise,
    python: str | None = None,
    cancel: threading.Event | None = None,
) -> RunReport:
    """Corre os checks do exercício contra o ficheiro do jogador, num processo separado.

    Se o evento cancel for posto (de outra thread), o processo filho é terminado e
    o relatório tem status "cancelled".
    """
    if exercise.type != "code":
        raise ValueError("só os exercícios code têm checks para correr")
    if cancel is not None and cancel.is_set():
        return _cancelled()
    try:
        if not path.is_file():
            return _error(f"O ficheiro {path} não existe.")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            # Lido dentro do bloco: a pasta temporária é apagada à saída, seja qual for o resultado.
            return _run_in_folder(Path(folder), path, exercise, python or sys.executable, cancel)
    except OSError as exc:
        # O ambiente falhou (pasta temporária ou ficheiro do pedido): o jogo não pode rebentar.
        return _error(f"Não foi possível preparar os testes ({type(exc).__name__}: {exc}).")


def _run_in_folder(
    folder: Path, path: Path, exercise: Exercise, python: str, cancel: threading.Event | None
) -> RunReport:
    """Escreve o pedido na pasta temporária, corre o processo filho e lê o resultado."""
    request_path = folder / "pedido.pickle"
    result_path = folder / "resultado.json"
    request = {
        "function": exercise.function,
        "checks": [(check.args, check.expected) for check in exercise.checks],
    }
    # Protocolo 4: lido por qualquer Python a partir do 3.4.
    request_path.write_bytes(pickle.dumps(request, protocol=4))
    # -I: o filho ignora variáveis PYTHON* e não põe a pasta atual no sys.path.
    # -X utf8: imprimir acentos nunca falha, seja qual for a consola.
    command = [python, "-I", "-X", "utf8", "-c", _CHILD,
               str(path), str(request_path), str(result_path), str(REPR_LIMIT)]
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError as exc:
        return _error(f"Não foi possível correr o Python ({type(exc).__name__}: {exc}).")
    outcome = _wait(process, exercise.timeout, cancel)
    if outcome == "cancelled":
        return _cancelled()
    if outcome == "timeout":
        return RunReport(
            "timeout",
            (),
            f"O teu código demorou mais de {exercise.timeout:g} segundos e foi interrompido. "
            "Verifica se há algum ciclo que nunca termina.",
        )
    return read_report(result_path, exercise)


def read_report(result_path: Path, exercise: Exercise) -> RunReport:
    """Transforma o ficheiro de resultado escrito pelo processo filho no relatório final.

    O ficheiro está ao alcance do código do jogador, por isso o seu conteúdo
    nunca faz levantar uma exceção: o que não for o esperado dá status "error".
    """
    try:
        return _report(exercise, _read_result(result_path))
    except RecursionError:
        return _error(_UNFINISHED)


def _wait(process: subprocess.Popen, timeout: float, cancel: threading.Event | None) -> str:
    """Espera pelo processo filho; devolve "done", "timeout" ou "cancelled".

    Nos dois últimos casos o filho é terminado à força (kill). Em todos os casos o
    processo já foi recolhido quando a função regressa.
    """
    deadline = time.monotonic() + timeout
    try:
        while True:
            try:
                process.wait(timeout=_POLL_SECONDS)
                return "done"
            except subprocess.TimeoutExpired:
                pass
            if cancel is not None and cancel.is_set():
                return "cancelled"
            if time.monotonic() >= deadline:
                return "timeout"
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def _cancelled() -> RunReport:
    return RunReport("cancelled", (), _CANCELLED)


def _error(message: str) -> RunReport:
    return RunReport("error", (), _bounded(message))


def _cut(text: str, limit: int = REPR_LIMIT) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _bounded(text: str) -> str:
    return _cut(text, _TEXT_LIMIT)


def _read_result(result_path: Path) -> dict | None:
    """Lê o resultado escrito pelo filho; None se faltar ou não for o esperado."""
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        # ValueError inclui texto que não é UTF-8 nem JSON; RecursionError, um JSON
        # com aninhamento muito profundo.
        return None
    return result if isinstance(result, dict) else None


def _report(exercise: Exercise, result: dict | None) -> RunReport:
    kind = result.get("kind") if result else None
    if kind == "import_error":
        said = f"O teu ficheiro deu erro ao ser carregado: {_exception_text(result)}."
        return _error(" ".join(filter(None, (said, explain(result)))))
    if kind == "missing":
        return _error(f"O teu ficheiro não define a função {exercise.function}.")
    if kind == "not_callable":
        return _error(f"No teu ficheiro, {exercise.function} não é uma função.")
    raw_results = result.get("results") if kind == "checks" else None
    if not _valid_results(raw_results, len(exercise.checks)):
        return _error(_UNFINISHED)

    results = tuple(
        CheckResult(check.name, raw["passed"], _detail(check.expected, raw), _call(exercise.function, check.args),
                    "" if raw["passed"] else explain(raw, check.expected))
        for check, raw in zip(exercise.checks, raw_results)
    )
    status = "passed" if all(r.passed for r in results) else "failed"
    return RunReport(status, results, "")


def _valid_results(raw_results, count: int) -> bool:
    return (
        isinstance(raw_results, list)
        and len(raw_results) == count
        and all(isinstance(raw, dict) and isinstance(raw.get("passed"), bool) for raw in raw_results)
    )


def _call(function: str, args) -> str:
    """A chamada feita num check, como o jogador a escreveria: is_even(4)."""
    return _cut(f"{function}({', '.join(repr(arg) for arg in args)})")


def _line(raw: dict) -> int | None:
    """Linha do ficheiro do jogador indicada pelo filho; None se faltar ou não for válida."""
    line = raw.get("line")
    valid = isinstance(line, int) and not isinstance(line, bool) and line >= 1
    return line if valid else None


def _exception_text(raw: dict) -> str:
    """Nome da classe da exceção, a linha do ficheiro do jogador e a mensagem, quando existem."""
    name, text = _cut(str(raw.get("exception", ""))), _cut(str(raw.get("text", "")))
    line = _line(raw)
    where = f"{name} na linha {line}" if line else name
    return f"{where}: {text}" if text else where


# Os erros mais comuns de quem começa, por palavras simples: (exceção, pedaço da mensagem, o que quer dizer).
_PLAIN = (
    ("IndentationError", "expected an indented block",
     "O que está dentro de uma função, de um if ou de um for começa 4 espaços mais à direita."),
    ("IndentationError", "", "Essa linha não está alinhada com as vizinhas. Conta os espaços no início."),
    ("TabError", "", "Essa linha não está alinhada com as vizinhas. Conta os espaços no início."),
    ("SyntaxError", "expected ':'", "Faltam os dois pontos no fim dessa linha."),
    ("SyntaxError", "unterminated", "Há uma aspa que abre e não fecha."),
    ("SyntaxError", "was never closed", "Há um parêntese que abre e não fecha."),
    ("SyntaxError", "instead of '='", "Para comparar são dois iguais: =="),
    ("SyntaxError", "forgot a comma", "Falta alguma coisa a meio: uma vírgula, um sinal, ou as aspas à volta de um texto."),
    ("SyntaxError", "outside function", "O return está encostado à margem. Dentro da função, começa 4 espaços mais à direita."),
    ("SyntaxError", "", "O Python não percebeu essa linha. Vê, nela e na de cima: as aspas, os parênteses, os dois pontos, "
                        "os sinais (vezes é *) e as palavras do Python, que são em minúsculas."),
    ("KeyError", "", "A ficha não tem essa chave. O nome da chave leva aspas, e tem de estar escrito tal e qual."),
    ("IndexError", "", "A lista não tem essa posição. A primeira é a 0."),
)


def explain(raw: dict, expected=None) -> str:
    """Uma frase em português para quem ainda não lê os erros do Python; vazia quando não há nada seguro a dizer."""
    name, text, got = (str(raw.get(key, "")) for key in ("exception", "text", "got"))
    if name in ("NameError", "UnboundLocalError"):
        found = re.search(r"'(\w+)'", text)
        if not found:
            return ""
        if name == "UnboundLocalError":
            return f"Usaste {found[1]} antes de ter um valor. Se é a chave de uma ficha, leva aspas."
        return (f"O Python não conhece {found[1]}. Se é um texto ou uma chave, faltam-lhe as aspas. Se é um nome, vê se está "
                "escrito igual. Para lhe dar um valor é um só =.")
    if name == "TypeError" and "not supported between" in text and "'int'" in text and "'str'" in text:
        return "Comparaste um número com um texto. O número escreve-se sem aspas."
    if name == "TypeError" and "'bool' object is not callable" in text:
        return "Deste a resposta, e não a pergunta: falta a palavra lambda e os dois pontos antes dela."
    if name == "TypeError" and re.search(r"'(list|dict)' object is not callable", text):
        return "Para tirar uma coisa de uma lista ou de uma ficha, os parênteses são retos: [ ]"
    if name == "TypeError" and "unsupported operand" in text and "'int'" in text and "'list'" in text:
        return "Juntaste um número com a lista inteira. Dentro do for, usa o nome que dás a cada coisa da lista."
    if name == "TypeError" and "str" in text and "int" in text and ("concatenate" in text or "operand" in text):
        return "Juntaste um texto com um número. Para meter um número num texto, usa f\"...{numero}...\"."
    for kind, piece, meaning in _PLAIN:
        if name == kind and piece in text:
            return meaning
    if name or not got:
        return ""
    if got == "None" and expected is not None:
        return "None quer dizer nada. É o que sai quando falta o return: print mostra, return devolve."
    if isinstance(expected, str):
        if re.search(r"\{\w+[^{}]*\}", got) and not re.search(r"\{\w+[^{}]*\}", expected):
            return "As chavetas saíram tal e qual: falta o f colado à primeira aspa, f\"...\""
        if got == repr(expected.strip()) or "".join(got.split()) == "".join(repr(expected).split()):
            return "É quase isso: compara os espaços."
        if got.lower() == repr(expected).lower():
            return "É quase isso: compara as maiúsculas e as minúsculas."
    elif type(expected) in (int, float) and got == repr(str(expected)):
        return "Entre aspas é um texto. Aqui pede-se o número, sem aspas."
    return ""


def _detail(expected, raw: dict) -> str:
    # O filho já cortou os textos; cortar outra vez protege de um resultado forjado.
    if raw["passed"]:
        return ""
    if "exception" in raw:
        return _bounded(f"a função levantou {_exception_text(raw)}")
    wanted = _cut(str(raw.get("expected", repr(expected))))
    got = _cut(str(raw.get("got", "?")))
    return _bounded(f"esperado {wanted}, obtido {got}")
