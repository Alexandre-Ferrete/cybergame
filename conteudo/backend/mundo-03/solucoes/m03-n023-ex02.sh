python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''cur.execute(f"SELECT id, nome, lugares FROM reservas WHERE nome = '{nome}' ORDER BY id")''', '''cur.execute("SELECT id, nome, lugares FROM reservas WHERE nome = %s ORDER BY id", (nome,))''')
t = t.replace('''cur.execute(f"INSERT INTO reservas (nome, lugares) VALUES ('{dados['nome']}', {dados['lugares']})")''', '''cur.execute("INSERT INTO reservas (nome, lugares) VALUES (%s, %s)", (dados["nome"], dados["lugares"]))''')
open(f, "w").write(t)
FIM
