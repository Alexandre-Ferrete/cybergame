cat > ~/copia.sh <<'FIM'
#!/bin/bash
set -e
restic backup --quiet --host biblioteca ~/catalogo
restic forget --quiet --keep-daily 7 --prune
echo "Copia feita."
FIM
~/copia.sh; restic snapshots | tail -9
