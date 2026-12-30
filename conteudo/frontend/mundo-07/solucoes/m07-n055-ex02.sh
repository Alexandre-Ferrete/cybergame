cat > ~/site/app.ts <<'FIM'
type Peca = {
  nome: string;
  ano: number;
};

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

function ePeca(x: unknown): x is Peca {
  return typeof x === "object" && x !== null
    && "nome" in x && typeof x.nome === "string"
    && "ano" in x && typeof x.ano === "number";
}

async function carrega(): Promise<void> {
  const resposta = await fetch("dados/inventario.json");
  const fichas: unknown[] = await resposta.json();
  for (const peca of fichas.filter(ePeca)) {
    linha(peca.nome.toUpperCase() + ", " + peca.ano.toFixed());
  }
}

carrega();
FIM
sleep 1        # o app.js nasce a seguir
