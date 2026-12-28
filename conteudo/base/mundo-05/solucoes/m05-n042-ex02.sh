echo 'histogram_quantile(0.95, sum by (le) (rate(duracao_segundos_bucket[10s])))' > ~/p95.promql
consulta -f ~/p95.promql
