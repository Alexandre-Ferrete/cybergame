"""O terminal a fingir de quem começa: meia dúzia de ficheiros e quatro comandos (docs/areas.md).

Responde como o de uma máquina Linux e junta uma dica em português. Nada disto corre no computador do jogador.
"""

import posixpath
import shlex
from dataclasses import dataclass

HOME = "/home/tu"
COMMANDS = ("ls", "cat", "cd", "pwd")
NOT_A_FOLDER = "Not a directory"
TRIES_BEFORE_ANSWER = 4            # enganos até a dica dizer o comando
ELSEWHERE = "Correu bem, mas o pedido é outro. Lê-o outra vez."
BACK = "Correu bem, mas saíste da tua pasta. Escreve só cd e carrega em Enter, para voltares."
SPECIAL = "*?[]{}$;|&<>()`\\!#"      # num Linux querem dizer alguma coisa; aqui não
NOT_HERE = "Não está nesta pasta. Escreve só cd e carrega em Enter, para voltares à tua."


@dataclass(frozen=True)
class Reply:
    folder: str                    # a pasta em que se fica
    output: str = ""
    tip: str = ""
    did: tuple = ()                # o que se conseguiu fazer: (comando, caminho); vazio se falhou


def prompt(host: str, folder: str) -> str:
    """`tu@bibi:~$` passa a `tu@bibi:~/livros$`."""
    inside = folder == HOME or folder.startswith(HOME + "/")
    return f"{host.rpartition(':')[0]}:{'~' + folder[len(HOME):] if inside else folder}$"


def _folders(files: dict) -> set[str]:
    found = {"/", HOME}
    for name in files:
        path = posixpath.dirname(posixpath.join(HOME, name))
        while path not in found:
            found.add(path)
            path = posixpath.dirname(path)
    return found | {posixpath.dirname(HOME)}


def run(files: dict, folder: str, line: str) -> Reply:
    """Corre uma linha. `files` são os ficheiros da pasta pessoal: nome (ou pasta/nome) -> texto."""
    special = next((char for char in line if char in SPECIAL), None)
    if special:
        return Reply(folder, "", f"Este terminal é pequeno e não conhece o sinal {special}. Aqui não faz falta.")
    try:
        words = shlex.split(line)
    except ValueError:
        return Reply(folder, "", "Ficou uma aspa por fechar.")
    if not words:
        return Reply(folder)
    name, places = words[0], words[1:]
    if name not in COMMANDS:
        return Reply(folder, f"{name}: command not found", _unknown(files, folder, name))
    if any(place.startswith("-") for place in places):
        return Reply(folder, "", f"Aqui, o {name} usa-se sem opções (o que começa por -).")
    if name == "pwd":
        return Reply(folder, folder, ELSEWHERE, ("pwd", folder))
    if "" in places:
        return Reply(folder, "", "Entre as aspas não há nome nenhum.")
    if len(places) > 1:
        return Reply(folder, "", f"Aqui, o {name} recebe um só nome de cada vez.")
    if name == "cat" and not places:
        return Reply(folder, "", "Falta dizer que ficheiro queres ler: cat, um espaço e o nome.")
    where = places[0] if places else "~" if name == "cd" else "."
    full = HOME + where[1:] if where == "~" or where.startswith("~/") else where
    path = posixpath.normpath(posixpath.join(folder, full))
    texts = {posixpath.join(HOME, file): text for file, text in files.items()}
    folders = _folders(files)
    is_file = path in texts
    broken = _broken(texts, folders, posixpath.join(folder, full))
    if broken:
        begin = {"ls": f"ls: cannot access '{where}'", "cat": f"cat: {where}", "cd": f"bash: cd: {where}"}[name]
        return Reply(folder, begin + ": " + broken,
                     "Isso é um ficheiro. A barra (/) no fim é só para pastas." if broken == NOT_A_FOLDER
                     else NOT_HERE if folder != HOME else "Não há nada com esse nome. Repara nas letras, nas maiúsculas e no fim do nome.")
    if name == "cat":
        if not is_file:
            return Reply(folder, f"cat: {where}: Is a directory", "Isso é uma pasta. O cat lê ficheiros.")
        return Reply(folder, texts[path].strip("\n"), ELSEWHERE, ("cat", path))
    if name == "cd":
        if is_file:
            return Reply(folder, f"bash: cd: {where}: Not a directory", "Isso é um ficheiro. Com cd só se entra em pastas.")
        return Reply(path, "", ELSEWHERE, ("cd", path))
    if is_file:
        return Reply(folder, where, ELSEWHERE, ("ls", path))
    inside = sorted(posixpath.basename(item) for item in {*texts, *folders} - {"/"} if posixpath.dirname(item) == path)
    return Reply(folder, "\n".join(inside), ELSEWHERE, ("ls", path))


def _broken(texts: dict, folders: set, full: str) -> str:
    """O erro do Linux para um caminho que não se consegue seguir, passo a passo; vazio se der."""
    at, steps = "/", full.split("/")[1:]
    for step in steps:
        if at in texts:
            return NOT_A_FOLDER
        at = posixpath.normpath(posixpath.join(at, step))
        if at not in texts and at not in folders:
            return "No such file or directory"
    return ""


def tip(answer: str, reply: Reply, tries: int) -> str:
    """A dica de uma linha que não resolveu o pedido. `tries` conta com esta."""
    if reply.folder != HOME:
        return BACK if reply.did else reply.tip
    return f"O comando é: {answer}" if tries >= TRIES_BEFORE_ANSWER else reply.tip


def _unknown(files: dict, folder: str, name: str) -> str:
    if name.lower() in COMMANDS:
        return "As maiúsculas contam. Experimenta em minúsculas."
    glued = next((command for command in COMMANDS if name.startswith(command)
                 and run(files, folder, f"{command} {name[len(command):]}").did and name[len(command):]), None)
    if glued:
        return f"Falta um espaço a seguir a {glued}."
    return "Este terminal não conhece esse comando. Aqui há ls, cat, cd e pwd."


def solves(files: dict, answer: str, reply: Reply) -> bool:
    """O que se fez é o que o comando da solução faz, escrito de que maneira for?"""
    return bool(reply.did) and reply.did == run(files, HOME, answer).did
