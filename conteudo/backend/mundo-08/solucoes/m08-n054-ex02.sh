psql palco -c "UPDATE pecas SET vendidos = (SELECT coalesce(sum(bilhetes), 0) FROM vendas WHERE vendas.peca = pecas.id)"
python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''        cur.execute("SELECT titulo FROM pecas WHERE id = %s", (id,))
        titulo = cur.fetchone()[0]
        cur.execute("SELECT coalesce(sum(bilhetes), 0) FROM vendas WHERE peca = %s", (id,))
        vendidos = cur.fetchone()[0]
''', '''        cur.execute("SELECT titulo, vendidos FROM pecas WHERE id = %s", (id,))
        titulo, vendidos = cur.fetchone()
''')
t = t.replace('''(dados["peca"], dados["bilhetes"]))
''', '''(dados["peca"], dados["bilhetes"]))
        cur.execute("UPDATE pecas SET vendidos = vendidos + %s WHERE id = %s", (dados["bilhetes"], dados["peca"]))
''')
open(f, "w").write(t)
FIM
