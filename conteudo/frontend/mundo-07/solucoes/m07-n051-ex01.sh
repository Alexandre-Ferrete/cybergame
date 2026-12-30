cat > ~/site/app.ts <<'FIM'
const bilhete: number = 5;
const taxa: number = 1;

const p = document.createElement("p");
p.textContent = "Total: " + (bilhete + taxa) + " euros";
document.body.append(p);
FIM
sleep 1        # o app.js nasce a seguir
