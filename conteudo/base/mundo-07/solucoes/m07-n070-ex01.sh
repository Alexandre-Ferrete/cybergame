cut -d, -f2,3 ~/fontes/fluxos.csv | sort | uniq -c | sort -n | tail -5
grep 203.0.113.80 ~/fontes/fluxos.csv | cut -d, -f2 | sort -u > ~/infetadas.txt
grep -m1 203.0.113.80 ~/fontes/fluxos.csv | cut -d, -f2 > ~/primeira.txt
jq -r 'select(.conta != "informatica")' ~/fontes/entradas.jsonl
