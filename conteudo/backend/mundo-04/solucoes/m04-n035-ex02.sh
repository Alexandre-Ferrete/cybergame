python3 - <<'FIM'
import os
f = os.path.expanduser("~/muda.py"); t = open(f).read()
a = t.index("        # Se este nome")
open(f, "w").write(t[:a] + """        if gaveta(nome) != numero:
            gavetas[gaveta(nome)].set(chave, origem.get(chave))
            origem.delete(chave)
""")
FIM
python3 ~/muda.py
