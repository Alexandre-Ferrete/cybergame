file ~/anexos/*
sha256sum ~/anexos/* | cut -d' ' -f1 | grep -f - ~/conhecidos.csv
printf 'fatura.pdf\nrecibo.pdf\nlogotipo.png\n' > ~/disfarcados.txt; echo Traca > ~/familia.txt
