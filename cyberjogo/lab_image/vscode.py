"""Corre ao construir a imagem: deixa o VS Code só com o que os exercícios usam e sem nada que procure a internet."""

import json
import shutil
import sys
from pathlib import Path

KEEP = set("css css-language-features emmet git-base html html-language-features javascript json json-language-features markdown-basics merge-conflict node_modules "
           "references-view search-result shellscript theme-defaults theme-seti typescript-basics typescript-language-features xml".split())
# O que o jogador encontra; pode mudar tudo nas definições.
DEFAULTS = {
    "chat.disableAIFeatures": True, "editor.minimap.enabled": False, "editor.tabSize": 2, "editor.wordWrap": "on", "extensions.ignoreRecommendations": True,
    "files.autoSave": "afterDelay", "files.autoSaveDelay": 300, "files.hotExit": "off", "git.enabled": False, "telemetry.telemetryLevel": "off",
    "terminal.integrated.defaultProfile.linux": "bash", "update.mode": "none", "window.commandCenter": False, "workbench.editor.restoreEditors": False,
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

server = folder / "out" / "server-main.js"
text, mark = server.read_text("utf-8"), 'enableWorkspaceTrust:!this.f.args["disable-workspace-trust"],'
if text.count(mark) != 1:
    sys.exit("Este VS Code mudou por dentro: não sei onde pôr as definições.")
server.write_text(text.replace(mark, mark + "configurationDefaults:" + json.dumps(DEFAULTS) + ","), "utf-8")
