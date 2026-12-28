python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'funcao/funcao.py'
t = p.read_text()
i = t.index('def handler')
p.write_text(t[:i] + '''def handler(event, context):
    s3.put_object(Bucket=BALDE, Key=f"registos/{event['id']}.csv", Body=event['livro'].encode())
    return "registado"
''')
FIM
invoca ~/a.json ~/a.json
