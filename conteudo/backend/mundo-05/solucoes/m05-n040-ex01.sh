cd ~/site
git bisect start
git bisect bad
git bisect good v1
git bisect run ./confirma.sh
git rev-parse refs/bisect/bad > ~/culpado.txt
git bisect reset
