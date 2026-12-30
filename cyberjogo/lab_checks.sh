# Funções que os testes dos objetivos podem usar (docs/laboratorio.md). Correm como root e não mudam nada.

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
