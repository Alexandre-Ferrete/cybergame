python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("from flask", "from html import escape\n\nfrom flask", 1)
t = t.replace("{critica['nome']}", "{escape(critica['nome'])}").replace("{critica['texto']}", "{escape(critica['texto'])}")
t += '''

@app.after_request
def protege(resposta):
    resposta.headers["Content-Security-Policy"] = "default-src 'self'"
    return resposta
'''
open(f, "w").write(t)
FIM
