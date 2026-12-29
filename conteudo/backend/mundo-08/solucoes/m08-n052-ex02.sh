cat >> ~/api/app.py <<'FIM'


@app.get("/vivo")
def vivo():
    return jsonify({"vivo": True})


@app.get("/pronto")
def pronto():
    estado = {"base": base_responde(), "cache": cache_responde()}
    return jsonify(estado), 200 if estado["base"] else 503
FIM
