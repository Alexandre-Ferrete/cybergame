rasto ~/rastos.jsonl eac89998
grep -h eac89998 ~/registos/impressora.log
jq -r 'select((.rasto | startswith("eac89998")) and .destino) | .destino' ~/registos/impressora.log > ~/ip.txt
