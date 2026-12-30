cat > ~/site/app.ts <<'FIM'
function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

function frase(peca: string, ano: number): string {
  return peca + " (" + ano + ")";
}

linha(frase("Bule sem bico", 1987));
FIM
sleep 1        # o app.js nasce a seguir
