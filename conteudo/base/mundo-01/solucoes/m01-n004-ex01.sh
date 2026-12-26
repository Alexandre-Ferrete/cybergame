cut -d';' -f2 emprestimos.csv | sort | uniq -c | sort -nr | head -n 3
cut -d';' -f2 emprestimos.csv | sort | uniq -c | sort -nr | head -n 1 | sed 's/^ *[0-9]* //' > ~/leitor.txt
