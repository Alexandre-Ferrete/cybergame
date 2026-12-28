sudo passwd -l visita
sudo chmod 750 /home/rosa
sudo chmod 755 /opt/multas/calcula.sh
sudo sed -i 's/^dias.*/dias = 180/' /etc/registos.conf
echo 'Banner /etc/issue.net' | sudo tee -a /etc/ssh/sshd_config >/dev/null
cat > ~/excecoes.toml <<'FIM'
[[excecao]]
controlo = 6
motivo = "O scanner da sala de leitura so fala FTP"
dono = "leonor"
ate = 2026-09-30
FIM
sudo auditoria
