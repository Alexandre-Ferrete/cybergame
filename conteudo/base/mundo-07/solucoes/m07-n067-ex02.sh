cut -d, -f2,3 ~/fluxos.csv | sort | uniq -c | sort -n | grep -v 192.0.2.123 | tail -3
grep 198.51.100.23 ~/fluxos.csv | head -5
echo 198.51.100.23 > ~/destino.txt
