cat > ~/regra.json <<'FIM'
{"Rules": [{"ID": "logs", "Status": "Enabled", "Filter": {"Prefix": "logs/"},
  "Transitions": [{"Days": 30, "StorageClass": "GLACIER"}], "Expiration": {"Days": 365}}]}
FIM
aws s3api put-bucket-lifecycle-configuration --bucket registos-nabos --lifecycle-configuration file://$HOME/regra.json
