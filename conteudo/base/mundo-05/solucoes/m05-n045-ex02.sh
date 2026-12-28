sed -i 's|/\*.yaml|/*.yml|' /etc/prometheus/prometheus.yml
sed -i 's/codigo="5.."/codigo=~"5.."/' /etc/prometheus/regras/loja.yml
recarrega
sleep 14
