cat > /etc/consul.d/catalogo.json <<'FIM'
{"services": [
  {"id": "catalogo-1", "name": "catalogo", "port": 8001, "check": {"http": "http://127.0.0.1:8001/saude", "interval": "1s"}},
  {"id": "catalogo-2", "name": "catalogo", "port": 8002, "check": {"http": "http://127.0.0.1:8002/saude", "interval": "1s"}}
]}
FIM
consul validate /etc/consul.d
consul reload
sleep 3
dig +short @127.0.0.1 -p 8600 catalogo.service.consul SRV
