printf 'path "secret/data/multas/bd" {\n  capabilities = ["read"]\n}\n' > ~/multas.hcl
vault policy write multas ~/multas.hcl
vault token create -policy=multas -ttl=8h -field=token > ~/multas.token
VAULT_TOKEN=$(cat ~/multas.token) vault kv get secret/multas/bd
