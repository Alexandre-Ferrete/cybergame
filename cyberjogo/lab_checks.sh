# Funções que os testes dos objetivos podem usar (docs/laboratorio.md). Correm como root e não mudam nada.

# css_bem_escrito FICHEIRO: falha no primeiro sinal em falta numa folha de estilos com uma propriedade por linha.
css_bem_escrito() {
  local n
  n=$(awk '
    { l = $0; gsub(/\/\*[^*]*\*\//, "", l); sub(/[ \t]+$/, "", l) }
    l ~ /^[ \t]*$/ { next }
    aberta && falta && l !~ /^[ \t]*[}]/ { print falta " o sinal ; no fim"; exit }
    { falta = 0 }
    l ~ /[{].*[}]/ { next }
    l ~ /[{]$/ { if (aberta && l !~ /^[ \t]*[a-z-]+:/) { print NR - 1 " a chaveta } que fecha a regra de cima"; exit } if (l !~ /^[ \t]*@/) aberta = 1; next }
    l ~ /^[ \t]*[}]/ { aberta = 0; next }
    aberta && l !~ /:/ { print NR " o sinal : entre o nome e o valor"; exit }
    aberta && l ~ /color: *([0-9a-fA-F][0-9a-fA-F][0-9a-fA-F])([0-9a-fA-F][0-9a-fA-F][0-9a-fA-F]);?$/ && l ~ /[0-9]/ { print NR " o sinal # antes da cor"; exit }
    aberta && l !~ /;$/ { falta = NR }
  ' "/home/ops/site/$1")
  [ -z "$n" ] || { echo "nota: Em ${1##*/}, na linha ${n%% *}, falta ${n#* }."; return 1; }
}

# html_bem_escrito FICHEIRO: falha se houver etiquetas mal escritas, e diz a primeira, por palavras simples.
html_bem_escrito() {
  local f="/home/ops/site/$1" n found
  [ -f "$f" ] || return 1
  found=$(valida "$f" | grep '^linha')
  grep -qi '<html' "$f" || found=$(grep -v DOCTYPE <<< "$found")      # os primeiros exercícios são só um pedaço de página
  [ -n "$found" ] || return 0
  # Uma aspa ou um > a menos baralha tudo o que vem a seguir: procura-se primeiro.
  n=$(awk -F'"' '/</ && NF % 2 == 0 { print NR; exit }' "$f")
  [ -z "$n" ] || { echo "nota: Na linha $n falta uma aspa."; return 1; }
  n=$(grep -nE '</?[a-zA-Z][^<>]*(<|$)' "$f" | head -1 | cut -d: -f1)
  [ -z "$n" ] || { echo "nota: Na linha $n há uma etiqueta sem o sinal > no fim."; return 1; }
  n=$(grep -nE '<(p|li|h[1-6]|a|label|em|strong|title)>[^<]*<\1>' "$f" | head -1 | cut -d: -f1)
  [ -z "$n" ] || { echo "nota: Na linha $n, a etiqueta do fim não tem barra."; return 1; }
  # Quando sobra <html>, <head> ou <body>, o erro está noutro sítio: antes nada do que uma pista errada.
  grep -vE '<(html|head|body)> ficou por fechar' <<< "$found" | head -1 | sed -E \
    -e 's/^linha ([0-9]+): <([a-z0-9]+)> ficou por fechar.*/nota: Na linha \1, falta fechar: <\/\2>/' \
    -e 's/^linha ([0-9]+): <\/([a-z0-9]+)> fecha.*/nota: Na linha \1, <\/\2> fecha uma etiqueta que não foi aberta./'
  return 1
}
