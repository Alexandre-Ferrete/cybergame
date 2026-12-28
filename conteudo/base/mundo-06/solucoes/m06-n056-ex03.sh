awk -F, 'NR>1 {print $4-$3, $1, $2}' ~/fatura.csv | sort -rn | head -3
echo nat-feira > ~/subiu.txt
