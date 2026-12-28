cat >> /etc/prometheus/prometheus.yml <<'FIM'
  - job_name: montra
    static_configs:
      - targets: ['127.0.0.1:7002']
FIM
recarrega
sleep 7
