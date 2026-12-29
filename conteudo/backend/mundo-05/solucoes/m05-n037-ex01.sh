cd ~/site
git merge precos
printf 'titulo: Otelo\nhora: 21h30\npreco: 14\nsala: Cave\n' > peca.txt
git add peca.txt
git commit -m "Junta os preços novos"
