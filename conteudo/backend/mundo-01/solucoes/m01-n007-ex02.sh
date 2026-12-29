python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    resposta.headers["Cache-Control"] = "public, max-age=30"
''', '''    if request.path == "/espetaculos":
        resposta.headers["Cache-Control"] = "public, max-age=30"
    else:
        resposta.headers["Cache-Control"] = "no-store"
''')
open(f, "w").write(t)
FIM
