"""Corre o código do jogador num processo separado e corrige-o (COD-02, COD-03).

O jogo nunca importa nem executa o ficheiro do jogador no seu próprio processo.
O processo filho recebe os checks num ficheiro temporário e escreve o resultado
noutro. O stdout e o stderr do filho são deitados fora, por isso nada do que o
jogador imprimir consegue alterar o resultado.
"""

import json
import pickle
import shlex
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .model import Exercise

STATUSES = ("passed", "failed", "timeout", "error")

# Tamanho máximo de cada repr e de cada texto de exceção mostrados ao jogador.
REPR_LIMIT = 200
# Nenhum detail nem message passa deste tamanho.
_TEXT_LIMIT = 1000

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


def run_check(function, args, expected):
    try:
        got = to_lists(function(*args))
        if got == expected:
            return {"passed": True}
        return {"passed": False, "got": short_text(repr, got), "expected": short_text(repr, expected)}
    except BaseException as exc:
        return {"passed": False, "exception": error_name(exc), "text": short_text(str, exc)}


with open(request_path, "rb") as handle:
    request = pickle.load(handle)

namespace = {"__name__": "jogador", "__file__": player_path}
try:
    with open(player_path, "rb") as handle:
        source = handle.read()
    exec(compile(source, player_path, "exec"), namespace)
except BaseException as exc:
    finish({"kind": "import_error", "exception": error_name(exc), "text": short_text(str, exc)})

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


def editor_command(path: Path, environ: Mapping[str, str]) -> list[str] | None:
    """Comando para abrir o ficheiro no editor do jogador, ou None se não houver editor."""
    for name in ("CYBERJOGO_EDITOR", "VISUAL", "EDITOR"):
        value = environ.get(name, "").strip()
        if value:
            try:
                return [*shlex.split(value), str(path)]
            except ValueError:  # por exemplo aspas por fechar
                return None
    return None


def run_checks(path: Path, exercise: Exercise, python: str | None = None) -> RunReport:
    """Corre os checks do exercício contra o ficheiro do jogador, num processo separado."""
    if exercise.type != "code":
        raise ValueError("só os exercícios code têm checks para correr")
    if not path.is_file():
        return _error(f"O ficheiro {path} não existe.")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        request_path = Path(folder) / "pedido.pickle"
        result_path = Path(folder) / "resultado.json"
        request = {
            "function": exercise.function,
            "checks": [(check.args, check.expected) for check in exercise.checks],
        }
        # Protocolo 4: lido por qualquer Python a partir do 3.4.
        request_path.write_bytes(pickle.dumps(request, protocol=4))
        # -I: o filho ignora variáveis PYTHON* e não põe a pasta atual no sys.path.
        # -X utf8: imprimir acentos nunca falha, seja qual for a consola.
        command = [python or sys.executable, "-I", "-X", "utf8", "-c", _CHILD,
                   str(path), str(request_path), str(result_path), str(REPR_LIMIT)]
        try:
            subprocess.run(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=exercise.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            # subprocess.run já terminou o processo filho antes de levantar a exceção.
            return RunReport(
                "timeout",
                (),
                f"O teu código demorou mais de {exercise.timeout:g} segundos e foi interrompido. "
                "Verifica se há algum ciclo que nunca termina.",
            )
        except OSError as exc:
            return _error(f"Não foi possível correr o Python ({type(exc).__name__}: {exc}).")
        # Lido dentro do bloco: a pasta temporária é apagada à saída, seja qual for o resultado.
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
        return _error(
            "O teu ficheiro deu erro ao ser carregado: "
            f"{_exception_text(result)}."
        )
    if kind == "missing":
        return _error(f"O teu ficheiro não define a função {exercise.function}.")
    if kind == "not_callable":
        return _error(f"No teu ficheiro, {exercise.function} não é uma função.")
    raw_results = result.get("results") if kind == "checks" else None
    if not _valid_results(raw_results, len(exercise.checks)):
        return _error(_UNFINISHED)

    results = tuple(
        CheckResult(check.name, raw["passed"], _detail(check.expected, raw))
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


def _exception_text(raw: dict) -> str:
    """Nome da classe da exceção e, se houver, a sua mensagem."""
    name, text = _cut(str(raw.get("exception", ""))), _cut(str(raw.get("text", "")))
    return f"{name}: {text}" if text else name


def _detail(expected, raw: dict) -> str:
    # O filho já cortou os textos; cortar outra vez protege de um resultado forjado.
    if raw["passed"]:
        return ""
    if "exception" in raw:
        return _bounded(f"a função levantou {_exception_text(raw)}")
    wanted = _cut(str(raw.get("expected", repr(expected))))
    got = _cut(str(raw.get("got", "?")))
    return _bounded(f"esperado {wanted}, obtido {got}")
