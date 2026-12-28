cd /etc/consul.d
sed -i 's/8021/8012/; s#"tcp": "127.0.0.1:8013"#"http": "http://127.0.0.1:8013/saude"#' multas.json
consul validate /etc/consul.d
consul reload
sleep 3
dig +short @127.0.0.1 -p 8600 multas.service.consul SRV
