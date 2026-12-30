cat > ~/site/app.ts <<'FIM'
type Entrada = "adulto" | "criança" | "sénior";

type Pedido = {
  entrada: Entrada;
  quantidade: number;
};

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

function preco(entrada: Entrada): number {
  if (entrada === "adulto") return 5;
  if (entrada === "criança") return 2;
  return 3;
}

function conta(pedidos: Pedido[]): number {
  let total = 0;
  let pessoas = 0;
  for (const pedido of pedidos) {
    total = total + preco(pedido.entrada) * pedido.quantidade;
    pessoas = pessoas + pedido.quantidade;
  }
  if (pessoas >= 10) total = total - 5;
  return total;
}

linha("Família: " + conta([{ entrada: "adulto", quantidade: 2 }, { entrada: "criança", quantidade: 3 }]) + " euros");
linha("Excursão: " + conta([{ entrada: "sénior", quantidade: 12 }]) + " euros");
FIM
sleep 1        # o app.js nasce a seguir
