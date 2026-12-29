sed -i 's/^LIMITE = 50/LIMITE = int(os.environ.get("LIMITE", "50"))/; s/^AVISO = "Bem-vindos"/AVISO = os.environ.get("AVISO", "Bem-vindos")/; s/^from flask/import os\n\n&/' ~/api/app.py
