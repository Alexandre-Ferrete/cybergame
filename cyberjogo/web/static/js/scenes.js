"use strict";
/* Peças partilhadas pela página inicial e pelas áreas: criar elementos, barras e as cenas em imagens.
   Todo o texto entra com textContent (nunca innerHTML). */

function h(tag, props, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

/** O cargo no feminino, para quem escolheu esse sexo. */
const FEMININE = { "Estagiário": "Estagiária", "Operador": "Operadora", "Arquiteto": "Arquiteta" };
const jobTitle = (name, sex) => (sex === "feminino" && name ? name.replace(/^\S+/, (word) => FEMININE[word] || word) : name);

/** Um comando curto com hífen, como txt-record=..., não se parte a meio da linha. */
function unbroken(text) {
  return text.split(/(\S*-\S*)/).map((part, i) => (i % 2 && part.length <= 40 ? h("span", { class: "unbroken" }, part) : part));
}

/** Um texto do manual. No resumo, cada linha é uma entrada: o termo antes dos dois pontos fica em destaque,
    salvo se antes deles já houver uma frase acabada, ou se for código (const n: number).
    Num boss, cada lição anterior traz também as suas fichas, que guardam os espaços (um YAML sem eles não serve). */
function manualText(entry) {
  if (!/^(Resumo$|Nível )/.test(entry.title)) return h("p", { class: "prose" }, entry.text);
  const facts = h("ul", { class: "facts" }, entry.text.split("\n").filter((line) => line.trim()).map((line) => {
    const [, term, rest] = line.match(/^((?:(?!\. ).){1,60}?): (.+)$/) || [];
    return h("li", null, term && !/^(?:const|let|type|function) |[={?]/.test(term) ? [h("strong", null, term), ": ", unbroken(rest)] : unbroken(line));
  }));
  return [facts, (entry.cards || []).map((card) => [h("h4", null, card.title), h("p", { class: "prose" }, card.text)])];
}

function bar(value) {
  const fill = h("i");
  fill.style.setProperty("--v", Math.max(0, Math.min(1, value)));
  return h("div", { class: "bar" }, fill);
}

function drawScene(scene) {
  return h("section", { class: "stack" }, h("div", null, h("h2", null, scene.title), h("p", null, scene.text)),
    SCENES[scene.kind](scene));
}

const sceneNote = (item) => item.note && h("span", { class: "note" }, item.note);
const tiles = (tag, kind) => (scene) => h(tag, { class: "scene " + kind }, scene.items.map((item) =>
  h(tag === "ol" ? "li" : "div", { class: "tile " + item.tone }, h("b", null, item.label), sceneNote(item))));
const SCENES = {
  terminal: (scene) => h("div", { class: "scene terminal" }, scene.items.map((item) => h("div", null,
    h("pre", null, h("span", { class: "ps" }, scene.prompt + " "), item.label),
    item.output && h("pre", { class: "output" }, item.output), sceneNote(item)))),
  file: (scene) => h("div", { class: "scene terminal file" }, scene.items.map((item) =>
    h("div", { class: "line " + item.tone }, h("pre", null, item.label || " "), sceneNote(item)))),
  flow: tiles("ol", "flow"),
  parts: tiles("div", "parts"),
  compare: tiles("div", "compare"),
};
