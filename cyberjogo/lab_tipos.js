// Vai para dentro da máquina com os exercícios de TypeScript (liga-ts, em lab.py), sem obrigar a refazer a imagem:
// usa o Node e o TypeScript que o VS Code já traz.
//   node tipos.js vigia              a cada gravação de app.ts, faz app.js e escreve os erros de tipos em ERROS
//   node tipos.js faz                faz app.js, uma vez
//   node tipos.js confere [regra…]   sai com 1 se app.ts, com o TypeScript da entrada a seguir, tiver erros de tipos
const fs = require("fs"), path = require("path"), { stripTypeScriptTypes } = require("module");
const ts = require("/opt/vscode/extensions/node_modules/typescript/lib/typescript.js");
const SITE = "/home/ops/site/", SOURCE = SITE + "app.ts", ERROS = "/tmp/tipos.json";
const OPTIONS = { strict: true, noEmit: true, skipLibCheck: true, target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext, moduleDetection: ts.ModuleDetectionKind.Force,
  lib: ["lib.es2022.d.ts", "lib.dom.d.ts", "lib.dom.iterable.d.ts"], types: [] };
let text = "", version = 0;
const service = ts.createLanguageService({
  getCompilationSettings: () => OPTIONS, getScriptFileNames: () => [SOURCE], getScriptVersion: (name) => name === SOURCE ? String(version) : "1",
  getScriptSnapshot: (name) => name === SOURCE ? ts.ScriptSnapshot.fromString(text) : ts.sys.fileExists(name) ? ts.ScriptSnapshot.fromString(ts.sys.readFile(name)) : undefined,
  getCurrentDirectory: () => SITE, getDefaultLibFileName: ts.getDefaultLibFilePath, fileExists: ts.sys.fileExists, readFile: ts.sys.readFile,
});
const read = () => { try { return fs.readFileSync(SOURCE, "utf8"); } catch { return ""; } };
const check = (code) => {
  text = code; version++;
  const syntax = service.getSyntacticDiagnostics(SOURCE), all = syntax.length ? syntax : service.getSemanticDiagnostics(SOURCE);
  return all.map(({ start = 0, code, messageText }) => ({ line: ts.getLineAndCharacterOfPosition(service.getProgram().getSourceFile(SOURCE), start).line + 1, code, text: ts.flattenDiagnosticMessageText(messageText, "\n").slice(0, 400) }));
};
const write = (file, content) => { fs.writeFileSync(file + ".novo", content); fs.renameSync(file + ".novo", file); };
let made = "";
const built = () => { try { return fs.readFileSync(SITE + "app.js", "utf8"); } catch { return null; } };
const make = (code) => {
  try { made = stripTypeScriptTypes(code); }                       // troca os tipos por espaços: as linhas ficam com o mesmo número
  catch {
    const done = ts.transpileModule(code, { reportDiagnostics: true, compilerOptions: { target: OPTIONS.target } });     // um enum, por exemplo; as linhas mudam
    made = done.diagnostics.length ? "// app.ts tem um erro de escrita: a consola diz a linha.\n" : done.outputText;
  }
  const file = SITE + "app.js";
  if (built() !== made) { fs.writeFileSync("/tmp/app.js", made); fs.copyFileSync("/tmp/app.js", file); }
};
// Os atalhos que calam o TypeScript em vez de lhe responder.
const RULES = {
  any: "any cala o TypeScript nessa linha. Escreve o tipo certo.",
  exclamacao: "o ! promete que o valor existe, sem o confirmar. Usa um if.",
  grande: "o tipo escreve-se em minúsculas: number, string, boolean.",
  as: "as manda o TypeScript acreditar em ti, sem confirmar nada. Tira-o.",
};
const shortcut = (code, rules) => {
  const file = ts.createSourceFile(SOURCE, code, ts.ScriptTarget.ES2022, true); let found = null;
  const at = (start, rule) => { found ||= [ts.getLineAndCharacterOfPosition(file, start).line + 1, rule]; };
  const visit = (node) => {
    if (node.kind === ts.SyntaxKind.AnyKeyword) at(node.getStart(), RULES.any);
    if (ts.isTypeReferenceNode(node) && /^(?:Number|String|Boolean)$/.test(node.typeName.getText())) at(node.getStart(), RULES.grande);
    if (rules.includes("exclamacao") && ts.isNonNullExpression(node)) at(node.getStart(), RULES.exclamacao);
    if (rules.includes("as") && (ts.isAsExpression(node) || ts.isTypeAssertionExpression(node)) && node.type.getText() !== "const") at(node.getStart(), RULES.as);
    ts.forEachChild(node, visit);
  };
  visit(file);
  const comment = /(?:\/\/|\/\*)\s*(@ts-(?:ignore|nocheck|expect-error))/.exec(code);
  if (comment) at(comment.index, comment[1] + " cala o TypeScript em vez de lhe responder. Tira esse comentário.");
  return found;
};
const [, , mode, ...rules] = process.argv;
if (mode === "faz") make(read());
if (mode === "confere") {
  const code = read(), extra = fs.readFileSync(0, "utf8"), found = shortcut(code, rules);
  if (!code.trim()) { console.log("nota: app.ts não está em site, ou está vazio. Se o perdeste, recomeça a máquina."); process.exit(1); }
  const own = extra.trim() ? null : check(code)[0];               // com mais código, só interessa o que esse código diz: os erros do jogador já têm o seu objetivo
  if (found?.[1] === RULES.grande) { console.log(`nota: Em app.ts, na linha ${found[0]}, ${found[1]}`); process.exit(1); }
  if (own) { console.log(`nota: app.ts tem um erro de tipos na linha ${own.line}. A consola, por baixo da página, explica-o.`); process.exit(1); }
  if (found && !extra.trim()) { console.log(`nota: Em app.ts, na linha ${found[0]}, ${found[1]}`); process.exit(1); }
  const start = code.split("\n").length + 1;
  const wrong = extra.trim() ? check(code + "\n;{\n" + extra + "\n}").filter((one) => one.line > start || one.code < 2000) : [];
  if (wrong.length) { console.error(wrong); process.exit(1); }
}
if (mode === "vigia") {
  let last = null;
  const look = () => {
    const code = read();
    if (code === last && built() === made) return;
    last = code;
    try { make(code); write(ERROS, JSON.stringify(check(code).slice(0, 20))); } catch (error) { console.error(error); }
  };
  look(); setInterval(look, 250);
}
