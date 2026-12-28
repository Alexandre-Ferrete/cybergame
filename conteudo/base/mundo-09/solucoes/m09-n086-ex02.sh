N=$(openssl rand -hex 16)
muda-senha $N
vault kv patch secret/multas/bd senha=$N
vault kv destroy -versions=1 secret/multas/bd
curl localhost:8000
