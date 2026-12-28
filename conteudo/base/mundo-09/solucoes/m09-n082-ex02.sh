cd ~/site
git fetch -q
git merge -q origin/main
sed -i '/^<<<<\|^====\|^>>>>/d; /sabado 10-13/d; s/13-10/10-13/' horario.txt
git commit -qam 'Junta o main e corrige as horas de domingo'
git push -q
pr ve 1
pr junta 1
