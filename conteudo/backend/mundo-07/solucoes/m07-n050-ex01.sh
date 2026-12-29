python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/servidor_mcp.py"); t = open(f).read()
t = t.replace('''    return {"error": {"code": -32601''', '''    if metodo == "tools/list":
        return {"result": {"tools": [FERRAMENTA]}}
    if metodo == "tools/call":
        if dados["name"] != "lugares":
            return {"error": {"code": -32602, "message": "não há essa ferramenta"}}
        peca = dados["arguments"].get("peca")
        if peca not in LUGARES:
            return {"result": {"content": [{"type": "text", "text": "não há essa peça"}], "isError": True}}
        return {"result": {"content": [{"type": "text", "text": str(LUGARES[peca])}], "isError": False}}
    return {"error": {"code": -32601''')
open(f, "w").write(t)
FIM
