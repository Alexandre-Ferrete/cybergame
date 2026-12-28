for i in $(restic snapshots --json | jq -r '.[].short_id'); do restic restore $i --target /tmp/$i >/dev/null; echo $i; sqlite3 /tmp/$i/home/ops/loja.db 'SELECT count(*), min(id), max(id) FROM requisicoes'; done
B=$(restic snapshots --json | jq -r '.[1].short_id')
sqlite3 ~/loja.db "ATTACH '/tmp/$B/home/ops/loja.db' AS copia; INSERT OR IGNORE INTO requisicoes SELECT * FROM copia.requisicoes;"
