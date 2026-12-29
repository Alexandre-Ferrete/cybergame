redis-cli -p 6380 REPLICAOF 127.0.0.1 6379
redis-cli -p 6380 CONFIG REWRITE
for i in $(seq 50); do redis-cli -p 6380 INFO replication | grep -q master_link_status:up && break; sleep 0.1; done
