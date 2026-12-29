redis-cli SET aviso "Hoje há bolo" EX 3600
redis-cli INCRBY bilhetes:hoje 5
redis-cli DEL teste:1 teste:2
