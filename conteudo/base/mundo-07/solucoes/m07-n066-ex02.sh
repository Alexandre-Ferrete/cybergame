dd if=/srv/prova/pen.img of=~/copia.img bs=1M
sha256sum /srv/prova/pen.img ~/copia.img
grep -a -i -A2 cofre ~/copia.img
echo NABO-4471 > ~/codigo.txt
