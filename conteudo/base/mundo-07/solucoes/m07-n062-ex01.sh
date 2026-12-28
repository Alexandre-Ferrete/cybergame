grep ,catalogod, ~/inventario.csv | sort -t, -k3 -V
grep ,catalogod,2.4. ~/inventario.csv | while IFS=, read m p v; do dpkg --compare-versions $v le 2.4.12 && echo $m; done > ~/afetadas.txt
