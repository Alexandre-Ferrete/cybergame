"""Corre ao construir a imagem: deixa o VS Code só com o que os exercícios usam e sem nada que procure a internet."""

import json
import shutil
import sys
from pathlib import Path

KEEP = set("css css-language-features emmet git-base html html-language-features javascript json json-language-features markdown-basics merge-conflict node_modules "
           "references-view search-result shellscript theme-defaults theme-seti typescript-basics typescript-language-features xml".split())
# O que o jogador encontra; pode mudar tudo nas definições.
DEFAULTS = {
    # Fica o que se escreve: a fechar etiquetas e aspas sozinho, estragava o que um principiante escreve devagar ou corrige.
    "editor.acceptSuggestionOnCommitCharacter": False, "editor.acceptSuggestionOnEnter": "off", "editor.autoClosingBrackets": "never",
    "editor.autoClosingQuotes": "never", "editor.autoSurround": "never", "emmet.showExpandedAbbreviation": "never",
    "editor.wordBasedSuggestions": "off", "html.autoClosingTags": False, "html.autoCreateQuotes": False,
    "chat.disableAIFeatures": True, "editor.minimap.enabled": False, "editor.tabSize": 2, "editor.wordWrap": "on", "extensions.ignoreRecommendations": True,
    "files.autoSave": "afterDelay", "files.autoSaveDelay": 300, "files.hotExit": "off", "git.enabled": False, "telemetry.telemetryLevel": "off",
    "terminal.integrated.defaultProfile.linux": "bash", "update.mode": "none", "window.commandCenter": False, "workbench.editor.restoreEditors": False, "workbench.editor.restoreViewState": False,
    "workbench.colorTheme": "Default Dark Modern",
    "workbench.enableExperiments": False, "workbench.layoutControl.enabled": False, "workbench.secondarySideBar.defaultVisibility": "hidden",
    "workbench.startupEditor": "none", "workbench.tips.enabled": False,
}
OUTSIDE = ("extensionsGallery", "nlsCoreBaseUrl", "configBasedExtensionTips", "extensionTips", "defaultChatAgent", "linkProtectionTrustedDomains")

folder = Path(sys.argv[1])
for extension in (folder / "extensions").iterdir():
    if extension.name not in KEEP:
        shutil.rmtree(extension) if extension.is_dir() else extension.unlink()

product = json.loads((folder / "product.json").read_text("utf-8"))
for name in OUTSIDE:
    product.pop(name, None)
product["builtInExtensions"] = []
(folder / "product.json").write_text(json.dumps(product), "utf-8")



def patch(name: str, *changes: tuple[str, str]) -> None:
    """Troca texto num ficheiro do VS Code, e para a construção se ele tiver mudado por dentro."""
    path = folder / "out" / name
    text = path.read_text("utf-8")
    for old, new in changes:
        if text.count(old) != 1:
            sys.exit(f"Este VS Code mudou por dentro: {name} tem {text.count(old)} vezes {old!r}.")
        text = text.replace(old, new)
    path.write_text(text, "utf-8")


# A loja também vem escrita no código. Sem ela, e com esta política, o browser do jogador não pede nada para fora.
STORE = ("extensionsGallery:{serviceUrl:", "semLoja:{serviceUrl:")
TRUST = 'enableWorkspaceTrust:!this.f.args["disable-workspace-trust"],'
WORKBENCH = "vs/code/browser/workbench/"
patch("server-main.js", STORE, (TRUST, TRUST + "configurationDefaults:" + json.dumps(DEFAULTS) + ","),
      ("connect-src 'self' ws: wss: https:;", "connect-src 'self' ws://localhost:* ws://127.0.0.1:*;"),
      ("frame-src 'self' https://*.vscode-cdn.net data:;", "frame-src 'self' data:;"),
      ("img-src 'self' https: data: blob:;\",\"media-src 'self';", "img-src 'self' data: blob:;\",\"media-src 'self';"))
patch("vs/workbench/api/node/extensionHostProcess.js", STORE)
patch(WORKBENCH + "workbench.js", STORE)
# Fora da barra: extensões, depuração, Git e contas. E as teclas que os abriam (o F5 também recarregava a página).
patch(WORKBENCH + "workbench.html", ("\t</head>", """\t\t<style>
\t\t\t.activitybar .action-item:has(.codicon-extensions-view-icon, .codicon-run-view-icon, .codicon-source-control-view-icon, .codicon-accounts-view-bar-icon) { display: none !important; }
\t\t</style>
\t\t<script>
\t\t\taddEventListener("keydown", (event) => {
\t\t\t\tif (event.code === "F5" || ((event.ctrlKey || event.metaKey) && event.shiftKey && ["KeyX", "KeyD"].includes(event.code))) {
\t\t\t\t\tevent.preventDefault();
\t\t\t\t\tevent.stopImmediatePropagation();
\t\t\t\t}
\t\t\t}, true);
\t\t</script>
\t</head>"""))
