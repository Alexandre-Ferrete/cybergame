psql palco <<'FIM'
DELETE FROM bilhetes WHERE id NOT IN (SELECT min(id) FROM bilhetes GROUP BY sessao, cadeira);
ALTER TABLE bilhetes ADD UNIQUE (sessao, cadeira);
FIM
python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a, b = t.split("    with liga()")
corpo, fim = ("    with liga()" + b).split("    return jsonify(dados), 201")
t = (a + "    try:\n" + "".join("    " + x + "\n" for x in corpo.splitlines()) + "    except psycopg2.errors.UniqueViolation:\n"
     + '        return jsonify({"erro": "essa cadeira já está vendida"}), 409\n    return jsonify(dados), 201' + fim)
open(f, "w").write(t)
FIM
