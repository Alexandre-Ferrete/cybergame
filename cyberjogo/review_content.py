"""Lê e valida os relatórios da revisão de turno, em `conteudo/revisoes/*.toml`."""

import re
import tomllib
from pathlib import Path

from .content import ContentError, _check_lines, _check_words, _require, _tables, _text, _text_list
from .model import Level
from .review import APPROVE, Report

REVIEWS_DIR = "revisoes"
REPORT_ID = re.compile(r"[a-z0-9_]{1,20}")   # o mesmo que o registo de eventos aceita
KEYS = {"id", "level", "title", "evidence", "lines", "wrong", "correction", "why", "consequence", "rule"}
ONLY_WRONG = ("correction", "consequence")
MIN_LINES, MAX_LINES = 3, 4
EVIDENCE_MAX_LINES = 10
WORDS = {"title": 8, "line": 30, "correction": 30, "why": 45, "consequence": 25, "rule": 20}


def _report(data: dict, where: str, levels: dict) -> Report:
    unknown = sorted(set(data) - KEYS)
    if unknown:
        raise ContentError(f"{where}: campos desconhecidos: {', '.join(unknown)}")
    report_id = _text(data, "id", where)
    if not REPORT_ID.fullmatch(report_id):
        raise ContentError(f"{where}: 'id' só pode ter a-z, 0-9 e _, até 20 caracteres")
    level = _text(data, "level", where)
    if level not in levels or levels[level].kind != "lesson":
        raise ContentError(f"{where}: 'level' tem de ser o id de uma lição: {level!r}")
    lines = _text_list(data, "lines", where, MIN_LINES)
    if len(lines) > MAX_LINES:
        raise ContentError(f"{where}: 'lines' tem {len(lines)} linhas e o máximo é {MAX_LINES}")
    for number, line in enumerate(lines, start=1):
        _check_words(line, f"lines[{number}]", where, 1, WORDS["line"])
    wrong = _require(data, "wrong", int, where)
    if not APPROVE <= wrong <= len(lines):
        raise ContentError(f"{where}: 'wrong' tem de ser 0 (tudo certo) ou o número de uma linha")
    texts = {"correction": "", "consequence": ""}
    for key in ("title", "why", "rule", *ONLY_WRONG):
        if key in ONLY_WRONG and wrong == APPROVE:
            if key in data:
                raise ContentError(f"{where}: '{key}' não faz sentido num relatório certo")
            continue
        texts[key] = _text(data, key, where).strip()
        _check_words(texts[key], key, where, 1, WORDS[key])
    evidence = _text(data, "evidence", where).strip("\n")
    _check_lines(evidence, "evidence", where, EVIDENCE_MAX_LINES)
    return Report(id=report_id, level=level, evidence=evidence, lines=lines, wrong=wrong, **texts)


def load_reviews(content_dir: Path, levels: list[Level]) -> list[Report]:
    """Todos os relatórios, por ordem de ficheiro; [] se não houver pasta."""
    known = {level.id: level for level in levels}
    reports: list[Report] = []
    seen = set()
    for path in sorted((Path(content_dir) / REVIEWS_DIR).glob("*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            raise ContentError(f"{path.name}: não foi possível ler ({exc})") from None
        if set(data) != {"reports"}:
            raise ContentError(f"{path.name}: tem de ter só a lista 'reports'")
        for number, raw in enumerate(_tables(data, "reports", path.name), start=1):
            report = _report(raw, f"{path.name}, relatório {number}", known)
            if report.id in seen:
                raise ContentError(f"{path.name}, relatório {number}: id repetido: {report.id}")
            seen.add(report.id)
            reports.append(report)
    return reports
