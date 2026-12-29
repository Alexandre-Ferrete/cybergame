redis-cli --scan --pattern 'cache:*' | while read chave; do redis-cli EXPIRE "$chave" 3600 > /dev/null; done
