// Grafo de conexiones: dibuja las flechas entre los nodos y las rehace al cambiar el ancho.
// Las tarjetas se abren al pasar el cursor (interestfor) o al hacer clic (popovertarget).
if (!("interestForElement" in HTMLButtonElement.prototype)) {
  import("https://unpkg.com/interestfor@latest");
}

const NS = "http://www.w3.org/2000/svg";

function crear(nombre, atributos) {
  const el = document.createElementNS(NS, nombre);
  for (const [k, v] of Object.entries(atributos)) el.setAttribute(k, v);
  return el;
}

for (const grafo of document.querySelectorAll(".grafo")) {
  const raiz = grafo.querySelector(".nodo-candidato");
  const svg = crear("svg", { class: "grafo-lineas", "aria-hidden": "true" });
  const defs = crear("defs", {});
  const punta = crear("marker", { id: "punta", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" });
  punta.append(crear("path", { d: "M1 1 9 5 1 9" }));
  defs.append(punta);
  grafo.prepend(svg);

  const dibujar = () => {
    const base = grafo.getBoundingClientRect();
    const caja = (el) => {
      const r = el.getBoundingClientRect();
      return { izq: r.left - base.left, der: r.right - base.left, sup: r.top - base.top, inf: r.bottom - base.top, cx: (r.left + r.right) / 2 - base.left, cy: (r.top + r.bottom) / 2 - base.top };
    };
    const linea = (d) => crear("path", { d, "marker-end": "url(#punta)" });
    const origen = caja(raiz);
    const trazos = [];
    const ramas = [...grafo.querySelectorAll(".grafo-ramas > li")];
    ramas.forEach((rama, i) => {
      const nodo = caja(rama.querySelector(":scope > .nodo"));
      // Cada flecha sale de un punto distinto del borde inferior del aspirante
      const x = origen.izq + ((origen.der - origen.izq) * (i + 1)) / (ramas.length + 1);
      trazos.push(linea(`M${x} ${origen.inf} L${nodo.cx} ${nodo.sup - 3}`));
      for (const hijo of rama.querySelectorAll(".grafo-hijos > li > .nodo")) {
        const h = caja(hijo);
        trazos.push(linea(`M${nodo.cx} ${nodo.inf} L${h.cx} ${h.sup - 3}`));
        if (!("directo" in hijo.dataset)) continue;
        // Vínculo directo: curva por fuera de la columna
        const izquierda = h.cx < origen.cx;
        const s = izquierda ? -1 : 1;
        const x0 = izquierda ? origen.izq : origen.der;
        const x1 = izquierda ? h.izq : h.der;
        const fuera = x1 + s * 46;
        trazos.push(linea(`M${x0} ${origen.cy} C${fuera} ${origen.cy} ${fuera} ${origen.cy + 40} ${fuera} ${nodo.cy} S${fuera} ${h.cy} ${x1 + s * 3} ${h.cy}`));
      }
    });
    svg.replaceChildren(defs, ...trazos);
  };
  new ResizeObserver(dibujar).observe(grafo);
}
