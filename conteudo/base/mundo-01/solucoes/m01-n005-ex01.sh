grep FALHOU /var/log/biblioteca/entradas.log | cut -d' ' -f2 | sort | uniq -c | sort -nr | head -n 3
echo 203.0.113.45 > ~/suspeito.txt
grep 'ip=203.0.113.45 ' /var/log/biblioteca/entradas.log > ~/provas.txt
