sed -i 's/  width: 500px;/  max-width: 500px;/' ~/site/estilo.css
printf '\nimg {\n  max-width: 100%%;\n  height: auto;\n}\n' >> ~/site/estilo.css
