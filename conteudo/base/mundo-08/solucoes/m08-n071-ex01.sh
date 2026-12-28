cat > ~/toner.yar <<'FIM'
rule toner {
  strings:
    $script = "#!/bin/"
    $versao = /versao='toner\/[0-9]+\.[0-9]+'/
  condition:
    $script at 0 and $versao
}
FIM
yara -r ~/toner.yar ~/amostras; yara -r ~/toner.yar ~/limpos
