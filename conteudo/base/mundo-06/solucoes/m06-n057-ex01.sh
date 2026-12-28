sed -i 's/^import boto3/import boto3\nfrom urllib.parse import unquote_plus/; s/nome = registo\(.*\)$/nome = unquote_plus(registo\1)/' ~/funcao/funcao.py
invoca ~/estranha.json
