"""Verifica a API do jogador numa cópia, para nada do que se pede aqui mexer na dele.

Lê Python da entrada: `m` é o app.py acabado de importar, `c` um cliente e `J` o corpo de uma resposta em JSON.
"""

import os
import pwd
import shutil
import sys
import tempfile

code = sys.stdin.read()
player = pwd.getpwnam("ops")
with tempfile.TemporaryDirectory() as folder:
    copy = shutil.copytree("/home/ops/api", folder + "/api")
    os.chmod(folder, 0o755)
    child = os.fork()
    if not child:
        os.setgid(player.pw_gid)
        os.setuid(player.pw_uid)
        status = 1
        try:
            os.chdir(copy)
            sys.dont_write_bytecode = True
            sys.path.insert(0, copy)
            import app as m
            exec(code, {"m": m, "c": m.app.test_client(), "J": lambda answer: answer.get_json(silent=True)})
            status = 0
        except BaseException as problem:
            print(type(problem).__name__, problem, file=sys.stderr)
        sys.stdout.flush()
        os._exit(status)
    sys.exit(os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) and 1)
