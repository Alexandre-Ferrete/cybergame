restic backup ~/catalogo --exclude cache
restic restore latest --target ~/ensaio
ls -R ~/ensaio | head
