cd ~/infra
git rm --cached terraform.tfstate terraform.tfstate.backup
echo '*.tfstate*' >> .gitignore
git add .gitignore
git commit -m 'Tira o estado do Git'
