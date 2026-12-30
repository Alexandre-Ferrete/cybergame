"use strict";
/* Interface de uma área do jogo. Só desenha o que o servidor manda: nenhuma regra nem resposta vive aqui.
   Todo o texto entra com textContent (nunca innerHTML). */

const TOKEN = document.querySelector('meta[name="jogo-token"]').content;
const PLAYER = document.querySelector('meta[name="jogo-jogador"]').content;
const SEX = document.querySelector('meta[name="jogo-sexo"]').content;
const AREA = document.querySelector('meta[name="jogo-area"]').content;
const $ = (id) => document.getElementById(id);
const main = $("main"), hud = $("hud"), wiki = $("wiki"), dialog = $("dialog"), toastBox = $("toast");

let view = null;          // última vista recebida
let busy = false;         // há um pedido em curso
let keys = {};            // teclas do ecrã atual: tecla -> função
let raidTab = null;       // evidência aberta no raid
let toastTimer = 0;
let dialogReturn = null;
let bossIntroSeen = false; // a intro do boss final só aparece uma vez por visita
let unsaved = null;       // { dirty, saved } enquanto houver texto do jogador no ecrã

/** Os textos do motor na versão desta área, que vem com o hub. */
let texts = {};
const T = (text) => texts[text] || text;

// --- utilitários ---------------------------------------------------------------

function avatar(id, mini) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg"), use = document.createElementNS(ns, "use");
  svg.setAttribute("class", mini ? "avatar mini" : "avatar");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "#av-" + id);
  svg.append(use);
  return svg;
}

const speech = (who) => h("div", { class: "speech" }, avatar(who.id),
  h("div", { class: "bubble" }, h("b", null, who.name), h("span", { class: "muted small" }, " · " + who.role),
    h("p", null, who.line)));

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

function toast(message) {
  toastBox.textContent = message;
  toastBox.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastBox.classList.remove("show"), 6000);
}

async function api(path, body) {
  const options = { headers: { "X-Cyberjogo-Token": TOKEN }, cache: "no-store" };
  if (body !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(`/api/${AREA}/${path}`, options);
  } catch {
    throw Object.assign(new Error("O jogo não responde. O servidor ainda está a correr no terminal?"), { status: 0 });
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(data.error || "Algo correu mal."), { status: response.status });
  return data;
}

/** Corre um pedido de cada vez. Devolve a resposta, ou null se falhou (o erro já foi mostrado). */
async function request(path, body, onError) {
  if (busy) return null;
  busy = true;
  document.body.setAttribute("aria-busy", "true");
  try {
    return await api(path, body);
  } catch (error) {
    if (!(onError && onError(error))) toast(error.message);
    return null;
  } finally {
    busy = false;
    document.body.removeAttribute("aria-busy");
  }
}

async function go(path, body, onError) {
  const data = await request(path, body, onError);
  if (data) render(data);
  return data;
}

function ask(title, text, yes, action) {
  dialogReturn = document.activeElement;
  const close = () => { dialog.hidden = true; if (dialogReturn && dialogReturn.isConnected) dialogReturn.focus(); };
  const cancel = h("button", { onclick: close }, "Cancelar");
  dialog.replaceChildren(h("div", { class: "card stack" }, h("h2", { id: "dialog-title" }, title), h("p", null, text),
    h("div", { class: "row" }, h("button", { class: "primary", onclick: () => { close(); action(); } }, yes), cancel)));
  dialog.setAttribute("aria-labelledby", "dialog-title");
  dialog.closeDialog = close;
  dialog.hidden = false;
  cancel.focus();
}

// --- desenho geral -----------------------------------------------------------------

function render(data) {
  view = data;
  keys = {};
  unsaved = null;
  wiki.hidden = true;
  if (data.texts) { texts = data.texts; document.title = data.area + " · Turno"; }
  if (data.header) drawHud(data.header);
  const boss = data.view === "level" && data.level.kind === "zone_boss" && data.phase !== "done";
  document.body.classList.toggle("alert", boss);
  main.className = !["level", "world_boss", "review", "spaced"].includes(data.view) ? ""
    : data.ticket && data.ticket.type === "lab" ? "desk wide-desk" : "desk";
  const draw = { hub: drawHub, level: drawLevel, world_boss: drawWorldBoss, inventory: drawInventory,
    raid_draft: drawRaidDraft, raid: drawRaid, review: drawReview, spaced: drawSpaced }[data.view];
  main.replaceChildren(...[draw(data)].flat().filter(Boolean));
  window.scrollTo(0, 0);
  const first = main.querySelector("[data-focus]");
  (first || main).focus({ preventScroll: true });
}

function drawHud(header) {
  const span = header.xp_next ? header.xp_next - header.xp_floor : 1;
  const value = header.xp_next ? (header.xp - header.xp_floor) / span : 1;
  const stat = (label, text) => h("span", { class: "stat" }, h("span", { class: "muted" }, label + " "), h("b", null, text));
  const old = hud.querySelector(".xp i");
  const before = old ? old.style.getPropertyValue("--v") : 0;
  const xpBar = bar(Number(before));
  hud.replaceChildren(
    h("span", { class: "player" }, PLAYER), h("span", { class: "rank" }, jobTitle(header.rank, SEX)),
    h("span", { class: "xp", title: header.rank_next ? `Próximo cargo: ${jobTitle(header.rank_next, SEX)}` : "Cargo máximo" }, xpBar,
      h("b", { class: "mono" }, header.xp_next ? `${header.xp}/${header.xp_next} XP` : `${header.xp} XP`)),
    stat("Níveis", `${header.levels_done}/${header.levels_total}`),
    stat("Semana", `${header.week.done}/${header.week.goal}`),
    stat("Congelamentos", String(header.week.freezes)),
    stat("Semanas ativas", String(header.week.active_weeks)));
  // Dois frames: a barra tem de existir com o valor antigo antes de animar para o novo.
  requestAnimationFrame(() => requestAnimationFrame(() => xpBar.firstChild.style.setProperty("--v", value)));
  if (header.save_error) toast(header.save_error);
}

// --- hub ---------------------------------------------------------------------------

const KINDS = { lesson: "Ticket", zone_boss: "Incidente crítico", world_boss: "Projeto de fim de mundo" };

function openLevel(id) {
  // Os capítulos comuns têm o seu próprio turno a meio (docs/areas.md): só se perde o do mesmo sítio.
  const source = (level) => level.includes(":") ? level.split(":")[0] : "";
  const session = view.view === "hub" && !view.sessions.includes(id) && view.sessions.find((one) => source(one) === source(id));
  if (session) {
    const other = view.levels.find((level) => level.id === session);
    ask("Tens um turno a meio", `O ticket «${other.title}» está a meio. Se responderes neste, perdes o que já fizeste no outro.`,
      "Abrir na mesma", () => go("level/open", { level: id }));
  } else go("level/open", { level: id });
}

function drawHub(data) {
  const resume = data.sessions[0];
  const next = data.levels.find((level) => level.id === (resume || data.next));
  const parts = [h("div", { class: "stack enter" },
    data.header.warning && h("p", { class: "notice" }, data.header.warning),
    speech(data.speaker),
    h("div", { class: "row" },
      next && h("button", { class: "primary", "data-focus": "", onclick: () => openLevel(next.id) },
        `${resume ? "Retomar" : "Abrir"} ${KINDS[next.kind].toLowerCase()}: ${next.title}`),
      h("button", { onclick: () => go("inventory") }, "Inventário"),
      h("button", { onclick: () => weekDialog(data.header) }, "Objetivo semanal"),
      h("a", { class: "button", href: "/#personagem" }, "← Personagem")),
    data.spaced && spacedCard(data.spaced))];
  data.chapters.forEach((chapter, index) => parts.push(chapterSection(data, chapter, index + 1, next)));
  if (data.review) parts.push(reviewCard(data.review));
  if (data.raids.length) {
    parts.push(h("section", { class: "zone stack" }, h("h3", null, T("Simulações Red Team (beta)")),
      data.raids.map((raid) => h("div", { class: "card stack" }, h("h2", null, T("Auditoria surpresa") + ": " + raid.title),
        h("p", null, raid.briefing), h("p", { class: "muted small" }, "Em beta: não dá XP nem mexe no teu progresso."),
        h("div", null, h("button", { onclick: () => { raidTab = null; go("raid/draft", {}); } }, "Começar simulação"))))));
  }
  return parts;
}

const CHAPTER_STATES = { done: "feito", skipped: "saltado" };

/** Um capítulo. Só o do próximo nível vem aberto: os outros abrem com um clique. */
function chapterSection(data, chapter, number, next) {
  const levels = data.levels.filter((level) => level.chapter === chapter.key);
  const zones = [...new Set(levels.map((level) => level.zone))];
  const skip = (skipped) => () => go("chapter/skip", { chapter: chapter.key, skipped });
  return h("details", { class: "chapter " + chapter.state, open: Boolean(next && next.chapter === chapter.key) },
    h("summary", null, h("h2", null, `${number}. ${chapter.name}`),
      h("span", { class: "muted small" }, [chapter.shared && "comum a várias áreas",
        CHAPTER_STATES[chapter.state] || `${chapter.done} de ${chapter.total}`].filter(Boolean).join(" · "))),
    h("div", { class: "stack" },
      chapter.state === "open" && h("div", { class: "row" },
        h("button", { onclick: skip(true) }, "Já sei isto, saltar capítulo")),
      chapter.state === "skipped" && h("div", { class: "row" }, h("button", { onclick: skip(false) }, "Voltar a este capítulo"),
        h("span", { class: "muted small" }, "Saltado: não conta como aprendido no roadmap.")),
      zones.map((zone) => h("section", { class: "zone" }, zones.length > 1 && h("h3", null, `Zona ${zone}`),
        h("div", { class: "levels" }, levels.filter((level) => level.zone === zone).map(levelCard))))));
}

function levelCard(level) {
  const mark = level.status === "locked" ? "bloqueado" : level.status === "open" ? "em aberto" : level.status === "left" ? "por concluir"
    : level.kind === "lesson" ? "★".repeat(level.stars) + "☆".repeat(3 - level.stars) : "resolvido";
  return h("button", { class: `level ${level.status} ${level.kind === "lesson" ? "" : "boss"}`,
    disabled: level.status === "locked", onclick: () => openLevel(level.id) },
  h("span", { class: "top" }, h("span", null, "#" + String(level.number).padStart(3, "0")), h("span", null, mark)),
  h("span", { class: "name" }, level.title), h("span", { class: "tag" }, level.status === "locked" && level.kind === "world_boss" ? "Abre com os outros níveis concluídos" : KINDS[level.kind]));
}

function weekDialog(header) {
  const [low, high] = header.goal_range, week = header.week;
  const update = async (body) => {
    const fresh = await request("week", body);
    if (!fresh) return;
    view.header = fresh;
    drawHud(fresh);
    weekDialog(fresh);
  };
  const opener = dialog.hidden ? document.activeElement : dialogReturn;
  dialogReturn = opener;
  const close = () => { dialog.hidden = true; if (dialogReturn && dialogReturn.isConnected) dialogReturn.focus(); };
  const done = h("button", { class: "primary", onclick: close }, "Fechar");
  dialog.replaceChildren(h("div", { class: "card stack" }, h("h2", { id: "dialog-title" }, "Objetivo semanal"),
    h("div", { class: "row" },
      h("button", { disabled: week.goal <= low, "aria-label": "Diminuir", onclick: () => update({ goal: week.goal - 1 }) }, "−"),
      h("b", null, plural(week.goal, "nível", "níveis") + " por semana"),
      h("button", { disabled: week.goal >= high, "aria-label": "Aumentar", onclick: () => update({ goal: week.goal + 1 }) }, "+")),
    h("p", { class: "muted" }, `Feitos: ${week.done}. Semanas seguidas: ${week.streak}. Um congelamento protege uma semana não cumprida.`),
    week.idle && h("p", { class: "muted" }, "Não há níveis por concluir: a semana está em pausa automática."),
    week.repair_target !== null && h("p", { class: "notice" },
      `A semana passada não foi cumprida. Com ${plural(week.repair_target, "nível", "níveis")} esta semana, não perdes as semanas seguidas.`),
    h("div", { class: "row" }, h("button", { onclick: () => update({ paused: !week.paused }) },
      week.paused ? "Retirar pausa" : "Pôr em pausa"), done)));
  dialog.setAttribute("aria-labelledby", "dialog-title");
  dialog.closeDialog = close;
  dialog.hidden = false;
  done.focus();
}

// --- manual --------------------------------------------------------------------------

function toggleWiki() {
  if (!view || !view.wiki) return;
  if (!wiki.hidden) return closeWiki();
  const { scenes, entries, links } = view.wiki;
  const close = h("button", { class: "quiet", onclick: closeWiki }, "Fechar ", h("kbd", null, "Esc"));
  wiki.replaceChildren(h("div", { class: "row spread" }, h("div", null, h("h3", null, "Livro"), h("h2", null, view.level ? `Página do nível ${view.level.number}` : "Manual de procedimentos")), close),
    ...[...entries].sort((a, b) => (b.title === "Resumo") - (a.title === "Resumo")).map((entry, i) =>
      h("details", { open: i === 0 }, h("summary", null, entry.title), manualText(entry))),
    scenes.length ? h("details", { open: !entries.length }, h("summary", null, "Em imagens"), h("div", { class: "stack" }, scenes.map(drawScene))) : "",
    links.length ? h("details", null, h("summary", null, "Para aprofundar"),
      h("p", null, links.map((link) => [h("a", { href: link.url, target: "_blank", rel: "noopener noreferrer" }, link.label), "\n"]))) : "");
  wiki.hidden = false;
  close.focus();
}

function closeWiki() {
  wiki.hidden = true;
  const button = $("wiki-button");
  if (button) button.focus();
}

// --- mesa de trabalho ------------------------------------------------------------------

function deskHeader(data) {
  const solved = data.total - data.remaining;
  const parts = [h("div", { class: "row" },
    h("b", null, data.level.title),
    data.phase !== "done" && h("div", { class: "dots", role: "img", "aria-label": `${solved} de ${data.total} tickets fechados` },
      Array.from({ length: data.total }, (_, i) => h("i", { class: i < solved ? "on" : "" }))),
    data.phase !== "done" && h("button", { id: "wiki-button", onclick: toggleWiki }, "Manual ", h("kbd", null, "M")),
    data.phase !== "done" && data.can_move_on && h("button", { class: "quiet", onclick: moveOn }, "Seguir em frente"),
    data.phase !== "done" && h("button", { class: "quiet", onclick: leaveLevel }, "Sair"))];
  if (data.integrity && data.phase !== "done") {
    const { percent, missed, allowed } = data.integrity;
    parts.push(h("div", { class: `row integrity ${percent <= 30 ? "low" : percent <= 60 ? "mid" : ""}` },
      h("b", null, T("Integridade do sistema")), bar(percent / 100), h("span", { class: "mono" }, percent + "%"),
      h("p", { class: "muted small" }, !data.can_pass
        ? "Com o que ficou por resolver, este turno já não fecha. Podes continuar para treinar e tentar outra vez no fim."
        : missed > allowed
        ? T("Sistema comprometido: perdeste o bónus. Se resolveres os tickets, o incidente fica contido na mesma.")
        : (allowed ? `Falhas: ${missed}. Aguenta ${allowed}. ` : "") + "Sem limite de tempo.")));
  }
  return parts;
}

const safely = (action) => (unsaved ? unsaved.saved(action) : action());
const leaveLevel = () => safely(() => go("level/leave", { attempt: view.attempt }));
const moveOn = () => ask("Seguir em frente?", "Este turno fica por concluir, sem estrelas nem XP" + (view.opens_next ? ", e o seguinte abre. " : ". ")
  + "Podes voltar a ele quando quiseres: recomeça do início, mas não repete as máquinas que já resolveste.",
"Seguir em frente", () => safely(() => go("level/move-on", { attempt: view.attempt })));
const nextStep = () => go("level/next", { attempt: view.attempt });

function drawLevel(data) {
  if (data.phase !== "done") keys.m = toggleWiki;
  const body = { intro: drawIntro, guess: drawGuess, ticket: drawTicket, feedback: drawFeedback, done: drawResult }[data.phase](data);
  return h("div", { class: "stack" }, deskHeader(data), body);
}

// --- intro do nível --------------------------------------------------------------------
// Uma ideia por ecrã, com um visual. Só o fim (ou saltar) fala com o servidor.

function drawIntro(data) {
  const { hook, minutes, tickets, allowed, kept } = data.intro;
  const boss = data.level.kind === "zone_boss";
  return introPlayer(data, boss ? "Responder ao incidente" : "Abrir tickets", nextStep, [
    h("h1", null, boss ? "Incidente crítico" : "Novo turno"),
    hook && h("p", { class: "prompt" }, hook),
    kept > 0 && h("p", { class: "muted" }, plural(kept, "máquina já resolvida", "máquinas já resolvidas") + ": não tens de as repetir."),
    h("p", { class: "muted" }, plural(tickets, "ticket", "tickets") + " na fila" + (minutes ? `, cerca de ${minutes} minutos` : "") + ". "
      + (boss && allowed ? T("O sistema aguenta") + ` ${plural(allowed, "falha", "falhas")}.` : ""))]);
}

/** Capa e cenas, uma de cada vez. `finish` corre no fim ou ao saltar. */
function introPlayer(data, startLabel, finish, cover) {
  const { scenes } = data.wiki;
  const box = h("div", { class: "stack" });
  const show = (step) => {
    const last = step === scenes.length;
    const next = last ? finish : () => show(step + 1);
    const back = step > 0 ? () => show(step - 1) : null;
    keys.Enter = keys.ArrowRight = next;
    keys.ArrowLeft = back;
    keys.s = finish;
    const forward = h("button", { class: "primary", onclick: next },
      last ? startLabel : step ? "Continuar" : "Ver a intro", " ", h("kbd", null, "Enter"));
    box.replaceChildren(...[
      step === 0 && speech(data.speaker),
      h("div", { class: "card stack enter scene-card" },
        step === 0 ? cover : [
          h("div", { class: "row" }, avatar(data.speaker.id, true),
            h("div", { class: "dots scene-dots", role: "img", "aria-label": `Imagem ${step} de ${scenes.length}` },
              scenes.map((_, i) => h("i", { class: i < step ? "on" : "" })))),
          drawScene(scenes[step - 1])],
        h("div", { class: "row spread" },
          h("div", { class: "row" }, back && h("button", { onclick: back }, "Voltar"), forward),
          !last && h("button", { class: "quiet", onclick: finish }, "Saltar intro ", h("kbd", null, "S"))))].filter(Boolean));
    // A primeira vez é o render que foca, depois de pôr isto na página.
    if (box.isConnected) forward.focus({ preventScroll: true });
    else forward.setAttribute("data-focus", "");
  };
  show(0);
  return box;
}

function drawGuess(data) {
  const { prompt, options, feedback } = data.guess;
  const choose = (option) => go("level/guess", { attempt: data.attempt, option });
  const card = h("div", { class: "card stack enter" }, h("span", { class: "muted small" }, "Primeiro instinto. Não conta para nada."),
    h("p", { class: "prompt" }, prompt));
  if (!feedback) {
    card.append(optionList(options, choose));
  } else {
    keys.Enter = nextStep;
    card.append(h("p", null, h("b", null, options[feedback.chosen])), h("p", null, feedback.consequence),
      h("div", { class: "ruled gold" }, h("h3", null, "Fica a saber"), h("p", null, feedback.teach)),
      feedback.diagram ? h("pre", { class: "diagram" }, feedback.diagram) : "",
      h("div", null, h("button", { class: "primary", "data-focus": "", onclick: nextStep }, "Abrir o primeiro ticket")));
  }
  return card;
}

function optionList(options, choose) {
  return h("div", { class: "options" }, options.map((text, i) => {
    keys[String(i + 1)] = () => choose(i);
    return h("button", { class: "option", onclick: () => choose(i) }, h("span", { class: "n" }, String(i + 1)), h("span", null, text));
  }));
}

function drawTicket(data) {
  const ticket = data.ticket;
  const answer = (body) => go("level/answer", { attempt: data.attempt, ...body });
  const body = h("div", { class: "body stack" });
  body.append(h("p", { class: "prompt" + (ticket.prompt.length > 260 ? " long" : "") }, ticket.prompt));
  if (ticket.evidence) body.append(h("pre", { class: "terminal" }, ticket.evidence));
  ({ choice: () => body.append(optionList(ticket.options, (choice) => answer({ choice }))),
    truefalse: () => drawVerdicts(body, answer),
    short: () => drawShort(body, answer),
    shell: () => drawShell(body, ticket, answer),
    order: () => drawOrder(body, ticket, answer),
    mission: () => drawMission(body, data),
    lab: () => drawLab(body, data),
    code: () => drawCode(body, data) })[ticket.type]();
  return h("article", { class: "card ticket enter" }, h("div", { class: "head" }, avatar(ticket.from.id, true),
    h("div", null, h("b", null, ticket.from.name), h("div", { class: "muted small" }, ticket.from.role)),
    h("span", { class: "chip" }, ticket.channel), ticket.retry && h("span", { class: "chip warn" }, "reaberto"),
    h("span", { class: "code" }, ticket.code)), body);
}

function drawVerdicts(body, answer) {
  keys["1"] = () => answer({ value: true });
  keys["2"] = () => answer({ value: false });
  body.append(h("div", { class: "verdicts" },
    h("button", { onclick: keys["1"] }, "Verdadeiro ", h("kbd", null, "1")),
    h("button", { onclick: keys["2"] }, "Falso ", h("kbd", null, "2"))));
}

function answerForm(label, answer, className) {
  const input = h("input", { "aria-label": label, autocomplete: "off", autocapitalize: "off", spellcheck: "false", maxlength: "2000", "data-focus": "" });
  const form = h("form", { class: className, onsubmit: (event) => {
    event.preventDefault();
    if (input.value.trim()) answer({ text: input.value });
  } });
  return { form, input };
}

function drawShort(body, answer) {
  const { form, input } = answerForm("A tua resposta", answer, "row");
  form.append(input, h("button", { class: "primary" }, "Enviar"));
  body.append(form);
}

function drawShell(body, ticket, answer) {
  const { host, commands, expect } = ticket.shell;
  const isCommand = expect === "command";
  const { form, input } = answerForm(isCommand ? "Comando" : "A tua resposta", answer, "");
  const lines = commands.map((c) => [h("pre", null, h("span", { class: "ps" }, (c.host || host) + " "), c.input, c.output ? "\n" + c.output : ""),
    c.tip && h("p", { class: "tip small", role: "status" }, c.tip)]);
  if (ticket.shell.free) body.append(h("p", { class: "muted small" }, "Terminal a fingir: engana-te à vontade, que não conta."));
  if (isCommand) form.append(h("span", { class: "ps" }, host), input, h("button", null, "Correr"));
  else { form.className = "row"; form.append(input, h("button", { class: "primary" }, "Enviar")); }
  body.append(h("div", { class: "terminal" }, lines, isCommand && form), isCommand ? "" : form);
}

function drawOrder(body, ticket, answer) {
  const picked = [];
  const list = h("div", { class: "options" });
  const send = h("button", { class: "primary", disabled: true, onclick: () => answer({ order: picked }) }, "Fechar procedimento");
  const toggle = (i) => {
    const at = picked.indexOf(i);
    if (at >= 0) picked.splice(at, 1); else picked.push(i);
    paint(i);
  };
  const paint = (focus) => {
    list.replaceChildren(...ticket.items.map((item, i) => {
      const at = picked.indexOf(i);
      return h("button", { class: "option" + (at >= 0 ? " used" : ""), "aria-pressed": String(at >= 0), onclick: () => toggle(i) },
        h("span", { class: "n" }, at >= 0 ? `${at + 1}.º` : "·"), h("span", { class: "asis" }, item));   // com os espaços do início: há linhas de código
    }));
    send.disabled = picked.length !== ticket.items.length;
    if (focus !== undefined) (send.disabled ? list.children[focus] : send).focus();
  };
  paint();
  body.append(h("p", { class: "muted small" }, "Clica pela ordem certa. Clica outra vez para tirar."), list, h("div", null, send));
}

function practiceTools(body, data) {
  if (data.view === "spaced") return { hints: "", example: "", buttons: "" };   // de memória: sem pistas nem adiar
  const ticket = data.ticket;
  const hints = h("div", { class: "stack" }), example = h("div", { "aria-live": "polite" });
  const button = h("button", { onclick: async () => {
    const focused = document.activeElement === button;
    const got = await request("level/hint", { attempt: data.attempt });
    if (got) { Object.assign(ticket, got); paint(); if (hints.lastElementChild) hints.lastElementChild.scrollIntoView({ block: "nearest" }); }
    if (ticket.example && focused) example.querySelector("pre").focus({ preventScroll: true });
  } });
  keys.F2 = () => { if (!button.disabled) button.click(); };
  const paint = () => {
    hints.replaceChildren(...ticket.hints.map((text, i) =>
      h("div", { class: "ruled gold" }, h("h3", null, "Pista " + (i + 1)), h("p", null, text))));
    if (ticket.example) example.replaceChildren(h("div", { class: "ruled gold" }, h("h3", null, "Um caso parecido"),
      h("p", { class: "muted small" }, "Os nomes são outros. Adapta a ideia ao teu ticket."),
      h("pre", { class: "terminal example", tabindex: "0" }, ticket.example.split("\n").map((line) =>
        h("span", { class: line.startsWith("$ ") ? "command" : line.startsWith("# ") ? "comment" : "" }, line + "\n")))));
    const given = ticket.hints.length + (ticket.example ? 1 : 0);
    button.textContent = ticket.has_example && given === ticket.hints_total - 1 ? "Ver um caso parecido"
      : `Pista (${given}/${ticket.hints_total})`;
    button.disabled = given >= ticket.hints_total;
  };
  paint();
  const skip = h("button", { class: "quiet", onclick: () => ask("Adiar este ticket?",
    ({ free: "Volta no fim da fila e ainda não conta como falhado.", counts: "Conta como falhado à primeira e volta no fim da fila.",
      last: "É a segunda vez: fica por resolver e não volta a aparecer neste turno." })[ticket.skip]
      + (ticket.skip === "last" && ticket.skip_fails ? (ticket.required ? " O turno já não fecha: num boss, o código tem de ficar resolvido."
        : ` O turno já não fecha: precisas de ${data.needed} de ${data.total} resolvidos.`) : ""),
    "Adiar", () => safely(() => go("level/skip", { attempt: data.attempt }))) }, "Adiar");
  keys.F8 = () => skip.click();
  return { hints, example, buttons: [ticket.hints_total ? button : "", skip] };
}

function drawMission(body, data) {
  const { target, paste } = data.ticket.mission;
  const { hints, buttons } = practiceTools(body, data);
  const area = paste ? h("textarea", { "aria-label": "Resultado do comando", spellcheck: "false", "data-focus": "",
    placeholder: "Cola aqui o resultado. É verificado neste computador e não é guardado." }) : null;
  const notice = h("p", { class: "notice", role: "alert", hidden: true });
  const check = async () => {
    if (area && !area.value.trim()) { area.focus(); return; }
    const got = await request("level/mission", { attempt: data.attempt, text: area ? area.value : null });
    if (!got) return;
    if (got.phase !== "ticket") render(got);
    else { notice.textContent = got.notice; notice.hidden = false; }
  };
  keys.F5 = check;
  body.append(h("p", { class: "notice" }, "Onde podes fazer isto: " + target), area || "", notice, hints,
    h("div", { class: "row" }, h("button", { class: "primary", onclick: check }, paste ? "Validar " : "Já fiz ", h("kbd", null, "F5")), buttons));
}

function drawCode(body, data) {
  const file = data.ticket.code_file;
  const area = h("textarea", { class: "code", "aria-label": "Código de " + file.function, spellcheck: "false", autocapitalize: "off" });
  area.value = file.text;
  let clean = file.text;                    // o que se sabe que está no ficheiro
  let conflict = false;                     // o ficheiro mudou fora do browser: só o jogador decide
  let saving = Promise.resolve();           // as gravações vão em fila, uma de cada vez
  let timer = 0;
  editorKeys(area);
  const status = h("span", { class: "muted small", role: "status" });

  const save = (force) => {
    clearTimeout(timer);
    saving = saving.then(async () => {
      const text = area.value;
      if (text === clean && !force) return true;
      try {
        await api("code/save", { attempt: data.attempt, text, force });
        clean = text;
        conflict = false;
        status.textContent = "Guardado.";
        return true;
      } catch (error) {
        conflict = error.status === 412;
        status.textContent = conflict ? "Não guardado: o ficheiro mudou fora do browser." : "Não guardado: " + error.message;
        return false;
      }
    });
    return saving;
  };
  /** Corre `action` com o texto gravado; se não der para gravar, pergunta antes de perder alguma coisa. */
  const saved = async (action) => {
    if (await save(false)) return action();
    if (conflict) ask("O ficheiro mudou fora do browser", "Podes guardar a tua versão por cima, ou cancelar e recarregar a do ficheiro.",
      "Guardar por cima", async () => { if (await save(true)) action(); });
    else toast(status.textContent);
  };
  unsaved = { dirty: () => area.value !== clean, saved };
  area.addEventListener("input", () => {
    status.textContent = "";
    clearTimeout(timer);
    timer = setTimeout(() => save(false), 1200);
  });

  const report = h("div", { class: "stack", "aria-live": "polite" });
  const check = () => saved(async () => {
    if (busy) return;
    run.disabled = true;
    report.replaceChildren(h("p", { class: "muted" }, "A correr os testes..."));
    const got = await request("code/check", { attempt: data.attempt });
    run.disabled = false;
    if (!got) report.replaceChildren();
    else if (got.phase === "ticket") { showReport(report, got.report); report.scrollIntoView({ block: "nearest" }); }
    else render(got);
  });
  const run = h("button", { class: "primary", onclick: check }, "Testar ", h("kbd", null, "F5"));
  const { hints, example, buttons } = practiceTools(body, data);
  // As mesmas teclas do terminal, de que o conteúdo fala.
  keys.F5 = check;
  keys.F4 = () => area.focus();
  const load = async () => {
    const got = await request("code/reload", { attempt: data.attempt });
    if (got) { area.value = clean = got.text; conflict = false; status.textContent = "Recarregado do ficheiro."; area.repaint(); }
  };
  const reload = h("button", { onclick: () => (area.value === clean ? load()
    : ask("Recarregar do ficheiro?", "Perdes o que escreveste aqui e ainda não foi guardado.", "Recarregar", load)) }, "Recarregar");
  // Quem apaga o código fica sem saber o que lá estava, e o ficheiro já se gravou assim.
  const restart = h("button", { onclick: () => ask("Voltar ao início?", "O código volta a ficar como estava quando abriste este exercício pela primeira vez. Perdes o que escreveste.",
    "Voltar ao início", () => { area.value = file.start; area.repaint(); talk(); report.replaceChildren(); save(false); }) }, "Voltar ao início");
  const printing = h("span", { hidden: "" }, " O print() não aparece aqui; conta o que a função devolve.");
  const talk = () => { printing.hidden = !area.value.includes("print"); };
  area.addEventListener("input", talk);
  talk();
  body.append(numbered(area), h("p", { class: "muted small" }, "Guarda-se sozinho em ", h("code", null, file.path),
    ". Também podes editá-lo no teu editor.", printing),
  h("div", { class: "row" }, run, restart, reload, buttons, status), report, hints, example);
}

/** A caixa de código com os números das linhas ao lado: os erros dizem em que linha estão. */
function numbered(area) {
  const gutter = h("pre", { class: "gutter", "aria-hidden": "true" });
  const paint = () => {
    const lines = area.value.split("\n").length;
    if (gutter.dataset.lines !== String(lines)) {
      gutter.dataset.lines = lines;
      gutter.textContent = Array.from({ length: lines }, (_, i) => i + 1).join("\n") + "\n\n";
    }
    gutter.scrollTop = area.scrollTop;
  };
  area.addEventListener("input", paint);
  area.addEventListener("keydown", () => requestAnimationFrame(paint));   // Tab e Enter mudam o texto sem 'input'
  area.addEventListener("scroll", paint);
  area.repaint = paint;
  paint();
  return h("div", { class: "code-box" }, gutter, area);
}

function editorKeys(area) {
  let escaped = false;                      // Esc e depois Tab sai da caixa (acessibilidade por teclado)
  area.addEventListener("keydown", (event) => {
    if (event.key === "Escape") { escaped = true; event.stopPropagation(); return; }
    if (event.key === "Tab" && !event.shiftKey && !escaped) {
      event.preventDefault();
      area.setRangeText("    ", area.selectionStart, area.selectionEnd, "end");
    } else if (event.key === "Enter" && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      const line = area.value.slice(area.value.lastIndexOf("\n", area.selectionStart - 1) + 1, area.selectionStart);
      const indent = line.match(/^ */)[0] + (line.trimEnd().endsWith(":") ? "    " : "");
      area.setRangeText("\n" + indent, area.selectionStart, area.selectionEnd, "end");
    }
    escaped = false;
  });
}

function showReport(box, report) {
  const failed = report.results.filter((r) => !r.passed), passed = report.results.length - failed.length;
  if (!report.results.length) {
    box.replaceChildren(h("div", { class: "ruled bad" }, h("h3", null, "Os testes não correram"), h("p", null, report.message)));
    return;
  }
  const said = new Set();                   // a mesma explicação diz-se uma vez, por muitos testes que falhem
  const once = (note) => note && !said.has(note) && said.add(note) && h("p", null, note);
  box.replaceChildren(h("p", null, h("b", null, `Passaram ${passed} de ${report.results.length} testes.`)),
    h("ul", { class: "checks" }, failed.map((r) => h("li", null, h("span", { class: "no" }, "✗ " + r.name),
      h("pre", null, `  ${r.call}\n  ${r.detail}`), once(r.note)))));
}

// --- feedback ------------------------------------------------------------------------------

function drawFeedback(data) {
  const f = data.feedback;
  const good = f.result === "correct", wrong = f.result === "wrong";
  keys.Enter = nextStep;
  const [first, rest] = splitFirst(f.why);
  const card = h("article", { class: "card ticket stamped enter" },
    h("div", { class: "head" }, h("span", { class: "muted small" }, firstLine(data.prompt))),
    h("div", { class: "stamp" + (good ? "" : wrong ? " bad" : " warn") }, f.stamp),
    h("div", { class: "body stack" },
      h("div", { class: "ruled " + (good ? "good" : wrong ? "bad" : "") }, h("h3", null, "O que aconteceu"),
        f.given && h("p", null, "Respondeste: " + f.given),
        f.correct_text && h("p", null, "Era: ", h("b", null, f.correct_text)),
        good && !f.given && h("p", null, "Feito e verificado."),
        f.note && h("p", { class: "muted" }, f.note)),
      f.shell_result && h("pre", { class: "terminal" }, f.shell_result),
      f.why && h("div", { class: "ruled" }, h("h3", null, "Porquê"), h("p", null, h("b", null, first), rest)),
      f.diagram && h("pre", { class: "diagram" }, f.diagram),
      f.rule && h("div", { class: "ruled gold" }, h("h3", null, "Regra de ouro"), h("p", null, f.rule)),
      h("div", null, h("button", { class: "primary", "data-focus": "", onclick: nextStep },
        f.last ? "Fechar turno" : "Próximo ticket", " ", h("kbd", null, "Enter")))));
  if (wrong) card.addEventListener("animationend", (event) => {
    if (event.target === card && event.animationName === "enter") card.className = "card ticket stamped shake";
  });
  return [speech(f.speaker), card];
}

const firstLine = (text) => text.split("\n", 1)[0];

/** Separa a primeira frase, para se ler de relance. */
function splitFirst(text) {
  const match = text.match(/^[\s\S]*?[.!?](?=\s+[A-ZÁÉÍÓÚÂÊÔÃÕÀ])/);
  return match ? [match[0], text.slice(match[0].length)] : [text, ""];
}

function surveyBlock(questions, ref) {
  return h("details", { class: "card" }, h("summary", null, "Três perguntas rápidas (opcional)"),
    h("div", { class: "stack" }, h("p", { class: "muted small" }, "1 = nada, 5 = muito. Fica só neste computador."),
      questions.map((question) => {
        const buttons = [1, 2, 3, 4, 5].map((value) => h("button", { "aria-pressed": "false", onclick: async (event) => {
          const button = event.currentTarget;
          if (await request("survey", { ref, question: question.id, value })) {
            buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
          }
        } }, String(value)));
        return h("div", { class: "survey", role: "group", "aria-label": question.text }, h("span", null, question.text),
          h("div", { class: "row" }, buttons));
      })));
}

function drawResult(data) {
  const r = data.result, boss = data.level.kind === "zone_boss", stars = r.stars + (r.review.star ? 1 : 0);
  const title = r.passed ? (boss ? T("Incidente contido") : "Turno fechado") : (boss ? T("Sistema comprometido") : "Turno por fechar");
  const forward = r.passed && r.next ? () => go("level/open", { level: r.next.id })
    : r.passed ? leaveLevel : () => go("level/open", { level: data.level.id });
  keys.Enter = forward;
  return [h("div", { class: "card stack enter" }, h("h1", null, title),
    h("p", null, `${r.first_try} de ${r.total} resolvidos à primeira` + "."
      + (r.unsolved ? ` ${plural(r.unsolved, "ficou", "ficaram")} por resolver.` : "")
      + (r.passed ? "" : r.required_left ? " Num boss, o código tem de ficar resolvido." : ` Para fechar o turno, resolve ${data.needed === data.total ? "todos" : `pelo menos ${data.needed} de ${data.total}`}, à primeira ou não.`)),
    r.passed && !boss && h("p", { "aria-label": plural(stars, "estrela", "estrelas") }, "★".repeat(stars) + "☆".repeat(3 - stars),
      h("span", { class: "muted small" }, r.stars < 2 ? "  A segunda ganha-se com tudo resolvido e, no máximo, uma falha à primeira." : "")),
    r.passed && !boss && !r.review.star && h("p", { class: "muted small" }, "A terceira estrela vem com o tempo: a lição volta em perguntas curtas, "
      + `primeiro daqui a 3 dias, e ganha-la ao acertar numa revisão com ${r.review.days} dias ou mais de intervalo`
      + (r.review.machine ? " e ao arranjar outra vez uma máquina da lição, sem pistas." : ".")),
    h("p", null, h("b", null, `+${r.xp} XP`), r.passed && r.xp === 0 ? h("span", { class: "muted" }, "  Só há XP quando melhoras o teu resultado.") : "",
      r.week_counted ? h("span", { class: "muted" }, "  Contou para a semana.") : ""),
    r.rank_up && h("p", { class: "notice" }, "Subiste de cargo: " + jobTitle(r.rank_up, SEX)),
    r.loot.length > 0 && h("div", { class: "ruled gold" }, h("h3", null, "Novo no inventário"),
      r.loot.map((item) => h("p", null, item.kind + ": ", h("b", { class: item.kind === "Flag" ? "mono" : "" }, item.name)))),
    r.failed.length > 0 && h("div", { class: "ruled bad" }, h("h3", null, T("Vulnerabilidade exposta: a rever")),
      r.failed.map((text) => h("p", { class: "small" }, "· " + text))),
    r.passed && r.next && h("p", { class: "muted" }, "A seguir: " + (r.next.teaser || r.next.title)),
    h("div", { class: "row" }, h("button", { class: "primary", "data-focus": "", onclick: forward },
      r.passed ? (r.next ? "Próximo turno" : "Voltar ao início") : "Tentar outra vez"),
    !r.passed && data.can_move_on && h("button", { onclick: () => go("level/move-on", { attempt: data.attempt }) }, "Seguir em frente"),
    (!r.passed || r.next) && h("button", { onclick: leaveLevel }, "Voltar ao início"))),
  surveyBlock(r.survey, data.level.id)];
}

// --- boss de mundo ------------------------------------------------------------------------------

function drawWorldBoss(data) {
  if (data.wiki.scenes.length && !bossIntroSeen && !data.answered && !data.delivered) {
    return introPlayer(data, "Ver o enunciado", () => { bossIntroSeen = true; render(data); }, [h("h1", null, data.level.title),
      h("p", { class: "muted" }, "Projeto final do mundo. Sem perguntas e sem limite de tempo.")]);
  }
  keys.m = toggleWiki;
  const area = h("textarea", { class: "code", "aria-label": "O teu relatório", spellcheck: "false" });
  area.value = data.text;
  area.style.whiteSpace = "pre-wrap";
  let known = data.text;
  unsaved = { dirty: () => area.value !== known, saved: (action) => save(false, action) };
  const grade = h("input", { "aria-label": "Nota do tutor", placeholder: "Nota do tutor", maxlength: "2000", value: data.delivered ? data.delivered.grade : "" });
  const note = h("input", { "aria-label": "Comentário do tutor", placeholder: "Comentário do tutor", maxlength: "2000", value: data.delivered ? data.delivered.note : "" });
  const save = async (force, then) => {
    const got = await request("delivery/save", { level: data.level.id, text: area.value, known, force }, (error) => {
      if (error.status !== 412) return false;
      ask("O ficheiro mudou fora do browser", error.message, "Guardar por cima", () => save(true, then));
      return true;
    });
    if (!got) return;
    known = got.text;
    if (then) then(); else toast("Guardado.");
  };
  const deliver = (confirm) => go("delivery/deliver", { level: data.level.id, grade: grade.value, note: note.value, confirm }, (error) => {
    if (error.status !== 412) return false;
    ask("Entregar sem resposta?", error.message, "Entregar na mesma", () => deliver(true));
    return true;
  });
  // Texto por guardar perdia-se ao sair: guarda sempre antes.
  const leave = () => (area.value === known ? go("hub") : save(false, () => go("hub")));
  return h("div", { class: "stack" }, h("div", { class: "row spread" }, h("b", null, data.level.title),
    h("div", { class: "row" }, h("button", { id: "wiki-button", onclick: toggleWiki }, "Manual ", h("kbd", null, "M")),
      h("button", { class: "quiet", onclick: leave }, "Guardar e sair"))),
  speech(data.speaker),
  data.outcome && h("div", { class: "notice" }, data.outcome.first_time
    ? `Entregue. +${data.outcome.xp} XP. ${data.outcome.loot.map((i) => `${i.kind}: ${i.name}`).join(" · ")}. Envia o ficheiro ao tutor.`
    : "Nota e comentário guardados."),
  h("div", { class: "card stack enter" }, h("p", { class: "prompt long" }, data.statement),
    h("details", null, h("summary", null, "Critérios de avaliação"), h("ul", null, data.criteria.map((c) => h("li", null, c))))),
  h("div", { class: "card stack" }, h("h2", null, "O teu relatório"), area,
    h("p", { class: "muted small" }, "Ficheiro: ", h("code", null, data.path)),
    data.delivered && h("div", { class: "stack" }, h("h3", null, "Resposta do tutor"), grade, note),
    h("div", { class: "row" }, h("button", { onclick: () => save(false) }, "Guardar"),
      h("button", { class: "primary", onclick: () => save(false, () => deliver(false)) }, data.delivered ? "Guardar nota" : "Marcar como entregue"))));
}

// --- inventário ------------------------------------------------------------------------------------

function drawInventory(data) {
  const section = (title, items) => h("section", { class: "card stack" }, h("h2", null, title),
    items.length ? items : h("p", { class: "muted" }, "Ainda nada."));
  return h("div", { class: "stack enter" }, h("div", { class: "row spread" }, h("h1", null, "Inventário"),
    h("button", { "data-focus": "", onclick: () => go("hub") }, "Voltar ao início")),
  section("Cartões de consulta", data.cards.map((card) => h("details", null, h("summary", null, card.title), h("pre", null, card.text)))),
  section("Ferramentas", data.tools.map((tool) => h("p", null, h("b", null, tool.name), h("br"), h("code", { class: "small muted" }, tool.path)))),
  section("Flags", data.flags.map((flag) => h("code", null, flag))),
  section("Laboratório e títulos", [...data.lab_nodes, ...data.titles].map((name) => h("p", null, name))));
}

// --- revisão de turno -----------------------------------------------------------------------------

function reviewCard(review) {
  return h("section", { class: "zone stack" }, h("h3", null, "Revisão de turno (protótipo)"),
    h("div", { class: "card stack" }, h("h2", null, T("Os relatórios do Tomás")),
      h("p", null, T("O Tomás fechou tickets sozinho. Aprova os que estão certos, devolve os outros e aponta a linha errada.")),
      h("p", { class: "muted small" }, review.unlocked
        ? `Tens ${review.available} de ${review.total} relatórios, sobre os níveis que já passaste. Não dá XP nem mexe no teu progresso.`
        : `Abre com ${review.needed} relatórios. Tens ${review.available}: passa mais níveis para receberes outros.`),
      h("div", null, h("button", { disabled: !review.unlocked, onclick: () => go("review/open", {}) }, "Rever relatórios"))));
}

function drawReview(data) {
  const leave = () => go("review/leave", { round: data.round });
  if (data.phase === "done") return drawReviewEnd(data, leave);
  const feedback = data.phase === "feedback";
  if (feedback) keys.m = toggleWiki;
  return h("div", { class: "stack" },
    h("div", { class: "row" }, h("b", null, "Revisão de turno"),
      h("div", { class: "dots", role: "img", "aria-label": `${data.decided} de ${data.total} relatórios revistos` },
        Array.from({ length: data.total }, (_, i) => h("i", { class: i < data.decided ? "on" : "" }))),
      feedback && h("button", { id: "wiki-button", onclick: toggleWiki }, "Manual ", h("kbd", null, "M")),
      h("button", { class: "quiet", onclick: leave }, "Sair")),
    speech(data.speaker), feedback ? drawReviewFeedback(data) : drawReport(data));
}

const reportHead = (report) => h("div", { class: "head" }, avatar(report.from.id, true),
  h("div", null, h("b", null, report.title), h("div", { class: "muted small" }, "Relatório do " + report.from.name)));

function drawReport(data) {
  const { report } = data;
  const sure = confidence("Escolhe primeiro: uma linha errada, ou aprovar.",
    (body) => go("review/decide", { round: data.round, ...body }));
  return h("article", { class: "card ticket enter" }, reportHead(report), h("div", { class: "body stack" },
    reportChoices(report, sure.set), sure.row,
    h("p", { class: "muted small" }, "Com certeza: +2 se acertares, −2 se falhares. Na dúvida: +1 ou 0.")));
}

/** Os botões "Tenho a certeza" e "Estou na dúvida". `set` guarda a resposta escolhida; null volta a fechá-los. */
function confidence(missing, send) {
  let answer = null;
  const decide = (sure) => () => {
    if (answer === null) { toast(missing); return; }
    send({ ...answer, sure });
  };
  keys.c = decide(true);
  keys.d = decide(false);
  const buttons = [
    h("button", { disabled: true, onclick: keys.c }, "Tenho a certeza ", h("kbd", null, "C")),
    h("button", { disabled: true, onclick: keys.d }, "Estou na dúvida ", h("kbd", null, "D"))];
  const set = (given) => {
    answer = given;
    if (given) toastBox.classList.remove("show");
    buttons.forEach((button) => { button.disabled = given === null; });
  };
  return { set, row: h("div", { class: "row" }, buttons), focus: () => buttons[0].focus() };
}

/** Uma lista em que se escolhe uma opção e se pode mudar de ideias antes de responder. */
function pickList(options, pick) {
  const buttons = options.map(({ key, text, value, style }) => {
    const button = h("button", { class: "option" + (style || ""), "aria-pressed": "false", onclick: () => {
      buttons.forEach((other) => other.setAttribute("aria-pressed", String(other === button)));
      pick(value);
    } }, h("span", { class: "n" }, key), h("span", null, text));
    keys[key.toLowerCase()] = () => button.click();
    return button;
  });
  return h("div", { class: "options" }, buttons);
}

const reportChoices = (report, pick) => [h("h3", null, "Evidência"), h("pre", { class: "terminal wide" }, report.evidence),
  h("h3", null, T("O que o Tomás escreveu")),
  h("p", { class: "muted small" }, "Escolhe a linha errada, ou aprova. Há no máximo uma."),
  pickList([...report.lines.map((text, i) => ({ key: String(i + 1), text, value: { line: i + 1 } })),
    { key: "A", text: "Aprovar: está tudo certo", value: { line: 0 }, style: " approve" }], pick)];

const reportVerdict = (report, f) => [h("pre", { class: "terminal wide" }, report.evidence),
  h("ol", { class: "report" }, report.lines.map((text, i) => h("li", { class: i + 1 === f.wrong ? "wrong" : "" },
    i + 1 === f.wrong ? [h("s", null, text), h("p", { class: "fix" }, f.correction)] : text))),
  h("div", { class: "ruled" }, h("h3", null, f.wrong ? "Porquê" : "Porque estava certo"), h("p", null, f.why)),
  f.consequence && h("div", { class: "ruled bad" }, h("h3", null, "Se tivesse seguido"), h("p", null, f.consequence))];

function drawReviewFeedback(data) {
  const { report, feedback: f } = data;
  const next = () => go("review/next", { round: data.round });
  keys.Enter = next;
  const points = `${f.points > 0 ? "+" : f.points < 0 ? "−" : ""}${plural(Math.abs(f.points), "ponto", "pontos")}`;
  const did = f.line ? `Devolveste pela linha ${f.line}` : "Aprovaste";
  return h("article", { class: "card ticket stamped" + (f.correct ? " enter" : " shake") }, reportHead(report),
    h("div", { class: "stamp" + (f.correct ? "" : " bad") }, f.stamp),
    h("div", { class: "body stack" },
      h("p", null, `${did}, ${f.sure ? "com certeza" : "na dúvida"}: `, h("b", null, points), "."),
      reportVerdict(report, f),
      h("div", { class: "ruled gold" }, h("h3", null, "Regra de ouro"), h("p", null, f.rule)),
      h("div", null, h("button", { class: "primary", "data-focus": "", onclick: next },
        f.last ? "Fechar revisão" : "Próximo relatório", " ", h("kbd", null, "Enter")))));
}

function drawReviewEnd(data, leave) {
  const r = data.result;
  const list = (title, items, style) => items.length > 0 && h("div", { class: "ruled " + style }, h("h3", null, title),
    items.map((item) => h("p", { class: "small" }, h("b", null, item.title), ` (${item.level}). ${item.rule}`)));
  return h("div", { class: "stack" }, speech(data.speaker), h("div", { class: "card stack enter" }, h("h1", null, "Revisão fechada"),
    h("p", null, h("b", null, `${r.points} de ${r.max_points} pontos. `), `Decidiste bem ${r.correct} de ${r.total}.`),
    h("p", null, r.sure === 0 ? "Nunca disseste ter a certeza."
      : `Tiveste a certeza ${plural(r.sure, "vez", "vezes")} e acertaste ${r.sure_correct}.`),
    list("Tinhas a certeza e falhaste: começa por aqui", r.overconfident, "bad"),
    list("Tinhas dúvidas, e com razão", r.unsure, "gold"),
    h("div", { class: "row" }, h("button", { class: "primary", "data-focus": "", onclick: () => go("review/open", {}) }, "Nova revisão"),
      h("button", { onclick: leave }, "Voltar ao início"))),
  surveyBlock(r.survey, "revisao"));
}

// --- revisão espaçada -----------------------------------------------------------------------------

const dayOf = (iso) => new Date(iso + "T12:00").toLocaleDateString("pt-PT", { day: "numeric", month: "long" });
const openMachine = (lesson) => () => go("spaced/machine", { level: lesson.id });

function machineList(machines) {
  const shown = 3, rest = machines.length - shown;   // as outras aparecem quando estas estiverem feitas
  return [machines.length > 0 && h("div", { class: "stack" }, h("p", { class: "small" }, "★ Já te lembraste. Falta arranjar uma máquina, sem pistas, para a terceira estrela:"),
    h("div", { class: "row" }, machines.slice(0, shown).map((lesson) => h("button", { onclick: openMachine(lesson) }, lesson.title)))),
  rest > 0 && h("p", { class: "muted small" }, `E mais ${plural(rest, "lição", "lições")} à espera de uma máquina.`)];
}

/** Com algo vencido, um cartão; sem nada, uma linha com a próxima data. */
function spacedCard(spaced) {
  if (!spaced.due) {
    return h("div", { class: "stack" }, h("p", { class: "muted small" }, `Próxima revisão: ${dayOf(spaced.next)}.`), machineList(spaced.machines));
  }
  return h("section", { class: "card stack", "aria-label": "Revisão espaçada" }, h("h2", null, "Ainda te lembras?"),
    h("p", null, `${plural(spaced.size, "pergunta rápida", "perguntas rápidas")} sobre o que já aprendeste.`),
    h("p", { class: "muted small" }, `★ É aqui que se ganha a terceira estrela de cada lição: acertando com ${spaced.days} dias ou mais de intervalo.`),
    h("div", null, h("button", { onclick: () => go("spaced/open", {}) }, "Rever agora")), machineList(spaced.machines));
}

function drawSpaced(data) {
  const leave = () => go("spaced/leave", { attempt: data.attempt });
  if (data.phase === "done") return drawSpacedEnd(data, leave);
  const feedback = data.phase === "feedback", machine = data.phase === "ticket";
  if (feedback) keys.m = toggleWiki;
  return h("div", { class: "stack" },
    h("div", { class: "row" }, h("b", null, machine ? "Terceira estrela · " + data.lesson.title : "Revisão espaçada"),
      !machine && h("div", { class: "dots", role: "img", "aria-label": `${data.decided} de ${data.total} perguntas respondidas` },
        Array.from({ length: data.total }, (_, i) => h("i", { class: i < data.decided ? "on" : "" }))),
      feedback && h("button", { id: "wiki-button", onclick: toggleWiki }, "Manual ", h("kbd", null, "M")),
      h("button", { class: "quiet", onclick: leave }, machine ? "Deixar para depois" : "Sair")),
    speech(data.speaker), feedback ? drawSpacedFeedback(data) : drawSpacedQuestion(data, machine));
}

const ticketHead = (ticket) => h("div", { class: "head" }, avatar(ticket.from.id, true),
  h("div", null, h("b", null, ticket.from.name), h("div", { class: "muted small" }, ticket.from.role)), h("span", { class: "chip" }, ticket.channel));

function drawSpacedQuestion(data, machine) {
  const { ticket, report } = data;
  const sure = confidence("Responde primeiro.", (body) => go("spaced/answer", { attempt: data.attempt, ...body }));
  const body = h("div", { class: "body stack" });
  if (report) {
    body.append(...reportChoices(report, sure.set), sure.row);
    return h("article", { class: "card ticket enter" }, reportHead(report), body);
  }
  body.append(h("p", { class: "prompt" + (ticket.prompt.length > 260 ? " long" : "") }, ticket.prompt));
  if (ticket.evidence) body.append(h("pre", { class: "terminal" }, ticket.evidence));
  if (machine) {
    keys = {};
    drawLab(body, data);
    return h("article", { class: "card ticket enter" }, ticketHead(ticket), body);
  }
  const answer = h("div", { class: "stack" });
  // Mexer na resposta depois de a dar volta a pedi-la.
  for (const kind of ["input", "click"]) answer.addEventListener(kind, () => sure.set(null), true);
  const give = (given) => { sure.set(given); sure.focus(); };
  ({ choice: () => answer.append(pickList(ticket.options.map((text, i) => ({ key: String(i + 1), text, value: { choice: i } })), sure.set)),
    truefalse: () => answer.append(pickList(["Verdadeiro", "Falso"].map((text, i) => ({ key: String(i + 1), text, value: { value: i === 0 } })), sure.set)),
    short: () => drawShort(answer, give),
    shell: () => drawShell(answer, ticket, give),
    order: () => drawOrder(answer, ticket, give) })[ticket.type]();
  body.append(answer, h("p", { class: "muted small" }, "Responde e diz se tens a certeza. Errar com certeza traz a pergunta de volta amanhã."), sure.row);
  return h("article", { class: "card ticket enter" }, ticketHead(ticket), body);
}

const starNote = (star, xp) => h("p", { class: "notice" }, h("b", null, "★ Terceira estrela! "), star, ` +${xp} XP.`);

function drawSpacedFeedback(data) {
  const f = data.feedback, { report, ticket } = data;
  const next = () => go("spaced/next", { attempt: data.attempt });
  keys.Enter = next;
  return h("article", { class: "card ticket stamped" + (f.correct ? " enter" : " shake") },
    report ? reportHead(report) : h("div", { class: "head" }, h("span", { class: "muted small" }, firstLine(ticket.prompt))),
    h("div", { class: "stamp" + (f.correct ? "" : " bad") }, f.correct ? "AINDA SABES" : "A REVER"),
    h("div", { class: "body stack" },
      h("p", { class: "muted small" }, `Lição: ${data.lesson.title}. Respondeste ${f.sure ? "com certeza" : "na dúvida"}.`),
      report ? [h("p", null, f.line ? `Devolveste pela linha ${f.line}.` : "Aprovaste."), reportVerdict(report, f)]
        : [h("div", { class: "ruled " + (f.correct ? "good" : "bad") }, h("p", null, "Respondeste: " + f.given),
          f.correct_text && h("p", null, "Era: ", h("b", null, f.correct_text))),
        f.shell_result && h("pre", { class: "terminal" }, f.shell_result),
        f.why && h("div", { class: "ruled" }, h("h3", null, "Porquê"), h("p", null, f.why)),
        f.diagram && h("pre", { class: "diagram" }, f.diagram)],
      f.rule && h("div", { class: "ruled gold" }, h("h3", null, "Regra de ouro"), h("p", null, f.rule)),
      f.star && starNote("Lembraste-te ao fim deste tempo todo.", f.xp),
      f.rank_up && h("p", { class: "notice" }, "Subiste de cargo: " + f.rank_up),
      f.machine && h("p", { class: "notice" }, "Falta uma máquina desta lição para a terceira estrela. Podes abri-la no fim, ou noutro dia."),
      h("p", { class: "muted small" }, (f.counted ? "" : "Esta lição já tinha sido revista: desta vez não contou. ") + `Volta a ${dayOf(f.next)}` + (f.worth ? ", e já conta para a terceira estrela. ★" : ".")),
      h("div", null, h("button", { class: "primary", "data-focus": "", onclick: next },
        f.last ? "Fechar revisão" : "Próxima pergunta", " ", h("kbd", null, "Enter")))));
}

function drawSpacedEnd(data, leave) {
  const r = data.result, right = r.answers.filter((answer) => answer.correct).length;
  const more = r.next && r.next.due > 0;
  return h("div", { class: "stack" }, speech(data.speaker), h("div", { class: "card stack enter" },
    h("h1", null, r.won ? "Máquina arranjada" : "Revisão fechada"),
    r.won && starNote(r.won.lesson.title + ".", r.won.xp),
    r.won && r.won.rank_up && h("p", { class: "notice" }, "Subiste de cargo: " + r.won.rank_up),
    r.answers.length > 0 && h("p", null, `Acertaste ${right} de ${r.answers.length}.`, r.week_counted ? h("span", { class: "muted" }, "  Contou para a semana.") : ""),
    r.answers.length > 0 && h("ul", { class: "checks" }, r.answers.map((answer) => h("li", null,
      h("span", { class: answer.correct ? "" : "no" }, `${answer.correct ? "✔" : "✗"} ${answer.lesson.title}`),
      h("span", { class: "muted small" }, `  ${answer.star ? "★ " : ""}volta a ${dayOf(answer.next)}`)))),
    machineList(r.machines),
    h("div", { class: "row" }, h("button", { class: "primary", "data-focus": "", onclick: leave }, "Voltar ao início"),
      more && h("button", { onclick: () => go("spaced/open", {}) }, `Rever mais ${r.next.size}`))));
}

// --- raid ---------------------------------------------------------------------------------------------

const STATES = { unknown: "por ver", clean: "limpo", suspect: "suspeito", compromised: "comprometido", isolated: "isolado" };
const leaveRaid = () => go("raid/leave", {});

function drawRaidDraft(data) {
  const picked = new Set();
  const start = h("button", { class: "primary", disabled: true, onclick: () => go("raid/begin", { controls: [...picked] }) }, "Começar");
  const cards = data.controls.map((control, i) => {
    const button = h("button", { class: "control", "aria-pressed": "false", onclick: () => {
      if (picked.has(control.id)) picked.delete(control.id);
      else if (picked.size < data.pick) picked.add(control.id);
      else { toast(`Só levas ${data.pick}. Tira um primeiro.`); return; }
      button.setAttribute("aria-pressed", String(picked.has(control.id)));
      start.disabled = picked.size !== data.pick;
    } }, h("b", null, control.name, " ", h("kbd", null, String(i + 1))), h("span", { class: "muted small" }, control.text));
    keys[String(i + 1)] = () => button.click();
    return button;
  });
  return h("div", { class: "stack enter" }, speech(data.speaker), h("h1", null, data.title), h("p", null, data.briefing),
    h("div", { class: "card stack" }, h("h3", null, T("Perfil do atacante")), h("h2", null, data.profile.name),
      h("ul", null, data.profile.tactics.map((tactic) => h("li", null, tactic)))),
    h("h2", null, `Escolhe ${data.pick} ${T("controlos")}`), h("div", { class: "controls" }, cards),
    h("div", { class: "row" }, start, h("button", { class: "quiet", onclick: leaveRaid }, "Sair")));
}

function drawRaid(data) {
  if (data.finished) return drawRaidEnd(data);
  const act = async (id) => {
    const before = data.findings.length;
    const got = await request("raid/act", { action: id });
    if (!got) return;
    if (got.findings.length > before) raidTab = got.findings.length - 1;
    render(got);
  };
  if (raidTab === null || raidTab >= data.findings.length) raidTab = data.findings.length ? data.findings.length - 1 : null;
  const open = raidTab === null ? null : data.findings[raidTab];
  const recent = data.log.filter((entry) => entry.turn >= data.turn - 1);
  const evidence = h("div", { class: "card stack" }, h("h3", null, open ? `Evidência · turno ${open.turn}` : "Briefing"),
    data.findings.length > 1 && h("div", { class: "tabs" }, data.findings.map((finding, i) => h("button", { "aria-pressed": String(i === raidTab),
      onclick: () => { raidTab = i; render(data); } }, `T${finding.turn} ${finding.label}`))),
    open ? [h("h2", null, open.label), h("pre", { class: "terminal" }, open.evidence),
      h("div", { class: "ruled gold" }, h("h3", null, "Intel"), h("p", null, open.intel))] : h("p", null, data.briefing));
  const group = (title, kind) => h("div", { class: "options" }, h("h3", null, title),
    !data.actions.some((a) => a.kind === kind) && h("p", { class: "muted small" }, "Aparece aqui o que puderes fazer com o que descobrires."),
    data.actions.filter((a) => a.kind === kind).map((action) => h("button", { class: "option", disabled: action.status !== "available", onclick: () => act(action.id) },
      h("span", null, action.label), h("span", { class: "muted small mono" }, action.status === "used" ? "feito" : action.cost + " PA"))));
  return h("div", { class: "stack" },
    h("div", { class: "row spread" }, h("h1", null, data.title), h("div", { class: "row" },
      h("span", null, `Turno ${data.turn}/${data.turns}`),
      h("span", { "aria-label": plural(data.ap, "ponto de ação", "pontos de ação") }, "PA ", h("span", { class: "ap" }, "●".repeat(data.ap) + "○".repeat(data.ap_max - data.ap))),
      h("button", { class: "quiet", onclick: () => ask("Abandonar a simulação?", "Não fica guardada.", "Abandonar", leaveRaid) }, "Sair"))),
    network(data.devices),
    h("p", { class: "muted small" }, "Cada estado é o da última vez que o investigaste. Pode ter mudado entretanto."),
    h("div", { class: "raid" }, evidence, h("div", { class: "card stack" }, group("Investigar", "investigate"), group(T("Conter"), "contain"),
      h("button", { class: "primary", "data-focus": data.ap === 0 ? "" : null, onclick: () => go("raid/turn", {}) }, "Terminar turno"))),
    h("div", { class: "card log", "aria-live": "polite" }, h("h3", null, "Registo"),
      recent.length ? recent.map((entry) => h("p", { class: entry.source }, `T${entry.turn} · ${entry.text}`))
        : h("p", { class: "muted" }, data.turn === 1 ? T("O atacante age no fim de cada turno.") : T("Nada de novo na rede."))));
}

const network = (devices) => h("div", { class: "net" }, devices.map((device) =>
  h("div", { class: "device " + device.state }, device.name, h("small", null, T(T(STATES[device.state]))))));

function drawRaidEnd(data) {
  const s = data.summary;
  const moves = { advanced: "Avançou: ", delayed: "Atrasado: ", blocked: "Travado: " };
  const again = () => { raidTab = null; go("raid/draft", {}); };
  keys.Enter = again;
  return h("div", { class: "stack enter" },
    h("div", { class: "card stack" }, h("h1", null, s.label), h("p", null, `${T("Contra")}: ${data.profile}. Fim no turno ${data.turn} de ${data.turns}. Dano: ${s.damage}.`),
      s.losses.map((text) => h("p", { class: "small" }, "× " + text)),
      s.debt.length > 0 && h("div", { class: "ruled gold" }, h("h3", null, "Por resolver"), s.debt.map((text) => h("p", null, text))),
      h("div", { class: "ruled good" }, h("h3", null, "Melhor jogada"), h("p", null, s.best_play)),
      h("div", { class: "ruled " + (s.exposed ? "bad" : "") }, h("h3", null, T("Vulnerabilidade exposta")), h("p", null, s.weakness)),
      h("div", { class: "row" }, h("button", { class: "primary", "data-focus": "", onclick: again }, "Nova simulação"),
        h("button", { onclick: leaveRaid }, "Voltar ao início"))),
    h("h3", null, T("A rede como estava de facto")), network(data.devices),
    h("div", { class: "card" }, h("table", { class: "timeline" }, h("thead", null, h("tr", null, h("th", null, "Turno"), h("th", null, T("O atacante")), h("th", null, "O que viste"))),
      h("tbody", null, s.timeline.map((row) => h("tr", null, h("td", null, String(row.turn)), h("td", null, moves[row.move] + row.step),
        h("td", null, row.seen.length ? row.seen.join("; ") : "nada")))))),
    surveyBlock(s.survey, data.id));
}

// --- teclado ---------------------------------------------------------------------------------------------

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (!dialog.hidden) dialog.closeDialog();
    else if (!wiki.hidden) closeWiki();
    return;
  }
  if (!dialog.hidden) {
    if (event.key === "Tab") {               // o foco não sai do diálogo
      const buttons = [...dialog.querySelectorAll("button:not(:disabled)")];
      const at = buttons.indexOf(document.activeElement);
      event.preventDefault();
      buttons[(at + (event.shiftKey ? -1 : 1) + buttons.length) % buttons.length].focus();
    }
    return;
  }
  if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
  const target = event.target;
  // Numa caixa de texto só passam as teclas de função (F2, F4, F5, F8).
  if (target.matches("input, textarea") && !/^F\d$/.test(event.key)) return;
  if (event.key === "Enter" && target.closest("button, a, summary")) return;  // o próprio elemento trata
  const action = keys[event.key.length === 1 ? event.key.toLowerCase() : event.key];
  if (action && (wiki.hidden || /^(m|F\d)$/i.test(event.key))) { event.preventDefault(); action(); }
});

window.addEventListener("beforeunload", (event) => {
  if (unsaved && unsaved.dirty()) event.preventDefault();
});

go("hub");
