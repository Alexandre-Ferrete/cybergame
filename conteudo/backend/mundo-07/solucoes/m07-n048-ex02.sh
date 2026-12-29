python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/assistente.py"); t = open(f).read()
a = t.index("    resposta = pergunta(conversa)"); b = t.index('if __name__')
t = t[:a] + '''    for volta in range(5):
        resposta = pergunta(conversa)
        if "texto" in resposta:
            return resposta["texto"]
        try:
            resultado = FERRAMENTAS[resposta["ferramenta"]](**resposta["argumentos"])
        except Exception as erro:
            resultado = {"erro": repr(erro)}
        conversa.append({"quem": "modelo", **resposta})
        conversa.append({"quem": "ferramenta", "resultado": resultado})
    return DESISTO


''' + t[b:]
open(f, "w").write(t)
FIM
