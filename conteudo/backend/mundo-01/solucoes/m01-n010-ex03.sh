python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.split('@app.post("/mapas")')[0] + '''def trabalha(id):
    MAPAS[id] = {"estado": "feito", "mapa": desenha()}


@app.post("/mapas")
def novo_mapa():
    id = len(MAPAS) + 1
    MAPAS[id] = {"estado": "a fazer"}
    threading.Thread(target=trabalha, args=(id,)).start()
    return jsonify(MAPAS[id]), 202, {"Location": f"/mapas/{id}"}


@app.get("/mapas/<int:id>")
def mapa(id):
    if id not in MAPAS:
        return jsonify({"erro": "mapa desconhecido"}), 404
    return jsonify(MAPAS[id])
'''
open(f, "w").write(t)
FIM
