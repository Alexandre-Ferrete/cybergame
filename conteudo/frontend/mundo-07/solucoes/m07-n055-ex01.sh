cat > ~/site/app.ts <<'FIM'
type Venda = {
  artigo: string;
  quantidade: number;
  preco: number;
};

const vendas: Venda[] = [
  { artigo: "Postal", quantidade: 3, preco: 1 },
  { artigo: "Íman", quantidade: 2, preco: 4 },
  { artigo: "Caneca", quantidade: 1, preco: 9 },
];

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

function total(lista: Venda[]): number {
  let soma = 0;
  for (const venda of lista) {
    soma = soma + venda.quantidade * venda.preco;
  }
  return soma;
}

linha("Total: " + total(vendas) + " euros");

const caneca = vendas.find((v) => v.artigo === "Caneca");
if (caneca) {
  linha("Canecas: " + caneca.quantidade);
}
FIM
sleep 1        # o app.js nasce a seguir
