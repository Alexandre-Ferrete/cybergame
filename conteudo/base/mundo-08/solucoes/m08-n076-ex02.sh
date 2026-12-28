awk -F';' 'NR==FNR {p[$1]=$2; next} FNR>1 {print p[$3]*$4/100, $2, $1, $3}' ~/perdas.csv ~/medidas.csv | sort -rn
printf 'segundo-fator\ncopias-fora\ndisco-cifrado\n' > ~/compra.txt
