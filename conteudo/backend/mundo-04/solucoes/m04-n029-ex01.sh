redis-cli CONFIG SET appendonly yes
sleep 1
redis-cli CONFIG REWRITE
