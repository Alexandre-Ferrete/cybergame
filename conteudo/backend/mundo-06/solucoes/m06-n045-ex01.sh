python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("import urllib.request\n", "import urllib.request\nfrom concurrent.futures import ThreadPoolExecutor\n", 1)
a = t.index('@app.get("/hoje")')
t = t[:a] + '''def tenta(endereco):
    try:
        return pede(endereco)
    except OSError:
        return None


@app.get("/hoje")
def hoje():
    with ThreadPoolExecutor(len(SERVICOS)) as equipa:
        respostas = equipa.map(tenta, SERVICOS.values())
    return jsonify(dict(zip(SERVICOS, respostas)))
'''
open(f, "w").write(t)
FIM
