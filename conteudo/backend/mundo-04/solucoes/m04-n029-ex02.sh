redis-cli CONFIG SET maxmemory-policy volatile-lru
redis-cli CONFIG REWRITE
