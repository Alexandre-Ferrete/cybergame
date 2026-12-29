"""Serve ~/api/app.py em http://127.0.0.1:5000 e volta a lê-lo sempre que um ficheiro .py da pasta muda.

Um erro no ficheiro aparece na resposta e em ~/servidor.log. É o que faz o modo de desenvolvimento do Flask.
"""

import os
import sys
import threading
import traceback

from werkzeug.serving import run_simple

FOLDER = "/home/ops/api"
lock = threading.Lock()
seen, current = None, None


def changed():
    return sorted((name, os.stat(os.path.join(FOLDER, name)).st_mtime_ns) for name in os.listdir(FOLDER) if name.endswith(".py"))


def application(environ, start_response):
    global seen, current
    with lock:
        if changed() != seen:
            seen = changed()
            for name, module in list(sys.modules.items()):
                if (getattr(module, "__file__", None) or "").startswith(FOLDER):
                    del sys.modules[name]
            try:
                import app
                current = app.app
            except BaseException:
                current = traceback.format_exc(limit=-3)
                print(current, file=sys.stderr, flush=True)
    if isinstance(current, str):
        start_response("500 Internal Server Error", [("Content-Type", "text/plain; charset=utf-8")])
        return [f"O app.py tem um erro e não arranca:\n\n{current}".encode()]
    return current(environ, start_response)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, FOLDER)
    os.chdir(FOLDER)
    run_simple("127.0.0.1", 5000, application, threaded=True)
