python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/ajuda.py"); t = open(f).read()
t = t.replace('''    return {"resposta": pergunta(p), "fontes": []}
''', '''    achados = procura(p)
    if not achados:
        return NAO_SEI
    contexto = "\\n".join(f"[{id}] {texto}" for id, texto in achados)
    resposta = pergunta(f"Responde só com o que está nestes textos:\\n{contexto}\\n\\nPergunta: {p}")
    return {"resposta": resposta, "fontes": [id for id, texto in achados]}
''')
open(f, "w").write(t)
FIM
