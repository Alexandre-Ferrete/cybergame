python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/ajuda.py"); t = open(f).read()
t = t.replace('''        cur.execute("SELECT id FROM ajuda WHERE texto LIKE %s ORDER BY id LIMIT 3", (f"%{pergunta}%",))
''', '''        v = vetor(pergunta)
        cur.execute("SELECT id FROM ajuda WHERE vetor <=> %s < 0.4 ORDER BY vetor <=> %s LIMIT 3", (v, v))
''')
open(f, "w").write(t)
FIM
