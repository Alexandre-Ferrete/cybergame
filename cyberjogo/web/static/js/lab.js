"use strict";
/* O laboratório: um terminal (xterm.js) ligado à máquina do ticket. */

/** A página não aceita estilos em linha (CSP). O xterm cria elementos <style>: aqui passam a folhas de
    estilo construídas, que a CSP permite. */
(() => {
  const create = document.createElement.bind(document);
  document.createElement = (name, options) => {
    if (String(name).toLowerCase() !== "style") return create(name, options);
    const node = create("xterm-style"), sheet = new CSSStyleSheet();
    node.hidden = true;
    document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
    Object.defineProperty(node, "sheet", { get: () => sheet });
    new MutationObserver(() => sheet.replaceSync(node.textContent))
      .observe(node, { childList: true, characterData: true, subtree: true });
    const remove = node.remove.bind(node);
    node.remove = () => {
      document.adoptedStyleSheets = document.adoptedStyleSheets.filter((item) => item !== sheet);
      remove();
    };
    return node;
  };
})();

/** O que um erro de JavaScript quer dizer, para quem nunca viu nenhum. O Chrome e o Firefox dizem-no de maneiras diferentes. */
const JS_ERRORS = [
  [/JSON input|is not valid JSON|JSON\.parse/, () => "Isto não é JSON. Se veio de um pedido, confirma o caminho. Se veio do localStorage, confirma se o guardaste com JSON.stringify."],
  [/await is only valid/, () => "O await só funciona dentro de uma função que comece por async."],
  [/(?:access|declaration) '(\S+)' before initialization/, (name) => `${name} é usado antes da linha que o cria. Se é um texto, faltam as aspas. Se já existia lá fora, tira o let ou o const desta linha.`],
  [/(\S+) is not defined/, (name) => `${name} não existe aqui. Confirma o nome letra a letra, com as maiúsculas. Se for texto, faltam as aspas. Se foi criado dentro de outras chavetas, só existe lá.`],
  [/properties of null|(?:is|of) null\b/, () => "O que está antes do ponto é null, ou seja, nada: o querySelector não o encontrou na página, ou ainda não estava guardado."],
  [/properties of undefined|is undefined\b/, () => "O que está antes do ponto ainda não tem valor nenhum."],
  [/(\S+\.(?:json|filter|map|forEach|find|includes|push|toLowerCase)) is not a function/, (name) => `${name} não se pode usar aqui. Ou o nome está mal escrito, ou o que está antes do ponto não é o que parece: pode faltar um await.`],
  [/(\S+) is not a function/, (name) => `${name} não é uma função. Confirma o nome, letra a letra. Se for uma lista, usa parênteses retos: [0].`],
  [/(\S+) is not iterable/, (name) => `${name} não é uma lista, e o for só percorre listas.`],
  [/Assignment to constant variable|invalid assignment to const/, () => "Uma const não muda de valor. Para mudar, cria-se com let."],
  [/Identifier '(.+)' has already been declared|redeclaration of \S+ (\S+)/, (one, other) => `${one || other} já foi criado. O const e o let só se escrevem da primeira vez.`],
  [/Missing initializer in const|missing = in const/, () => "Uma const precisa logo de um valor: falta o sinal = e o que vem a seguir."],
  [/Missing catch|missing catch/, () => "Um try precisa sempre de um catch { } a seguir à sua chaveta."],
  [/Illegal return|return not in function/, () => "O return só se usa dentro de uma função. Confirma onde fecham as chavetas."],
  [/missing \) after argument list/, () => "Falta um ) no fim, as aspas à volta de um texto, ou um + ou uma vírgula entre duas coisas."],
  [/Unterminated template/, () => "Há uma crase ` por fechar."],
  [/Unexpected end of input|missing } /, () => "O ficheiro acaba a meio. Algures, talvez mais acima, falta fechar uma chaveta }, um ) ou um ]."],
  [/Unexpected token 'export'/, () => "Aqui não é preciso export: tira essa palavra."],
  [/Invalid left-hand side|invalid assignment left/, () => "À esquerda do = só pode estar onde se guarda: um nome, ou .textContent quando é na página."],
  [/parameter 2 is not of type|Argument 2 (?:is not an object|does not implement)/, () => "A função vai sem aspas e sem parênteses: só o nome dela."],
  [/Unexpected token 'else'|got keyword 'else'/, () => "Antes do else falta a chaveta } que fecha o if."],
  [/Unexpected token ';'|got ';'/, () => "Antes do ; falta qualquer coisa: um ) ou um ]. Para chamar uma função, escreve-se só o nome dela, sem a palavra function."],
  [/Unexpected token '\)'|got '\)'/, () => "Há um ) a mais, ou falta alguma coisa antes dele."],
  [/Unexpected token '}'|got '}'/, () => "Há uma chaveta } a mais, ou falta alguma coisa antes dela."],
  [/Invalid or unexpected token|string literal contains|unterminated string/i, () => "Há umas aspas por fechar, ou um sinal que não devia estar aqui."],
  [/Unexpected (?:identifier|string|number)|unexpected token/i, () => "Falta alguma coisa antes disto: umas aspas, um +, uma vírgula ou um parêntese. E const, let e function escrevem-se em minúsculas."],
  [/Failed to fetch|NetworkError/, () => "O pedido não chegou a ter resposta."],
];

const IN_ENGLISH = "Os tipos escrevem-se em inglês: string é texto, number é número, boolean é verdadeiro ou falso.";
const TYPE_NAMES = new Map(["texto", "text", "número", "numero", "booleano", "boleano"].map((name) => [name, IN_ENGLISH]));
/** O mesmo para os erros de tipos: o número é o do TypeScript, e a frase inglesa traz os nomes entre plicas. */
const TS_ERRORS = {
  1005: (...n) => /^[;,]$/.test(n[0]) ? "" : `Falta ${n[0]}, aqui ou um pouco antes.`,
  1108: () => "Este return ficou fora de uma função. Conta as chavetas.",
  1117: () => "Esta informação está repetida na mesma ficha.",
  1155: () => "Uma const precisa logo de um valor: = e o que lá fica.",
  1308: () => "O await só se usa dentro de uma função async.",
  1345: () => "Isto não devolve nada, e por isso não serve de pergunta.",
  1434: () => "Esta palavra está fora do sítio. Vê as maiúsculas, e as aspas se for um texto.",
  1435: (...n) => `Isto não está bem escrito. Não será ${n[0]}?`,
  2454: (...n) => `${n[0]} ainda não tem valor. Dá-lhe um quando o crias.`,
  2488: (...n) => `${n[0]} é uma coisa só, e aqui pede-se uma lista. O tipo de uma lista leva [] no fim.`,
  2678: (...n) => `Este case nunca acontece: ${n[0]} não é um dos valores de ${n[1]}.`,
  2322: (...n) => `Aqui só cabe ${n[1]}, e isto é ${n[0]}.`,
  2345: (...n) => `A função pede ${n[1]}, e recebe ${n[0]}.`,
  2339: (...n) => n[1] === "object" || n[1] === "{}" ? `Ainda não se sabe se tem ${n[0]}. Antes, na mesma pergunta, confirma-o: "${n[0]}" in, o nome do valor, e &&.` : `Não há ${n[0]} em ${n[1]}. Confirma o nome, ou junta-o ao tipo.`,
  2551: (...n) => `Não há ${n[0]} em ${n[1]}. Não será ${n[2]}?`,
  2304: (...n) => TYPE_NAMES.get(n[0].toLowerCase()) || `${n[0]} não existe aqui. Confirma o nome, com as maiúsculas. Se é um texto, faltam as aspas.`,
  2552: (...n) => TYPE_NAMES.get(n[0].toLowerCase()) || `${n[0]} não existe aqui. Não será ${n[1]}?`,
  2820: (...n) => `Aqui só cabe ${n[1]}, e isto é ${n[0]}. Não será ${n[2]}?`,
  7006: (...n) => `Falta dizer o tipo de ${n[0]}: a seguir ao nome, dois pontos e o tipo.`,
  7034: (...n) => `Falta dizer o tipo de ${n[0]}: a seguir ao nome, dois pontos e o tipo.`,
  7005: (...n) => `Falta dizer o tipo de ${n[0]}: a seguir ao nome, dois pontos e o tipo.`,
  2741: (...n) => `Falta ${n[0]}, que é obrigatório em ${n[2]}.`,
  2739: (...n) => `Faltam informações obrigatórias em ${n[1]}.`,
  2353: (...n) => `${n[0]} está a mais: não existe em ${n[1]}.`,
  2561: (...n) => `${n[0]} não existe em ${n[1]}. Não será ${n[2]}?`,
  2531: () => "O que está antes do ponto pode ser null. Confirma-o com um if antes de o usar.",
  2532: () => "Isto pode ser undefined. Confirma-o com um if antes de o usar.",
  18047: (...n) => `${n[0]} pode ser null. Confirma-o com um if antes de o usar. Se já tens o if, vê os três sinais de igual e o return lá dentro.`,
  18048: (...n) => `${n[0]} pode ser undefined. Confirma-o com um if antes de o usar. Se já tens o if, vê os três sinais de igual e o return lá dentro.`,
  18049: (...n) => `${n[0]} pode não existir. Confirma-o com um if antes de o usar.`,
  18046: (...n) => `Ainda não se sabe o que é ${n[0]}. Confirma-o com um if antes de o usar.`,
  2366: () => "Há um caso em que a função acaba sem devolver nada. Falta tratar um caso, ou deixar o último return sem if.",
  2355: () => "A função promete devolver um valor, e não tem nenhum return.",
  7030: () => "Há um caso em que a função acaba sem devolver nada. Falta tratar um caso, ou deixar o último return sem if.",
  2367: (...n) => `Isto nunca pode ser verdade: compara ${n[0]} com ${n[1]}.`,
  2554: () => "A função recebe valores a mais ou a menos.",
  2588: (...n) => `${n[0]} é uma const, e não muda de valor.`,
  2362: () => "Nesta conta, o que está à esquerda não é um número.",
  2363: () => "Nesta conta, o que está à direita não é um número.",
  2365: (...n) => `O ${n[0]} não se pode usar entre ${n[1]} e ${n[2]}.`,
  2451: (...n) => `${n[0]} já foi criado. O const e o let só se escrevem da primeira vez.`,
  2693: (...n) => `${n[0]} é um tipo, e aqui pede-se um valor.`,
  2749: (...n) => `${n[0]} é um valor, e aqui pede-se um tipo.`,
};
const explainType = ({ code, text }) => {
  const names = [...text.split("\n")[0].matchAll(/'((?:[^']|'(?=\w))*)'/g)].map((found) => found[1]);
  const missing = "\0", said = TS_ERRORS[code]?.(...names, missing, missing, missing) || missing;    // a frase inglesa pode trazer menos nomes do que esta pede
  if (said.includes(missing) && code < 2000) return "Isto não está bem escrito. Procura nesta linha, ou no fim da de cima, um sinal a mais ou a menos. Um texto leva aspas.";
  return said.includes(missing) ? "Os tipos não batem certo aqui. O original, em inglês, é este:" : said;
};

/** O que a página escreve na consola e os erros que dá, por baixo dela. Só se aceitam recados dela (web/preview.py). */
function pageConsole(frame, address) {
  const lines = h("div", { class: "console-lines", role: "log" }), types = h("div", { class: "console-lines", role: "status" });
  const node = h("div", { class: "page-console", hidden: true }, h("h4", null, "Consola"), types, lines);
  let typed = null;                              // em TypeScript, a lista dos erros de tipos; em JavaScript, null
  const tidy = () => { node.hidden = !lines.childElementCount && !types.childElementCount; };
  const type = (found) => {
    if (JSON.stringify(found) === JSON.stringify(typed)) return;
    typed = found;
    types.replaceChildren(...(found || []).map((one) => h("p", { class: "bad" }, h("strong", null, `Tipos, linha ${one.line}: `), h("span", null, explainType(one)), h("code", { class: "muted small" }, one.text))));
    tidy();
  };
  const hear = ({ source, origin, data }) => {
    if (source !== frame.contentWindow || origin + "/" !== address() || typeof data?.consola !== "string") return;
    const text = String(data.texto).slice(0, 500), [file, line] = String(data.onde).slice(0, 100).split(":");
    if (lines.childElementCount > 130) return;     // a página pode mandar as que quiser
    if (data.consola === "inicio") { lines.replaceChildren(); tidy(); return; }
    let shown;
    if (data.consola === "falta") shown = [h("span", null, `Não encontrei ${text}. Confirma o nome e a pasta.`)];
    else if (data.consola === "fora") shown = [h("span", null, `${text} vem de fora do site. Aqui, a página só usa os ficheiros dela.`)];
    else if (data.consola === "erro") {
      const known = JS_ERRORS.map(([pattern, tell]) => { const found = pattern.exec(text); return found && tell(...found.slice(1)); }).find(Boolean);
      shown = [h("strong", null, line ? `${typed ? file.replace("app.js", "app.ts") : file}, linha ${line}: ` : ""), h("span", null, known || "Há um erro aqui. O original, em inglês, é este:"), h("code", { class: "muted small" }, text)];
    } else shown = [h("code", null, text)];
    lines.append(h("p", { class: data.consola === "log" ? "" : "bad" }, ...shown));
    node.hidden = false;
    lines.scrollTop = lines.scrollHeight;
  };
  addEventListener("message", hear);
  return { node, type, stop: () => removeEventListener("message", hear) };
}

/** A página do jogador ao vivo. Vem de outra porta (web/preview.py): aqui só se sabe o endereço dela e quando mudou. */
function pagePanel(attempt, here, lost) {
  const frame = h("iframe", { title: "A tua página", sandbox: "allow-scripts allow-same-origin allow-forms allow-modals", referrerpolicy: "no-referrer" });
  const stage = h("div", { class: "page-stage" }, frame), note = h("span", { class: "muted small", role: "status" });
  const apart = h("a", { class: "small", target: "_blank", rel: "noopener noreferrer" }, "À parte");
  const printed = pageConsole(frame, () => address);
  let address = "", path = "/", stamp = "", running = false, viewport = true, failed = 0;
  // A página tem a largura de um ecrã a sério e encolhe-se para caber no painel. Sem viewport, um telemóvel finge ter 980.
  const fit = () => {
    const phone = stage.classList.contains("phone"), room = stage.clientWidth, shown = phone ? Math.min(375, room) : room;
    const width = phone ? (viewport ? shown : 980) : Math.max(900, room), scale = shown / width;
    Object.assign(frame.style, { width: width + "px", height: stage.clientHeight / scale + "px", left: (room - shown) / 2 + "px", transform: `scale(${scale})` });
  };
  new ResizeObserver(fit).observe(stage);
  const show = () => { frame.src = address + path.slice(1); };
  const sizes = [["Computador", ""], ["Telemóvel", "phone"]].map(([label, name]) => h("button", { class: "small", "aria-pressed": String(!name), onclick: (event) => {
    stage.className = "page-stage " + name;
    fit();
    sizes.forEach((button) => button.setAttribute("aria-pressed", String(button === event.target)));
  } }, label));
  const dark = h("button", { class: "small", "aria-pressed": "false", onclick: () => {
    dark.setAttribute("aria-pressed", String(frame.classList.toggle("dark")));
  } }, "Modo escuro");
  const watch = async () => {                 // vê se algum ficheiro mudou; o VS Code grava sozinho, e a página atualiza-se
    if (running) return;
    running = true;
    while (here()) {
      if (!document.hidden) {
        try {
          const got = await api("lab/page", { attempt });
          if (!here()) break;
          // Os cookies não separam portas: com o VS Code no nome do jogo e a página no outro, ela não lhe lê o token.
          if (location.hostname === "127.0.0.1") got.address = got.address.replace("//127.0.0.1:", "//localhost:");
          const changed = got.stamp !== stamp || got.address !== address;
          ({ stamp, address, path, viewport } = got);
          printed.type(got.types);
          apart.href = address + path.slice(1);
          fit();
          if (changed) show();
          note.textContent = "";
          failed = 0;
        } catch (error) {
          note.textContent = "À espera da máquina…";
          if (++failed === 3 && here()) { lost(error.message); break; }
        }
      }
      await new Promise((done) => setTimeout(done, 1500));
    }
    running = false;
    if (!here()) printed.stop();
  };
  return { watch, node: h("section", { class: "page-panel", "aria-label": "A tua página" },
    h("div", { class: "row page-bar" }, h("h3", null, "Página"), sizes, dark, h("button", { class: "small", "aria-label": "Recarregar", title: "Recarregar", onclick: () => address && show() }, "↻"),
      h("button", { class: "small", onclick: () => { path = "/"; if (address) show(); } }, "Início"),
      apart, note), stage, printed.node) };
}

function drawLab(body, data) {
  const attempt = data.attempt;
  const { hints, example, buttons } = practiceTools(body, data);
  const goals = h("ul", { class: "goals", "aria-live": "polite" });
  const paint = (passed) => goals.replaceChildren(...data.ticket.goals.map((name, i) =>
    h("li", { class: passed && passed[i] ? "ok" : passed ? "no" : "" },
      h("span", { "aria-hidden": "true" }, passed && passed[i] ? "✔" : "○"), h("span", null, name))));
  paint(null);
  const screen = h("div", { class: "lab-screen" });
  const cover = h("div", { class: "lab-cover stack" }, h("p", { class: "muted" }, "A ligar a máquina…"));
  const status = h("span", { class: "muted small", role: "status" });
  let term = null, fit = null, alive = true, reading = 0, pending = "", sending = false;
  const here = () => alive && screen.isConnected;

  const page = data.ticket.page ? pagePanel(attempt, here, (why) => say(why, "Ligar outra vez", () => open(false))) : null;
  const code = page && h("iframe", { class: "code", title: "VS Code", allow: "clipboard-read; clipboard-write", referrerpolicy: "no-referrer",
    sandbox: "allow-scripts allow-same-origin allow-forms allow-modals allow-popups allow-downloads" });   // em Front end, em vez do terminal
  if (code) screen.append(code);
  const showCode = ({ port, token, file }) => {
    const host = `${location.hostname}:${port}`, folder = "/home/ops/site";
    const query = new URLSearchParams({ tkn: token, folder });
    if (file) query.set("payload", JSON.stringify([["openFile", `vscode-remote://${host}${folder}/${file}`]]));
    code.src = `http://${host}/?${query}`;
  };
  const ask4 = (path, more) => api("lab/" + path, { attempt, ...more });
  const send = async (text) => {              // um pedido de cada vez; o que se escreve entretanto segue junto
    pending += text;
    if (sending) return;
    sending = true;
    try {
      while (pending && here()) {
        const chunk = pending.slice(0, 10000);
        pending = pending.slice(chunk.length);
        await ask4("write", { text: chunk });
      }
    } catch (error) {
      pending = "";
      if (here()) status.textContent = error.message;
    } finally { sending = false; }
  };
  const say = (text, label, action) => {
    cover.replaceChildren(h("p", null, text), label ? h("div", null, h("button", { class: "primary", onclick: action }, label)) : "");
    cover.hidden = false;
  };

  const read = async () => {
    const mine = ++reading;
    let position = 0;
    while (here() && mine === reading) {
      let got;
      try { got = await ask4("read", { position }); }
      catch (error) {
        if (here() && mine === reading) say(error.message, "Ligar outra vez", () => open(false));
        return;
      }
      if (!here() || mine !== reading) return;
      if (got.text) term.write(got.text);
      position = got.position;
      if (got.closed) { say("O terminal fechou-se. O que fizeste na máquina continua lá.", "Abrir outro", () => open(false)); return; }
    }
  };

  const sized = () => ({ columns: Math.max(20, term.cols), rows: Math.max(5, term.rows) });

  const open = async (fresh) => {
    if (!here()) return;
    reading++;
    cover.replaceChildren(h("p", { class: "muted" }, fresh ? "A montar uma máquina nova…" : "A ligar a máquina…"));
    cover.hidden = false;
    if (term) fit.fit();
    if (code) code.src = "about:blank";         // o VS Code da máquina anterior ficava a tentar ligar-se
    let got;
    const size = term && sized();
    try { got = await ask4("open", { ...(size || { columns: 80, rows: 24 }), fresh }); }
    catch (error) { if (here()) say(error.message, "Tentar outra vez", () => open(fresh)); return; }
    if (!here()) return;
    if (got.status === "build") return say(got.message, "Preparar a máquina", prepare);
    if (got.status !== "ready") {
      say(got.message, "Já está, tentar outra vez", () => open(false));
      cover.append(h("p", { class: "small muted" }, "Os passos estão no README, na secção Docker. O progresso fica guardado."));
      return;
    }
    cover.hidden = true;
    if (page) { showCode(got.editor); page.watch(); return; }
    term.reset();
    // A letra pode ter carregado enquanto a máquina abria: o tamanho que ela recebeu já não é o do ecrã.
    if (JSON.stringify(size) !== JSON.stringify(sized())) ask4("resize", sized()).catch(() => {});
    term.focus();
    read();
  };

  const prepare = async () => {
    cover.replaceChildren(h("p", null, "A preparar a máquina. Pode demorar alguns minutos, e só acontece uma vez."), h("div", { class: "busy-line" }));
    try { await ask4("prepare"); }
    catch (error) { if (here()) say(error.message, "Tentar outra vez", prepare); return; }
    open(false);
  };

  let failures = 0;
  const check = async () => {
    if (busy) return;
    run.disabled = true;
    status.textContent = "A ver o estado da máquina…";
    if (page) await new Promise((done) => setTimeout(done, 700));   // o VS Code grava um instante depois da última letra
    const got = await request("lab/check", { attempt });
    run.disabled = false;
    status.textContent = "";
    if (!got) return;
    if (got.phase !== "ticket") return render(got);
    paint(got.goals);
    const missing = got.goals.filter((ok) => !ok).length;
    status.textContent = missing === 1 ? "Falta um objetivo." : `Faltam ${missing} objetivos.`;
    if (got.note) status.textContent += " " + got.note;
    if (++failures >= 3) status.textContent += " Se estragaste alguma coisa sem volta, Recomeçar dá-te a máquina como estava.";
    if (term) term.focus();
  };

  const run = h("button", { class: "primary", onclick: check }, "Verificar ", !page && h("kbd", null, "F5"));   // dentro do VS Code, as teclas são dele
  const again = h("button", { onclick: () => ask("Recomeçar a máquina?", "Perdes o que fizeste nesta máquina e volta tudo ao início.",
    "Recomeçar", () => { paint(null); open(true); }) }, "Recomeçar");
  keys.F5 = check;
  if (!page) keys.F6 = () => (document.activeElement && screen.contains(document.activeElement) ? run : term).focus();   // o Tab é da linha de comandos
  body.append(h("div", { class: page ? "lab with-code" : "lab" }, h("div", { class: "stack lab-main" }, h("div", { class: "lab-frame" }, screen, cover), example),
    h("div", { class: "stack lab-side" }, ...(page
      ? [page.node, h("div", { class: "row" }, run, again, buttons), status, hints, h("h3", null, "Objetivos"), goals]   // Verificar fica à vista, por muitos objetivos que haja
      : [h("h3", null, "Objetivos"), goals, h("div", { class: "row" }, run, again, buttons), status]),
      page ? h("p", { class: "muted small" }, "O VS Code grava sozinho.") : h("p", { class: "muted small" }, h("kbd", null, "F6"), " leva-te do terminal para estes botões, e de volta. Ficou presa? ", h("kbd", null, "Ctrl+C"), ". A seta para cima repete a última ordem, e ", h("kbd", null, "Tab"), " completa os nomes."), !page && hints)));

  // O xterm precisa de já estar na página para medir as letras.
  requestAnimationFrame(() => {
    if (!here()) return;
    // O ecrã fica com o que sobra por baixo do pedido: mais alto, o browser descia até ele e escondia o pedido, ou o fundo do nano ficava por ver.
    const box = body.querySelector(".lab");
    box.style.setProperty("--topo", `${Math.round(box.getBoundingClientRect().top + window.scrollY)}px`);
    if (page) {
      open(false);
      return;
    }
    term = new Terminal({ fontFamily: '"JetBrains Mono", "Cascadia Mono", Consolas, Menlo, monospace', fontSize: 14, cursorBlink: true,
      scrollback: 3000, screenReaderMode: false,
      theme: { background: "#0b1220", foreground: "#e2e8f0", cursor: "#38bdf8", selectionBackground: "#334155",
        green: "#10b981", yellow: "#f59e0b", red: "#ef4444", blue: "#38bdf8", brightBlue: "#7dd3fc", brightGreen: "#34d399" } });
    fit = new FitAddon.FitAddon();
    term.loadAddon(fit);
    term.open(screen);
    // F2, F5, F6 e F8 são do jogo. Ctrl+Shift+C copia a seleção.
    term.attachCustomKeyEventHandler((event) => {
      if (/^F[2568]$/.test(event.key)) return false;
      if (event.ctrlKey && event.shiftKey && event.code === "KeyC") {
        if (event.type === "keydown") { event.preventDefault(); navigator.clipboard.writeText(term.getSelection()); }
        return false;
      }
      return !(event.ctrlKey && event.shiftKey && event.code === "KeyV");
    });
    term.onData(send);
    let timer = 0;
    new ResizeObserver(() => {
      if (!here()) { alive = false; term.dispose(); return; }
      clearTimeout(timer);
      timer = setTimeout(() => {
        const before = [term.cols, term.rows].join();
        fit.fit();
        if (before !== [term.cols, term.rows].join() && cover.hidden) {
          ask4("resize", sized()).catch(() => {});
        }
      }, 120);
    }).observe(screen);
    open(false);
  });
}
