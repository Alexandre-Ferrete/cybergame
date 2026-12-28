awk -F, 'NR>1 {s[$2" "$3]+=$5} END {for (k in s) print s[k], k}' ~/fluxos.csv | sort -n | tail -4
echo 10.0.3.33 > ~/maquina.txt; echo 203.0.113.50 > ~/destino.txt
