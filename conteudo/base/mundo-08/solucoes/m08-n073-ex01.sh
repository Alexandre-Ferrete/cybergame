python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'isco.py'
p.write_text(p.read_text().replace('''client_address[0]
''', '''client_address[0]
        with open("visitas.jsonl", "a") as f:
            f.write(json.dumps({"hora": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ip": endereco}) + "\\n")
'''))
FIM
reinicia-isco
