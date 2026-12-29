cd ~/site
git merge --no-edit "$(git reflog --format='%h %gs' | grep 'Junta a rede' | cut -d' ' -f1)"
