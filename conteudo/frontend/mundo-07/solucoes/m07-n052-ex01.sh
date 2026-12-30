cat > ~/site/app.ts <<'FIM'
type Peca = {
  nome: string;
  sala: string;
  ano: number;
};

const pecas: Peca[] = [
  { nome: "Bule sem bico", sala: "Cave", ano: 1987 },
  { nome: "Escada de dois degraus", sala: "Sótão", ano: 1954 },
];

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

for (const peca of pecas) {
  linha(peca.nome + ", " + peca.ano + ", " + peca.sala);
}
FIM
sleep 1        # o app.js nasce a seguir
