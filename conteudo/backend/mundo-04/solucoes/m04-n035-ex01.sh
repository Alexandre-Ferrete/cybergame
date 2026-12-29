redis-cli -p 6380 REPLICAOF NO ONE
redis-cli -p 6380 CONFIG REWRITE
sed -i 's/^PORTA = 6379/PORTA = 6380/' ~/api/db.py
echo 'replicaof 127.0.0.1 6380' >> ~/velho.conf
redis-server ~/velho.conf
for i in $(seq 50); do redis-cli INFO replication 2>/dev/null | grep -q master_link_status:up && break; sleep 0.1; done
sleep 2
