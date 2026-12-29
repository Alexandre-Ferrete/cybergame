"""Os desenhos do Museu do Quase, para os exercícios de Front end. `museu PASTA nome...` põe-nos lá; `risca` é um enfeite."""

import sys
from pathlib import Path

ART = {
    'guarda-chuva': ('#fde68a', '<path d="M20 90a60 60 0 0 1 120 0z" fill="#b45309"/><rect x="66" y="50" width="28" height="22" rx="3" fill="#bae6fd" stroke="#fff" stroke-width="3"/><path d="M80 90v45q0 12 12 12t12-10" fill="none" stroke="#44403c" stroke-width="6" stroke-linecap="round"/>'),
    'colher': ('#bae6fd', '<ellipse cx="80" cy="50" rx="28" ry="36" fill="#94a3b8"/><path d="M80 86v60" stroke="#94a3b8" stroke-width="10" stroke-linecap="round"/><g fill="#bae6fd"><circle cx="70" cy="40" r="6"/><circle cx="90" cy="40" r="6"/><circle cx="80" cy="58" r="6"/></g>'),
    'bule': ('#fecaca', '<ellipse cx="80" cy="95" rx="42" ry="36" fill="#be123c"/><path d="M40 85q-22-6-24-30M120 85q22-6 24-30" fill="none" stroke="#be123c" stroke-width="12" stroke-linecap="round"/><rect x="62" y="48" width="36" height="12" rx="6" fill="#881337"/><circle cx="80" cy="42" r="6" fill="#881337"/>'),
    'sapato': ('#bbf7d0', '<path d="M30 60h36q6 30 40 34 28 4 28 26H30z" fill="#166534"/><path d="M26 120h112v10H26z" fill="#14532d"/><path d="M70 74l14-8M78 86l14-8" stroke="#dcfce7" stroke-width="4" stroke-linecap="round"/>'),
    'relogio': ('#ddd6fe', '<circle cx="80" cy="80" r="52" fill="#5b21b6"/><circle cx="80" cy="80" r="42" fill="#f5f3ff"/><path d="M80 80V50" stroke="#5b21b6" stroke-width="6" stroke-linecap="round"/><circle cx="80" cy="80" r="5" fill="#5b21b6"/>'),
    'escada': ('#fed7aa', '<path d="M55 140V30M105 140V30" stroke="#9a3412" stroke-width="8" stroke-linecap="round"/><path d="M55 120h50M55 98h50" stroke="#9a3412" stroke-width="7"/>'),
}
folder = Path(sys.argv[1])
folder.mkdir(parents=True, exist_ok=True)
for name in sys.argv[2:]:
    if name == "risca":
        text = '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="12" viewBox="0 0 320 12"><path d="M0 6q10-8 20 0t20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0 20 0" fill="none" stroke="#b45309" stroke-width="3"/></svg>'
    else:
        back, art = ART[name]
        text = f'<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160"><rect width="160" height="160" rx="12" fill="{back}"/>{art}</svg>'
    (folder / f"{name}.svg").write_text(text + "\n", encoding="utf-8")
