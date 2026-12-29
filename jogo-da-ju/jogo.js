"use strict";
const CHAVE = "jogo-da-ju", DIAS = [1, 3, 7, 16, 35];      // de quantos em quantos dias volta uma pergunta já acertada
const palco = document.querySelector("main");
let teclas = {};

// --- o que fica guardado neste browser ---
const vazio = () => ({ pontos: 0, estrelas: {}, caixas: {} });
let dados = vazio(), guarda = true;
try { dados = { ...vazio(), ...JSON.parse(localStorage.getItem(CHAVE) || "{}") }; } catch { /* estragado ou proibido: começa do zero */ }
const guardar = () => { try { localStorage.setItem(CHAVE, JSON.stringify(dados)); } catch { guarda = false; } };
const hoje = () => { const d = new Date(); return Math.round(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5); };

// --- ajudas ---
function h(tag, atributos, ...filhos) {
  const no = document.createElement(tag);
  for (const [nome, valor] of Object.entries(atributos || {})) {
    if (nome.startsWith("on")) no.addEventListener(nome.slice(2), valor);
    else if (valor === true) no.setAttribute(nome, "");
    else if (valor !== false && valor != null) no.setAttribute(nome, valor);
  }
  no.append(...filhos.flat().filter((x) => x != null && x !== false));
  return no;
}
const baralha = (lista) => { const l = [...lista]; for (let i = l.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [l[i], l[j]] = [l[j], l[i]]; } return l; };
const mostra = (...nos) => { teclas = {}; palco.replaceChildren(...nos.flat().filter(Boolean)); scrollTo(0, 0); palco.focus({ preventScroll: true }); };
const pergunta = (id) => { const [n, k] = id.split("-").map(Number); return NIVEIS[n] && NIVEIS[n].perguntas[k]; };

function retrato({ pele, cabelo, roupa, feitio }) {
  const extra = { carrapito: `<circle cx="40" cy="12" r="9" fill="${cabelo}"/>`, longo: `<path d="M17 34q0-22 23-22t23 22v26H17z" fill="${cabelo}"/>`, curto: "", bigode: "" }[feitio];
  const frente = { bigode: `<path d="M29 45q6-5 11 0 5-5 11 0-5 5-11 1-6 4-11-1z" fill="${cabelo}"/>`, carrapito: `<g fill="none" stroke="#46182f" stroke-width="1.6"><circle cx="32" cy="36" r="6"/><circle cx="48" cy="36" r="6"/><path d="M38 36h4"/></g>` }[feitio] || "";
  const molde = document.createElement("template");
  molde.innerHTML = `<svg viewBox="0 0 80 80" aria-hidden="true"><rect width="80" height="80" fill="#ffc2d6"/>${extra}<path d="M12 80q3-22 28-22t28 22z" fill="${roupa}"/><rect x="34" y="50" width="12" height="12" fill="${pele}"/><ellipse cx="40" cy="37" rx="18" ry="20" fill="${pele}"/><path d="M21 34q0-20 19-20t19 20q-8-11-19-11t-19 11z" fill="${cabelo}"/><circle cx="32" cy="36" r="2.2" fill="#46182f"/><circle cx="48" cy="36" r="2.2" fill="#46182f"/><path d="M34 49q6 4 12 0" fill="none" stroke="#46182f" stroke-width="2" stroke-linecap="round"/>${frente}</svg>`;
  return molde.content.firstChild;
}
const fala = (quem, texto) => h("div", { class: "fala" }, retrato(PESSOAS[quem]),
  h("div", { class: "cartao" }, h("p", null, h("b", null, PESSOAS[quem].nome), h("span", { class: "leve pequeno" }, " · " + PESSOAS[quem].papel)), h("p", null, texto)));
const topicos = (nivel) => h("ul", null, nivel.manual.map((x) => h("li", null, x)));

// --- mapa ---
const devidas = () => Object.entries(dados.caixas).filter(([id, c]) => c.dia <= hoje() && pergunta(id)).map(([id]) => id);

function mapa() {
  const feitos = NIVEIS.filter((_, i) => dados.estrelas[i]).length, proximo = NIVEIS.findIndex((_, i) => !dados.estrelas[i]), rever = devidas();
  mostra(
    h("header", { class: "pilha" }, h("h1", null, "Jogo da Ju"), h("p", null, "Estás a estagiar na conservatória mais agitada do país. Cada nível é um caso de Direito da Família."),
      h("div", { class: "linha" }, h("div", { class: "barra", role: "img", "aria-label": `${feitos} de ${NIVEIS.length} níveis feitos` }, h("i", { style: `width:${100 * feitos / NIVEIS.length}%` })), h("b", null, `${feitos}/${NIVEIS.length}`), h("span", null, `${dados.pontos} pontos`))),
    rever.length ? h("section", { class: "cartao linha" }, h("div", null, h("h2", null, "Revisão do dia"), h("p", { class: "leve" }, rever.length === 1 ? "Há 1 pergunta à tua espera." : `Há ${rever.length} perguntas à tua espera.`)), h("button", { class: "forte fim", onclick: revisao }, "Rever")) : null,
    h("div", { class: "linha" }, h("button", { onclick: manual }, "Manual"), !guarda && h("span", { class: "pequeno" }, "Este browser não deixa guardar o progresso.")),
    NIVEIS.map((n, i) => [n.parte && h("h2", null, n.parte), h("button", { class: `nivel${dados.estrelas[i] ? " feito" : ""}${i === proximo ? " proximo" : ""}${n.chefe ? " chefe" : ""}`, onclick: () => abre(i) },
      h("span", { class: "num" }, String(i + 1)), h("span", null, h("b", null, n.nome), h("span", { class: "leve pequeno" }, i === proximo ? "É aqui que estás" : n.chefe ? "Chefe: tudo misturado" : `${n.perguntas.length} perguntas`)),
      dados.estrelas[i] ? h("span", { class: "estrelas", role: "img", "aria-label": `${dados.estrelas[i]} de 3 estrelas` }, "★".repeat(dados.estrelas[i]) + "☆".repeat(3 - dados.estrelas[i])) : null)]).flat(),
    h("p", { class: "leve pequeno" }, "Podes fazer os níveis por qualquer ordem. O progresso fica guardado neste browser."),
    h("button", { class: "simples", onclick: () => { if (confirm("Apagar os pontos, as estrelas e as revisões?")) { dados = vazio(); guardar(); mapa(); } } }, "Recomeçar do zero"));
}

function manual() {
  mostra(h("div", { class: "linha" }, h("h1", null, "Manual"), h("button", { class: "fim", onclick: mapa }, "Voltar")),
    NIVEIS.map((n, i) => n.manual.length ? h("details", { class: "cartao manual" }, h("summary", null, `${i + 1}. ${n.nome}`), topicos(n)) : null),
    h("section", { class: "cartao pilha manual" }, h("h2", null, "Confirma no Código"), h("p", null, "Aqui o jogo não segue os resumos à letra:"), h("ul", null, CONFIRMAR.map(([a, b]) => h("li", null, h("b", null, a + ". "), b)))));
}

// --- um nível: caso, palpite, ensino, perguntas ---
function abre(i) {
  const n = NIVEIS[i], comeca = () => serie({ titulo: n.nome, ids: n.perguntas.map((_, k) => `${i}-${k}`), nivel: i });
  const topo = h("div", { class: "linha" }, h("h1", null, n.nome), h("button", { class: "simples fim", onclick: mapa }, "Sair"));
  const ensino = h("section", { class: "cartao pilha", hidden: !n.chefe }, h("h3", null, n.chefe ? "As regras" : "O que diz a lei"), h("p", null, n.ensino), h("div", null, h("button", { class: "forte", onclick: comeca }, "Vamos a isto")));
  const palpites = n.chefe ? null : h("section", { class: "pilha" }, h("h3", null, "Qual é o teu palpite? Não conta para nada."), n.palpite.map(([texto, depois]) => h("button", { class: "opcao", onclick: (e) => {
    palpites.querySelectorAll("button").forEach((b) => { b.disabled = true; });
    e.currentTarget.setAttribute("aria-pressed", "true");
    palpites.append(h("p", { class: "cartao", role: "status" }, depois));
    ensino.hidden = false;
    ensino.querySelector("button").focus({ preventScroll: true });
    ensino.scrollIntoView({ block: "nearest", behavior: "smooth" });
  } }, texto)));
  mostra(topo, fala(n.quem, n.caso), palpites, ensino);
}

function revisao() { serie({ titulo: "Revisão do dia", ids: baralha(devidas()).slice(0, 12), nivel: null }); }

// Uma série de perguntas. As falhadas voltam no fim, até estarem certas.
function serie({ titulo, ids, nivel }) {
  const fila = [...ids], total = ids.length, falhadas = new Set();
  let feitas = 0, ganhos = 0;
  const seguinte = () => {
    if (!fila.length) return fecho({ titulo, total, falhas: falhadas.size, ganhos, nivel });
    const id = fila.shift(), e = pergunta(id), repetida = falhadas.has(id), n = NIVEIS[+id.split("-")[0]];
    const area = h("div", { class: "pilha" }), saida = h("div", { "aria-live": "polite" });
    const ajuda = nivel !== null && !n.chefe ? h("details", { class: "manual" }, h("summary", null, "Manual"), topicos(n)) : null;
    const acaba = (certo, resposta) => {
      const caixa = dados.caixas[id];
      if (!repetida) {
        const passo = certo ? Math.min(caixa ? caixa.passo + (caixa.dia <= hoje() ? 1 : 0) : 0, DIAS.length - 1) : 0;
        dados.caixas[id] = { passo, dia: certo && caixa && caixa.dia > hoje() ? caixa.dia : hoje() + DIAS[passo] };
      }
      if (certo) { feitas++; ganhos += repetida ? 4 : 10; dados.pontos += repetida ? 4 : 10; } else { falhadas.add(id); fila.push(id); }
      guardar();
      const segue = h("button", { class: "forte", onclick: seguinte }, "Continuar");
      saida.replaceChildren(h("div", { class: certo ? "resultado" : "resultado nao" }, h("b", null, certo ? ["Certo!", "Isso mesmo!", "Carimbado!"][feitas % 3] : "Ainda não. Esta volta no fim."),
        !certo && resposta ? h("p", null, "A resposta: ", h("b", null, resposta)) : null, h("p", null, e.w), e.a && h("span", { class: "artigo" }, e.a), h("div", null, segue)));
      teclas = {};
      segue.focus({ preventScroll: true });
      saida.scrollIntoView({ block: "nearest", behavior: "smooth" });
    };
    mostra(h("div", { class: "linha" }, h("b", null, titulo), h("div", { class: "barra", role: "img", "aria-label": `${feitas} de ${total} certas` }, h("i", { style: `width:${100 * feitas / total}%` })), h("button", { class: "simples", onclick: mapa }, "Sair")),
      h("section", { class: "cartao pilha" }, repetida && h("p", { class: "leve pequeno" }, "Outra vez, agora com calma."), h("h2", { class: "pergunta" }, e.p), area, saida), ajuda);
    ({ c: escolha, v: verdade, o: ordem, m: pares, n: numero })[e.t](e, area, acaba);
  };
  seguinte();
}

function fecho({ titulo, total, falhas, ganhos, nivel }) {
  const estrelas = falhas === 0 ? 3 : falhas <= total / 3 ? 2 : 1;
  if (nivel !== null) { dados.estrelas[nivel] = Math.max(estrelas, dados.estrelas[nivel] || 0); guardar(); }
  const depois = nivel !== null && NIVEIS[nivel + 1] ? nivel + 1 : null;
  mostra(h("section", { class: "cartao pilha", style: "text-align:center;justify-items:center" }, h("h1", null, nivel === null ? "Revisão feita!" : NIVEIS[nivel].chefe ? "Chefe vencido!" : "Caso resolvido!"), h("p", null, titulo),
    nivel !== null && h("p", { class: "estrelas", style: "margin:0;font-size:2.4rem", role: "img", "aria-label": `${estrelas} de 3 estrelas` }, "★".repeat(estrelas) + "☆".repeat(3 - estrelas)),
    h("p", null, `${total - falhas} de ${total} à primeira, e mais ${ganhos} pontos.`), h("p", { class: "leve" }, "Estas perguntas voltam na revisão, com dias de intervalo, para ficarem mesmo na memória."),
    h("div", { class: "linha", style: "justify-content:center" }, depois !== null && h("button", { class: "forte", onclick: () => abre(depois) }, "Próximo caso"), h("button", { onclick: mapa }, "Mapa"))));
}

// --- os tipos de pergunta ---
function opcoes(lista, certa, area, acaba) {
  const botoes = lista.map((texto, i) => h("button", { class: "opcao", onclick: () => {
    botoes.forEach((b, j) => { b.disabled = true; if (lista[j] === certa) b.classList.add("certa"); });
    if (texto !== certa) botoes[i].classList.add("errada");
    acaba(texto === certa, certa);
  } }, h("kbd", { "aria-hidden": "true" }, String(i + 1)), h("span", null, texto)));
  botoes.forEach((b, i) => { teclas[i + 1] = () => b.click(); });
  area.append(...botoes);
}
const escolha = (e, area, acaba) => opcoes(baralha(e.o), e.o[0], area, acaba);
const verdade = (e, area, acaba) => opcoes(["Verdadeiro", "Falso"], e.r ? "Verdadeiro" : "Falso", area, acaba);

function ordem(e, area, acaba) {
  let mistura = baralha(e.o);
  while (mistura.every((x, i) => x === e.o[i])) mistura = baralha(e.o);
  const posta = [], ver = h("button", { class: "forte", disabled: true, onclick: () => {
    area.querySelectorAll("button").forEach((b) => { b.disabled = true; });
    acaba(posta.every((x, i) => x === e.o[i]), e.o.join(" → "));
  } }, "Verificar");
  const botoes = mistura.map((texto) => { const lugar = h("span", { class: "tecla" }, "·"); const b = h("button", { class: "opcao", "aria-pressed": "false", onclick: () => {
    const i = posta.indexOf(texto);
    if (i < 0) posta.push(texto); else posta.splice(i, 1);
    pinta();
  } }, lugar, h("span", null, texto)); return { b, lugar, texto }; });
  const pinta = () => { botoes.forEach(({ b, lugar, texto }) => { const i = posta.indexOf(texto); lugar.textContent = i < 0 ? "·" : String(i + 1); b.setAttribute("aria-pressed", String(i >= 0)); }); ver.disabled = posta.length < e.o.length; };
  area.append(h("p", { class: "leve pequeno" }, "Carrega pela ordem certa. Carrega outra vez para tirar."), ...botoes.map((x) => x.b), h("div", null, ver));
}

function pares(e, area, acaba) {
  const liga = new Map();                                   // esquerda → direita
  let mao = null;
  const direita = baralha(e.o.map((x) => x[1]));
  const ver = h("button", { class: "forte", disabled: true, onclick: () => {
    area.querySelectorAll("button").forEach((b) => { b.disabled = true; });
    acaba(e.o.every(([a, b]) => liga.get(a) === b), e.o.map(([a, b]) => `${a}: ${b}`).join("; "));
  } }, "Verificar");
  const esq = e.o.map(([a]) => h("button", { onclick: () => { liga.delete(a); mao = a; pinta(); } }));
  const dir = direita.map((b) => h("button", { onclick: () => {
    for (const [k, v] of liga) if (v === b) liga.delete(k);
    if (mao === null) mao = e.o.map((x) => x[0]).find((a) => !liga.has(a));
    liga.set(mao, b);
    mao = null;
    pinta();
  } }));
  const pinta = () => {
    if (mao === null) mao = e.o.map((x) => x[0]).find((a) => !liga.has(a)) ?? null;
    esq.forEach((no, i) => { const a = e.o[i][0]; no.textContent = `${i + 1}. ${a}`; no.setAttribute("aria-pressed", String(mao === a)); });
    dir.forEach((no, i) => { const k = e.o.findIndex(([a]) => liga.get(a) === direita[i]); no.textContent = (k < 0 ? "" : `${k + 1}. `) + direita[i]; no.setAttribute("aria-pressed", String(k >= 0)); });
    ver.disabled = liga.size < e.o.length;
  };
  pinta();
  area.append(h("p", { class: "leve pequeno" }, "Escolhe à esquerda e depois o par à direita."), h("div", { class: "pares" }, h("div", null, esq), h("div", null, dir)), h("div", null, ver));
}

function numero(e, area, acaba) {
  const caixa = h("input", { inputmode: "numeric", autocomplete: "off", maxlength: "8", "aria-label": "Número do artigo" });
  const forma = h("form", { class: "linha", onsubmit: (ev) => {
    ev.preventDefault();
    const dado = caixa.value.replace(/\D/g, "");
    if (!dado || caixa.disabled) return;
    caixa.disabled = botao.disabled = true;
    acaba(dado === e.r, `artigo ${e.r}º`);
  } }, h("b", null, "Artigo"), caixa);
  const botao = h("button", { class: "forte" }, "Verificar");
  forma.append(botao);
  area.append(forma);
  caixa.focus({ preventScroll: true });
}

addEventListener("keydown", (ev) => { if (ev.target.tagName !== "INPUT" && !ev.ctrlKey && !ev.altKey && !ev.metaKey && teclas[ev.key]) { ev.preventDefault(); teclas[ev.key](); } });
mapa();
