sudo ss -tnp
P=$(sudo ss -tnp | grep 10.65.1.50 | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
sudo ls -l /proc/$P/cwd; tr '\0' ' ' < /proc/$P/cmdline
echo /var/tmp/.toner/fatura.py > ~/programa.txt; echo 10.65.1.50 > ~/destino.txt
