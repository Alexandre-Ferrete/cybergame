"use strict";
/* Menu, personagem e livro. Usa h, bar e drawScene de scenes.js.
   Todo o texto entra com textContent (nunca innerHTML). */

const TOKEN = document.querySelector('meta[name="jogo-token"]').content;
const $ = (id) => document.getElementById(id);
const main = $("main"), dialog = $("dialog"), toastBox = $("toast");
const SKILLS = { recordar: "Recordar", compreender: "Compreender", aplicar: "Aplicar", analisar: "Analisar" };
const MODES = { ler: "leste", escrever: "escreveste", usar: "usaste" };

const PARTS = {
  sexo: ["Sexo", { feminino: "feminino", masculino: "masculino", neutro: "prefiro não dizer" }],
  tamanho: ["Tamanho", { pequeno: "pequeno", medio: "médio", grande: "grande" }],
  pele: ["Tom de pele", { clara: "claro", media: "médio", morena: "moreno", castanha: "castanho", escura: "escuro" }],
  cara: ["Expressão", { sorridente: "sorridente", riso: "a rir", piscar: "a piscar o olho", seria: "séria", surpreendida: "surpreendida" }],
  olhos: ["Olhos", { pretos: "pretos", castanhos: "castanhos", verdes: "verdes", azuis: "azuis" }],
  barba: ["Barba", { sem: "sem barba", cheia: "cheia", bigode: "bigode", pera: "pera" }],
  cabelo: ["Penteado", { normal: "normal", liso: "liso comprido", encaracolado: "encaracolado", encaracolado_comprido: "encaracolado comprido", rabo: "rabo de cavalo", carrapito: "carrapito", trancas: "tranças", crista: "crista", rapado: "rapado", calvo: "calvo", careca: "careca" }],
  cor: ["Cor do cabelo", { castanho: "castanho", preto: "preto", loiro: "loiro", ruivo: "ruivo", grisalho: "grisalho", rosa: "rosa", azul: "azul", verde: "verde", roxo: "roxo" }],
  cabeca: ["Na cabeça", { auscultadores: "auscultadores", bone: "boné", gorro: "gorro", lenco: "lenço", nada: "nada" }],
  oculos: ["Óculos", { sem: "sem óculos", quadrados: "quadrados", redondos: "redondos", escuros: "escuros" }],
  roupa: ["Roupa", { casaco: "casaco", capuz: "camisola com capuz", camisa: "camisa e gravata", tshirt: "t-shirt", vestido: "vestido" }],
  cor_roupa: ["Cor da roupa", { cinzento: "cinzento", branco: "branco", azul: "azul", verde: "verde", vermelho: "vermelho", roxo: "roxo", amarelo: "amarelo", rosa: "rosa" }],
  calcas: ["Calças", { azul: "azuis", preto: "pretas", bege: "beges", verde: "verdes", bordeaux: "bordeaux" }],
};
const GROUPS = { Corpo: ["sexo", "tamanho", "pele"], Cara: ["cara", "olhos", "barba", "oculos"],
  Cabelo: ["cabelo", "cor", "cabeca"], Roupa: ["roupa", "cor_roupa", "calcas"] };
const COLOURS = ["pele", "olhos", "cor", "cor_roupa", "calcas"];     // mostram uma amostra
const SIZES = { pequeno: 0.82, medio: 1, grande: 1.14 };

/** O aspeto guardado: vem na página, pela ordem de PARTS (a mesma de web/look.py). */
const kept = document.querySelector('meta[name="jogo-personagem"]').content.split(" ");
const player = document.querySelector('meta[name="jogo-jogador"]').content;
let look = Object.fromEntries(Object.keys(PARTS).map((part, i) => [part, kept[i]]));

let areas = null;       // última resposta do servidor
let keys = {};
let busy = false;
let over = false;       // o servidor já foi desligado
let toastTimer = 0;

function toast(message) {
  toastBox.textContent = message;
  toastBox.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastBox.classList.remove("show"), 7000);
}

async function call(path, body) {
  const options = { headers: { "X-Cyberjogo-Token": TOKEN }, cache: "no-store" };
  if (body) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try { response = await fetch("/api/" + path, options); }
  catch { throw new Error("O jogo não responde. Confirma no terminal que o programa ainda está a correr."); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Algo correu mal. Recarrega a página.");
  return data;
}

/** Corre uma ação de cada vez e mostra o erro, se houver. */
async function run(action) {
  if (busy) return;
  busy = true;
  try { await action(); }
  catch (error) { toast(error.message); }
  finally { busy = false; }
}

function show(className, ...children) {
  main.className = className;
  main.replaceChildren(...children.flat().filter(Boolean));
  window.scrollTo(0, 0);
  (main.querySelector("[data-focus]") || main).focus({ preventScroll: true });
}

const goto = (hash) => { location.hash = hash; };

function figure(list, worn = look) {
  const svg = $("figure").content.firstElementChild.cloneNode(true);
  for (const gear of svg.querySelectorAll("[data-gear]")) {
    const area = (list || []).find((item) => item.id === gear.dataset.gear);
    const path = gear.dataset.gear === "base" ? sharedPath(list || []) : area && area.sheet && ownPath(area);
    gear.setAttribute("class", area && area.soon ? "soon"
      : !path || path.done === 0 ? "" : path.done < path.total ? "lit" : "lit full");
  }
  const chosen = (rules) => rules.split(" ").some((rule) => worn[rule.split(":")[0]] === rule.split(":")[1]);
  for (const piece of svg.querySelectorAll("[data-only], [data-not]")) {
    const { only, not } = piece.dataset;
    if ((only && !chosen(only)) || (not && chosen(not))) piece.remove();
  }
  svg.classList.add(...COLOURS.map((part) => `${part}-${worn[part]}`));
  const size = SIZES[worn.tamanho];      // cresce a partir dos pés
  svg.querySelector("[data-body]").setAttribute("transform", `translate(${130 * (1 - size)} ${322 * (1 - size)}) scale(${size})`);
  return svg;
}

const sum = (chapters) => ({ done: chapters.reduce((n, one) => n + one.done, 0), total: chapters.reduce((n, one) => n + one.total, 0) });
/** O equipamento de uma área acende com os capítulos dela; o terminal ao peito, com os comuns. */
const ownPath = (area) => sum(area.chapters.filter((chapter) => !chapter.shared));
const sharedPath = (list) => sum([...new Map(list.flatMap((area) => area.chapters.filter((chapter) => chapter.shared))
  .map((chapter) => [chapter.key, chapter])).values()]);

// --- menu ------------------------------------------------------------------------

function drawMenu() {
  keys = { Enter: () => goto("personagem") };
  show("menu", h("div", { class: "stack enter" }, figure(areas),
    h("h1", null, "Início de turno"), h("p", { class: "muted" }, player),
    h("button", { class: "primary", "data-focus": "", onclick: keys.Enter }, "Iniciar"),
    h("button", { onclick: () => goto("personagens") }, "Personagens"),
    h("button", { onclick: askQuit }, "Sair")));
}

let closeDialog = () => { dialog.hidden = true; };

/** Pergunta antes de fazer. Com `field`, a ação recebe o que lá estiver escrito. */
function ask(title, text, yes, action, no = "Cancelar", field = null) {
  const back = document.activeElement;
  const close = closeDialog = () => { dialog.hidden = true; if (back) back.focus(); };
  const go = () => run(() => action(field && field.value));
  const cancel = h("button", { onclick: close }, no);
  if (field) field.addEventListener("keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); go(); } });
  dialog.replaceChildren(h("div", { class: "card stack", "aria-label": title },
    h("h2", null, title), text && h("p", null, text), field,
    h("div", { class: "row" }, h("button", { class: "primary", onclick: go }, yes), cancel)));
  dialog.hidden = false;
  (field || cancel).focus();
}

const askQuit = () => ask("Sair do jogo?", "O progresso já está guardado.", "Sair", quit, "Ficar");

async function quit() {
  await call("quit", {});
  over = true;
  dialog.hidden = true;
  keys = {};
  show("menu", h("div", { class: "stack" }, h("h1", null, "Fim de turno"),
    h("p", null, "O jogo foi desligado. Já podes fechar este separador.")));
}

// --- personagem ---------------------------------------------------------------------

/** O mapa do roadmap: quanto já é teu e quanto o jogo ensina. */
function roadmapLine(area) {
  const map = area.roadmap;
  if (!map) return null;
  return attribute("Roadmap", map.learned / map.total, `${percent(map.learned, map.total)} aprendido`);
}

const percent = (part, total) => (part && part / total < 0.01 ? "menos de 1%" : `${Math.floor(100 * part / total)}%`);
const STATES = { praticado: "good", aprendido: "seen", falado: "", "por ver": "", "em falta": "missing" };

function drawRoadmap(areaId) {
  const area = areas.find((item) => item.id === areaId);
  if (!area || !area.roadmap) return goto("personagem");
  const map = area.roadmap;
  keys = { Escape: () => goto("personagem") };
  show("character", h("div", { class: "row spread" }, h("h1", null, "Roadmap de " + area.name),
    h("button", { class: "quiet", "data-focus": "", onclick: keys.Escape }, "Personagem ", h("kbd", null, "Esc"))),
    h("div", { class: "card stack attributes" },
      attribute("Aprendido", map.learned / map.total, `${map.learned} de ${map.total} tópicos`),
      attribute("Praticado", map.practised / map.total, `${map.practised} de ${map.total}`),
      attribute("Já existe no jogo", map.taught / map.total, `${map.taught} de ${map.total}`),
      h("ul", { class: "chips legend" }, Object.entries(STATES).map(([name, tone]) =>
        h("li", { class: tone }, name === "em falta" ? "ainda não está no jogo" : name)))),
    map.sections.map((section) => h("section", { class: "stack" }, h("h3", null, section.name),
      h("ul", { class: "chips" }, section.topics.map((topic) =>
        h("li", { class: STATES[topic.state], title: topic.state }, topic.name))))));
}

function attribute(name, value, text) {
  return h("div", { class: "attribute" }, h("b", null, name),
    h("span", { class: value === null ? "muted" : "" }, value === null ? "ainda sem dados" : text),
    bar(value === null ? 0 : value));
}

function details(sheet) {
  if (!sheet.tools.list.length && !sheet.reasoning.length) return null;
  return h("details", null, h("summary", null, "Pormenores"), h("div", { class: "stack" },
    sheet.tools.list.length > 0 && h("div", null, h("h3", null, "Ferramentas"),
      h("ul", { class: "chips" }, sheet.tools.list.map((tool) => h("li", null, h("code", null, tool.name), " ",
        h("span", { class: "muted" }, MODES[tool.mode] + (tool.declared ? ", dito por ti" : "")))))),
    sheet.reasoning.length > 0 && h("div", null, h("h3", null, "Certas à primeira"),
      h("ul", { class: "chips" }, sheet.reasoning.map((row) =>
        h("li", null, `${SKILLS[row.skill]}: ${row.right} de ${row.answered}`)))),
    h("p", { class: "muted small" }, "Um tema fica consolidado quando voltas a acertar passados 7 dias.")));
}

/** Os capítulos do percurso. Um comum aparece igual em todas as áreas que o pedem. */
function chapterChips(area) {
  return area.chapters.length > 0 && h("ul", { class: "chips" }, area.chapters.map((chapter) =>
    h("li", { class: chapter.state === "done" ? "good" : chapter.state === "skipped" ? "missing" : chapter.done ? "seen" : "",
      title: chapter.shared ? "Capítulo comum: faz-se uma vez e conta em todas as áreas" : "Capítulo desta área" },
    chapter.name, h("span", { class: "muted" }, chapter.state === "done" ? " ✓" : chapter.state === "skipped" ? " saltado"
      : ` ${chapter.done}/${chapter.total}`))));
}

function areaCard(area, first) {
  if (area.soon) {
    return h("section", { class: "card stack soon" }, h("h2", null, area.name), h("p", { class: "muted" }, "Em breve"),
      area.chapters.length > 0 && h("p", { class: "muted small" }, "O que já podes adiantar noutra área:"), chapterChips(area));
  }
  const s = area.sheet;
  const solid = s.knowledge.solid ? ` · ${s.knowledge.solid} consolidados` : "";
  const right = s.reasoning.reduce((sum, row) => sum + row.right, 0);
  const answered = s.reasoning.reduce((sum, row) => sum + row.answered, 0);
  const play = h("a", { class: "button primary", href: "/jogo/" + area.id },
    !s.next ? "Abrir" : `${s.next.resume ? "Retomar" : "Jogar"}: ${s.next.title}`);
  if (first) play.setAttribute("data-focus", "");
  return h("section", { class: "card stack area" },
    h("div", { class: "row spread" }, h("h2", null, area.name),
      h("span", { class: "muted small" }, `${jobTitle(s.rank, look.sexo)} · ${s.xp_next ? `${s.xp}/${s.xp_next}` : s.xp} XP`)),
    chapterChips(area),
    h("div", { class: "attributes" },
      attribute("Percurso", s.path.done / s.path.total, `${s.path.done} de ${s.path.total} níveis`),
      attribute("Conhecimento", s.enough ? s.knowledge.right / s.knowledge.total : null,
        `${s.knowledge.right} de ${s.knowledge.total} temas${solid}`),
      attribute("Ferramentas", s.tools.list.length ? s.tools.list.length / s.tools.total : null,
        `${s.tools.list.length} de ${s.tools.total}`),
      attribute("Raciocínio", s.enough ? right / answered : null, `${right} de ${answered} à primeira`),
      roadmapLine(area)),
    details(s),
    h("div", { class: "row" }, play, h("button", { onclick: () => goto("livro/" + area.id) }, "Livro"),
      area.roadmap && h("button", { onclick: () => goto("roadmap/" + area.id) }, "Roadmap")));
}

/** O que não se vê com as outras escolhas fica desligado. */
function idle(part) {
  const scarf = look.cabeca === "lenco";
  if (part === "cabelo") return scarf;
  if (part === "cor") return look.barba === "sem" && (scarf || look.cabelo === "careca");
  if (part === "calcas") return look.roupa === "vestido";
  if (part === "olhos") return look.oculos === "escuros";
  return false;
}

function drawWardrobe() {
  keys = { Escape: () => goto("personagem") };
  const group = (part) => h("fieldset", { "data-part": part }, h("legend", null, PARTS[part][0]), h("div", { class: "options" },
    Object.entries(PARTS[part][1]).map(([value, name]) => h("label", null,
      h("input", { type: "radio", name: part, value, onchange: () => dress({ [part]: value }) }),
      h("span", { class: COLOURS.includes(part) ? `swatch ${part}-${value}` : "" }, name)))));
  show("character", h("div", { class: "row spread" }, h("h1", null, "Personalizar"),
    h("button", { class: "quiet", "data-focus": "", onclick: keys.Escape }, "Pronto ", h("kbd", null, "Esc"))),
  h("div", { class: "sheet" },
    h("div", { class: "stage dressing" }, figure(areas), h("button", { onclick: surprise }, "Ao calhas")),
    h("div", { class: "wardrobe" }, Object.entries(GROUPS).map(([title, parts]) =>
      h("section", { class: "card stack" }, h("h2", null, title), parts.map(group))))));
  wear();
}

/** Tudo ao calhas, menos o sexo e o tom de pele, que são de quem joga. */
function surprise() {
  dress(Object.fromEntries(Object.entries(PARTS).filter(([part]) => part !== "sexo" && part !== "pele")
    .map(([part, [, options]]) => { const all = Object.keys(options); return [part, all[Math.floor(Math.random() * all.length)]]; })));
}

let saved = { ...look };
let saving = Promise.resolve();

/** Mostra logo a escolha e guarda-a pela ordem dos cliques. Se falhar, volta a mostrar o que está guardado. */
function dress(chosen) {
  look = { ...look, ...chosen };
  wear();
  saving = saving.then(async () => {
    try { saved = (await call("look", { look: chosen })).look; }
    catch (error) { look = { ...saved }; wear(); toast(error.message); }
  });
}

/** Põe o desenho e as opções de acordo com `look`, sem refazer a página. */
function wear() {
  const drawn = main.querySelector(".stage .figure");
  if (drawn) drawn.replaceWith(figure(areas));
  for (const input of main.querySelectorAll(".wardrobe input")) input.checked = look[input.name] === input.value;
  for (const group of main.querySelectorAll(".wardrobe fieldset")) group.disabled = idle(group.dataset.part);
}

// --- personagens: quem joga neste computador -------------------------------------------------------

/** A página passa a ser a da outra personagem: recarrega, para receber a sessão dela. */
async function sitDown(path, body, hash) {
  await saving;
  await call(path, body);
  over = true;
  location.hash = hash;
  location.reload();
}

function personCard(person) {
  const name = () => h("input", { type: "text", value: person.name, maxlength: String(people.name_max), "aria-label": "Nome" });
  return h("section", { class: "card stack person" + (person.active ? " active" : "") }, figure(null, person.look),
    h("h2", null, person.name),
    h("p", { class: "muted small" }, `${person.levels} ${person.levels === 1 ? "nível feito" : "níveis feitos"}`),
    h("div", { class: "row" }, person.active
      ? h("button", { class: "primary", "data-focus": "", onclick: () => goto("personagem") }, "Continuar")
      : h("button", { class: "primary", onclick: () => run(() => sitDown("players/choose", { player: person.id }, "personagem")) }, "Jogar")),
    h("div", { class: "row" },
      h("button", { class: "quiet", onclick: () => ask("Mudar o nome", null, "Guardar", async (text) => {
        people = await call("players/rename", { player: person.id, name: text });
        if (person.active) { over = true; location.reload(); } else { dialog.hidden = true; drawPeople(); }
      }, "Cancelar", name()) }, "Mudar o nome"),
      !person.main && !person.active && h("button", { class: "quiet", onclick: () => ask(`Remover ${person.name}?`,
        "Sai desta lista. O progresso não se apaga: a pasta fica guardada em «removidos».", "Remover", async () => {
          people = await call("players/remove", { player: person.id });
          dialog.hidden = true;
          drawPeople();
        }) }, "Remover")));
}

function newPersonCard() {
  if (people.players.length >= people.max) return h("section", { class: "card stack person" }, h("p", { class: "muted" }, `Só cabem ${people.max} personagens.`));
  const name = h("input", { type: "text", id: "new-name", maxlength: String(people.name_max), autocomplete: "off" });
  const create = (event) => {
    event.preventDefault();
    const sex = event.target.querySelector("input[name=new-sex]:checked");
    run(() => sitDown("players/add", { name: name.value, sex: sex.value }, "aspeto"));
  };
  return h("section", { class: "card stack person" }, h("h2", null, "Nova personagem"),
    h("form", { class: "wardrobe-form", onsubmit: create }, h("label", { for: "new-name" }, "Nome"), name,
      h("fieldset", { class: "sexes" }, h("legend", null, "Sexo"), Object.entries(PARTS.sexo[1]).map(([value, text]) =>
        h("label", null, h("input", { type: "radio", name: "new-sex", value, checked: value === "neutro" }), " ", text))),
      h("button", { class: "primary" }, "Criar e personalizar")),
    h("p", { class: "muted small" }, "Começa do zero, com o seu próprio progresso."));
}

let people = null;

function drawPeople() {
  keys = { Escape: () => goto("") };
  show("character", h("div", { class: "row spread" }, h("h1", null, "Personagens"),
    h("button", { class: "quiet", onclick: keys.Escape }, "Menu ", h("kbd", null, "Esc"))),
  h("p", { class: "muted" }, "Cada pessoa tem a sua personagem e o seu progresso. Não há palavras-passe: quem abre o jogo pode escolher qualquer uma."),
  h("div", { class: "people" }, people.players.map(personCard), newPersonCard()));
}

async function loadPeople() {
  people = await call("players");
  drawPeople();
}

function drawCharacter() {
  keys = { Escape: () => goto("") };
  const first = areas.find((area) => !area.soon);
  show("character", h("div", { class: "row spread" }, h("h1", null, player),
    h("button", { class: "quiet", onclick: keys.Escape }, "Menu ", h("kbd", null, "Esc"))),
    h("div", { class: "sheet enter" },
      h("div", { class: "stage" }, figure(areas),
        h("button", { onclick: () => goto("aspeto") }, "Personalizar"),
        h("button", { onclick: () => goto("personagens") }, "Trocar de personagem"),
        h("p", { class: "muted small" }, "O equipamento acende com o percurso de cada área, e o terminal com os capítulos comuns.")),
      h("div", { class: "areas" }, areas.map((area) => areaCard(area, area === first)))));
}

// --- livro ------------------------------------------------------------------------------

function drawBook(areaId, number) {
  const withBook = areas.filter((area) => area.sheet);
  const area = withBook.find((item) => item.id === areaId);
  if (!area) return goto("personagem");
  const pages = area.sheet.book;
  const open = pages.filter((page) => page.open);
  const at = number ? number - 1 : -1;       // -1: índice
  const address = (index) => "livro/" + area.id + (index < 0 ? "" : "/" + (index + 1));
  const back = at >= 0 ? () => goto(address(at - 1)) : null;
  const next = at + 1 < open.length ? () => goto(address(at + 1)) : null;
  keys = { Escape: () => goto("personagem"), ArrowLeft: back, ArrowRight: next };
  if (at >= open.length) return goto("livro/" + area.id);
  const spread = at < 0 ? indexSpread(area, pages, open) : levelSpread(open[at]);
  show("book-view",
    h("div", { class: "row spread" },
      h("nav", { class: "row bookmarks", "aria-label": "Áreas do livro" }, withBook.map((item) =>
        h("button", { "aria-pressed": String(item === area), onclick: () => goto("livro/" + item.id) }, item.name))),
      h("button", { class: "quiet", onclick: keys.Escape }, "Fechar o livro ", h("kbd", null, "Esc"))),
    h("article", { class: "book enter" }, spread.map((side) => h("div", { class: "page stack" }, side))),
    h("div", { class: "row spread" },
      h("button", { onclick: back || (() => {}), disabled: !back }, "← ", at === 0 ? "Índice" : "Anterior"),
      at > 0 && h("button", { class: "quiet", onclick: () => goto("livro/" + area.id) }, "Índice"),
      h("button", { onclick: next || (() => {}), disabled: !next, "data-focus": next ? "" : null }, "Seguinte →")));
}

function indexSpread(area, pages, open) {
  return [
    [h("div", { class: "cover" }, h("h3", null, "Livro de turno"), h("h1", null, area.name),
      h("p", null, `${open.length} de ${pages.length} páginas`), bar(pages.length ? open.length / pages.length : 0),
      h("p", { class: "muted small" }, open.length ? "Cada nível que abres acrescenta uma página."
        : "Ainda está em branco. Abre o primeiro nível e a primeira página aparece aqui."))],
    [h("h2", null, "Índice"), [...new Set(pages.map((page) => page.chapter))].map((chapter) => [h("h3", null, chapter),
      h("ol", { class: "contents" }, pages.filter((page) => page.chapter === chapter).map((page) => h("li", null,
        h("span", { class: "mono muted" }, String(page.number)),
        page.open ? h("button", { class: "quiet", onclick: () => goto(`livro/${area.id}/${open.indexOf(page) + 1}`) }, page.title)
          : h("span", { class: "muted" }, "por descobrir"))))])],
  ];
}

function levelSpread(page) {
  const text = [...page.entries.map((entry) => h("section", null, h("h2", null, entry.title), manualText(entry))),
    page.links.length > 0 && h("p", { class: "small" }, "Para aprofundar: ", page.links.map((link, i) =>
      [i > 0 && " · ", h("a", { href: link.url, target: "_blank", rel: "noopener noreferrer" }, link.label)]))];
  const head = [h("h3", null, `${page.chapter} · Nível ${page.number}`), h("h1", null, page.title)];
  return page.scenes.length ? [[...head, page.scenes.map(drawScene)], text] : [head, text];
}

// --- navegação ------------------------------------------------------------------------------

async function loadSheet() {
  areas = (await call("areas")).areas;
  route();
}

/** #personagens, #personagem, #aspeto, #roadmap/area, #livro/area e #livro/area/pagina; o resto é o menu. */
function route() {
  if (over) return;
  dialog.hidden = true;
  const [name, area, number] = location.hash.slice(1).split("/");
  if (name === "personagens") {
    show("menu", h("p", { class: "muted" }, "A ver quem joga…"));
    keys = { Escape: () => goto("") };
    return run(loadPeople);
  }
  if (!["personagem", "aspeto", "livro", "roadmap"].includes(name)) return drawMenu();
  if (!areas) {
    keys = { Escape: () => goto("") };
    show("menu", h("p", { class: "muted" }, "A ler o teu progresso…"));
    return run(loadSheet).then(() => {
      if (!areas) show("menu", h("button", { onclick: () => run(loadSheet) }, "Tentar outra vez"));
    });
  }
  if (name === "livro") drawBook(area, Number(number));
  else if (name === "roadmap") drawRoadmap(area);
  else if (name === "aspeto") drawWardrobe();
  else drawCharacter();
}

window.addEventListener("hashchange", route);
// Voltar atrás a partir de um jogo pode mostrar a página guardada, com o progresso antigo.
window.addEventListener("pageshow", (event) => { if (event.persisted) { location.reload(); } });
document.addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  if (!dialog.hidden) {
    if (event.key === "Escape") closeDialog();
    if (event.key === "Tab") {
      const items = [...dialog.querySelectorAll("button, input")];
      const edge = event.shiftKey ? items[0] : items.at(-1);
      if (document.activeElement === edge) { event.preventDefault(); (event.shiftKey ? items.at(-1) : items[0]).focus(); }
    }
    return;
  }
  if (event.key === "Enter" && /^(BUTTON|A|SUMMARY)$/.test(document.activeElement.tagName)) return;
  const action = keys[event.key];
  if (action) { event.preventDefault(); action(); }
});
route();
