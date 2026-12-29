python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.split('@app.get("/espetaculos")')[0] + '''@app.get("/espetaculos")
@app.get("/v1/espetaculos")
def espetaculos_v1():
    return jsonify(ESPETACULOS)


@app.get("/v2/espetaculos")
def espetaculos_v2():
    return jsonify([{**e, "preco": {"valor": e["preco"], "moeda": "EUR"}} for e in ESPETACULOS])
'''
open(f, "w").write(t)
FIM
