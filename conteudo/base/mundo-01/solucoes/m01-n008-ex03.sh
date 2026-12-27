sed -i 's/^cd \$1$/if [ ! -d "$1" ]; then echo "Pasta invalida: $1" >\&2; exit 1; fi\ncd "$1" || exit 1/' ~/limpar.sh
cat ~/limpar.sh
