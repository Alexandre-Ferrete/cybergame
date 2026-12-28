consulta 'sum by (job, destino, resultado) (rate(chamadas_total[10s]))'
consulta 'histogram_quantile(0.95, sum by (le, job) (rate(duracao_segundos_bucket[10s])))'
echo stock > ~/origem.txt
