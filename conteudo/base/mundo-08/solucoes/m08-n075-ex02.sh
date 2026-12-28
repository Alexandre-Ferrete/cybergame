cat > ~/cera.yar <<'FIM'
rule cera {
  strings:
    $s = "#!"
    $a = /agente = 'cera\/[0-9.]+'/
  condition:
    $s at 0 and $a
}
FIM
yara -r ~/cera.yar /srv/postos | grep -o 'posto-[0-9]*' | sort -u > ~/infetados.txt
