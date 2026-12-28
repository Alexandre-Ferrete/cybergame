cd ~/site
C=$(git log --format=%H -S'quinta 14-18' -- horario.txt | tail -1)
git switch -q -c quinta
git revert --no-edit $C
git push -q -u origin quinta
pr abre quinta
pr junta 1
