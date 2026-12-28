sed -i 's|expr: .*|expr: node_filesystem_avail_bytes{mountpoint!~"/snap.*"} / node_filesystem_size_bytes < 0.10|' ~/alertas.yml
promtool check rules ~/alertas.yml
