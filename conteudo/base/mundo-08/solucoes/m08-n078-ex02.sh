awk -F, -v OFS=, 'NR==1 || $4 >= "2023-06-01" || $6 > 0 {print $1, $2, $4, $6}' ~/leitores.csv > ~/leitores-novo.csv
