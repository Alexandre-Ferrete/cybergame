cd ~/site
git revert --no-edit "$(git log --format=%h --grep='^Alterações$')"
