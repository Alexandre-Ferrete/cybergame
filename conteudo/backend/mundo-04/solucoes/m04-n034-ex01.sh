sed -i 's/^from flask/import zlib\n\n&/; s/return hash(nome) %/return zlib.crc32(nome.encode()) %/' ~/api/app.py
