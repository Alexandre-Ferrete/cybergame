cd ~/site
git switch -q -c donos
mkdir -p .github
printf '* @leonor\n*.md @rosa\n/pagamentos/ @carla @leonor\n/.github/CODEOWNERS @leonor\n' > .github/CODEOWNERS
git add .github
git commit -qm 'Quem revê o quê'
git push -q -u origin donos
pr abre donos
pr junta 1
