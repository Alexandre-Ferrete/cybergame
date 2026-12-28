cd ~/site
git switch -q -c agosto
sed -i 's/sexta 10-20/sexta 10-18/' horario.txt
git commit -qam 'Sexta fecha às 18 em agosto'
git push -q -u origin agosto
pr abre agosto
pr junta 1
