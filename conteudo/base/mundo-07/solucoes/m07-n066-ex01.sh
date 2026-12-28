mkdir -p ~/prova; cd ~/prova
ps auxww > processos.txt; sudo ss -tunap > ligacoes.txt
sudo cp /proc/$(pgrep -x atualizador)/exe programa
sudo sha256sum programa processos.txt ligacoes.txt > lista.txt
