# Funções que os testes dos objetivos podem usar (docs/laboratorio.md). Correm como root e não mudam nada.

# css_bem_escrito FICHEIRO: falha no primeiro sinal em falta numa folha de estilos com uma propriedade por linha.
css_bem_escrito() {
  local n
  n=$(awk '
    { l = $0; gsub(/\/\*[^*]*\*\//, "", l); sub(/[ \t]+$/, "", l) }
    l ~ /^[ \t]*$/ { next }
    aberta && falta && l !~ /^[ \t]*[}]/ { print falta " o sinal ; no fim"; visto = 1; exit }
    { falta = 0 }
    !aberta && l ~ /^[ \t]*</ { print NR "! no CSS, o nome escreve-se sem os sinais < e >: só a letra."; visto = 1; exit }
    so && l !~ /^[ \t]*[{]/ { print so " a chaveta { depois do nome"; visto = 1; exit }
    { so = 0 }
    l ~ /[{].*[}]/ { next }
    l ~ /[{]$/ { if (aberta && l !~ /^[ \t]*[a-z-]+:/) { print NR - 1 " a chaveta } que fecha a regra de cima"; visto = 1; exit } if (l !~ /^[ \t]*@/) aberta = 1; next }
    l ~ /^[ \t]*[}]/ { aberta = 0; next }
    aberta && l !~ /:/ { print NR " o sinal : entre o nome e o valor"; visto = 1; exit }
    aberta && l ~ /color: *([0-9a-fA-F][0-9a-fA-F][0-9a-fA-F])([0-9a-fA-F][0-9a-fA-F][0-9a-fA-F]);?$/ && l ~ /[0-9]/ { print NR " o sinal # antes da cor"; visto = 1; exit }
    aberta && l !~ /;$/ { falta = NR; next }
    !aberta && l ~ /^[ \t]*[a-z-]+ *:(.*;$|[ \t])/ { print NR "! essa linha está fora das chavetas da regra."; visto = 1; exit }
    !aberta && l !~ /^[ \t]*@/ && l !~ /,$/ { so = NR }          # a chaveta pode vir sozinha na linha a seguir
    END { if (so && !visto) print so " a chaveta { depois do nome"; else if (aberta && !visto) print NR " a chaveta } que fecha a última regra" }
  ' "/home/ops/site/$1")
  case "$n" in
    "") ;;
    *!*) echo "nota: Em ${1##*/}, linha ${n%%!*}:${n#*!}"; return 1;;
    *) echo "nota: Em ${1##*/}, na linha ${n%% *}, falta ${n#* }."; return 1;;
  esac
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

# pagina_js [CAMINHO] <<'JS': como pagina, e com `noutra(antes, muda)`, que abre a página outra vez, dentro desta, e devolve a janela dela.
# `antes` é JavaScript que corre primeiro (para trocar o fetch, por exemplo); `muda` recebe o código de app.js e devolve outro. Os erros ficam em __erros.
pagina_js() {
  { cat <<'NOUTRA'
const noutra = async (antes = "", muda = null) => {
  let html = await (await fetch(location.pathname)).text();
  if (muda) { const codigo = muda(await (await fetch("app.js")).text()); html = html.replace(/src="app\.js"/, `src="${URL.createObjectURL(new Blob([codigo], { type: "text/javascript" }))}"`); }
  const espia = `window.__erros = []; addEventListener("error", (e) => { if (e instanceof ErrorEvent) __erros.push(e.filename.split("/").pop() + ":" + e.lineno); });
    addEventListener("unhandledrejection", (e) => __erros.push((/([^/(\\s]+\\.js:\\d+)/.exec(e.reason?.stack || "") || [])[1] || "app.js:0"));
    for (const [onde, nome] of [[window, "fetch"], [Response.prototype, "json"]]) { const real = onde[nome]; onde[nome] = async function (...a) { try { return await real.apply(this, a); } catch (e) { throw new e.constructor(e.message); } }; }`;
  const quadro = document.createElement("iframe");
  quadro.style.cssText = "position:fixed;inset:0;width:1000px;height:800px;border:0;background:#fff;z-index:9999";
  quadro.srcdoc = html.replace(/^\s*(<!doctype[^>]*>)?/i, (d) => d + "<script>" + espia + antes + "</" + "script>");
  document.documentElement.append(quadro);
  await new Promise((feito) => { quadro.onload = feito; });
  await pausa(80);
  return quadro.contentWindow;
};
NOUTRA
  cat; } | pagina "$@"
}

# js_sem_erros [SELETOR]: falha se app.js der erro ao abrir a página, ou ao carregar em cada um dos SELETOR, e diz a linha.
js_sem_erros() {
  local onde
  onde=$(pagina_js 2>&1 <<JS
const w = await noutra();
if ("$1") for (const el of [...w.document.querySelectorAll("$1")]) if (el.isConnected) await clica(el);
await pausa(150); ve(!w.__erros.length, "ERRO " + w.__erros[0] + " FIM");
JS
  ) && return 0
  onde=$(sed -n 's/.*ERRO \(.*\) FIM.*/\1/p' <<< "$onde" | head -1)
  [ -f /home/ops/site/app.ts ] && onde=${onde/app.js/app.ts}       # as linhas são as mesmas, a não ser que haja enum (lab_tipos.js)
  [ -n "$onde" ] && echo "nota: O programa dá erro${onde:+ na linha ${onde##*:} de ${onde%%:*}}. A consola, por baixo da página, explica-o. Se não a vires, usa a página: há erros que só aparecem ao carregar num botão." | sed 's/ na linha 0 de [^ ]*//'
  return 1
}

# falta_codigo FICHEIRO TEXTO: se o texto não estiver lá, sem olhar a espaços nem ao tipo de aspas, dá a nota e sai com 1.
falta_codigo() {
  local todo procura
  todo=$(tr -d ' \t\r\n;' < "/home/ops/site/$1" | tr "'" '"'); procura=$(tr -d ' ;' <<< "$2")
  case "$todo" in *"$procura"*) return 0;; esac
  case "${todo,,}" in *"${procura,,}"*) echo "nota: Compara as maiúsculas e as minúsculas: $2"; return 1;; esac
  echo "nota: Em $1 ainda não está: $2"; return 1
}

# tipos_certos [exclamacao] [as]: falha se app.ts tiver erros de tipos ou os calar com any, e diz a linha. Com o nome de um atalho, também não o aceita.
# tipos_com [atalhos] <<'TS': o mesmo, com esse TypeScript a seguir, numa cópia: usa as funções do jogador, e // @ts-expect-error por cima do que elas têm de recusar.
tipos_com() { /opt/vscode/node --no-warnings /usr/local/lib/tipos.js confere "$@"; }
tipos_certos() { tipos_com "$@" < /dev/null; }
