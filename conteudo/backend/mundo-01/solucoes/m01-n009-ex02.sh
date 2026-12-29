python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    return jsonify(list(pessoas_a_frente()))
''', '''    def avisos():
        for n in pessoas_a_frente():
            yield f"data: {n}\\n\\n"
    return Response(avisos(), mimetype="text/event-stream")
''')
open(f, "w").write(t)
FIM
