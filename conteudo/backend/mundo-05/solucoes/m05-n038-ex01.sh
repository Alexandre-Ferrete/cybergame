python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py")
open(f, "w").write('''from flask import Flask, jsonify, request

app = Flask(__name__)


def preco(lugares, socio):
    total = lugares * 12
    if lugares >= 10:
        total = total - 15
    if socio:
        total = total * 0.8
    return total


@app.get("/preco")
def ver_preco():
    return jsonify({"total": preco(int(request.args["lugares"]), request.args.get("socio") == "sim")})


@app.post("/reservas")
def reserva():
    d = request.get_json()
    return jsonify({"nome": d["nome"], "total": preco(d["lugares"], d["socio"])}), 201


@app.post("/grupos")
def grupo():
    resposta = []
    for g in request.get_json():
        resposta.append(preco(g["lugares"], g["socio"]))
    return jsonify({"totais": resposta, "soma": sum(resposta)})
''')
FIM
