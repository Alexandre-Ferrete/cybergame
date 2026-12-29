python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("if memoria.get(chave) is not None:", 'if not memoria.set(chave, dados["nome"], nx=True, ex=300):').replace('    memoria.set(chave, dados["nome"])\n', "")
open(f, "w").write(t)
FIM
