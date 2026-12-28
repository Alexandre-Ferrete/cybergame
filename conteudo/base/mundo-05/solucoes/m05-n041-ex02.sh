curl -i http://127.0.0.1:7003/metrics
sed -i 's/7030/7003/; s|  - job_name: impressora|&\n    metrics_path: /estado/metricas|' /etc/prometheus/prometheus.yml
recarrega
sleep 7
