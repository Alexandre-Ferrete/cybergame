awk -F';' 'NR>1 {print $2*$3, $1}' ~/riscos.csv | sort -rn | head -3 | cut -d' ' -f2 > ~/topo.txt
