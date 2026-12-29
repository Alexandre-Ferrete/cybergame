cat >> ~/api/app.py <<'FIM'


@app.get("/espetaculos")
def espetaculos():
    return jsonify(ESPETACULOS)
FIM
