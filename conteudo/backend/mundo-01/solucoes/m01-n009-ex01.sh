cat >> ~/api/app.py <<'FIM'


@app.after_request
def autoriza(resposta):
    resposta.headers["Access-Control-Allow-Origin"] = "https://palco.test"
    resposta.headers["Access-Control-Allow-Methods"] = "GET, POST"
    resposta.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resposta
FIM
