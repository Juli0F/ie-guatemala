"""Genera las fichas de aspirantes a la alcaldía de Xela 2027.

Lee data/candidatos_xela_2027.json y reescribe, en
miscelanea/candidatos-xela-2027.html, lo que está entre los marcadores
<!-- resumen:inicio --> / <!-- resumen:fin --> y
<!-- fichas:inicio --> / <!-- fichas:fin -->.

Uso: python analisis/generar_candidatos.py
"""
import html
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "candidatos_xela_2027.json"
PAGINA = RAIZ / "miscelanea" / "candidatos-xela-2027.html"
# Fotos: assets/img/candidatos/<id>.<ext>, con el id de cada aspirante en el JSON.
# Si no hay foto, la ficha muestra las iniciales.
FOTOS = RAIZ / "assets" / "img" / "candidatos"
EXTENSIONES = (".webp", ".avif", ".jpg", ".jpeg", ".png")

ETIQUETA_ESTADO = {
    "proclamado": "Proclamado",
    "reportado": "Reportado",
    "mencionado": "Mencionado",
    "recurrente": "Recurrente",
    "otro-cargo": "Otro cargo",
}
ORDEN_ESTADO = {"proclamado": 0, "reportado": 1, "mencionado": 2, "recurrente": 3, "otro-cargo": 4}

e = html.escape


def citar(claves, fuentes):
    enlaces = [
        f'<a href="{e(fuentes[k]["u"])}">{e(fuentes[k]["t"])}</a>' if fuentes[k].get("u") else e(fuentes[k]["t"])
        for k in claves
    ]
    return f'<span class="fuente">Fuente: {" · ".join(enlaces)}</span>'


def iniciales(nombre):
    partes = nombre.split()
    return (partes[0][0] + (partes[2][0] if len(partes) > 2 else partes[-1][0])).upper()


def avatar(a):
    for ext in EXTENSIONES:
        foto = FOTOS / f'{a["id"]}{ext}'
        if foto.is_file():
            return (f'<img class="inicial foto" src="../assets/img/candidatos/{foto.name}" alt="Foto de {e(a["nombre"])}"'
                    ' width="96" height="96" loading="lazy" decoding="async">')
    return f'<span class="inicial" aria-hidden="true">{iniciales(a["nombre"])}</span>'


def porcentaje(valor):
    return "—" if valor is None else f"{valor:.1f} %"


def estado_html(estado):
    return f'<span class="estado {estado}">{ETIQUETA_ESTADO[estado]}</span>'


def ordenar(aspirantes):
    return sorted(aspirantes, key=lambda a: (ORDEN_ESTADO[a["estado"]], -(a.get("encuesta") or 0)))


def resumen(datos):
    filas = []
    for a in ordenar(datos["aspirantes"]):
        ultima = a["historial"][-1]
        filas.append(
            f'                <tr><th scope="row"><a href="#{a["id"]}">{e(a["nombre"])}</a></th>'
            f'<td>{estado_html(a["estado"])}</td>'
            f'<td>{e(a.get("partido_2027") or "Sin dato")}</td>'
            f'<td class="num">{porcentaje(a.get("encuesta"))}</td>'
            f'<td>{ultima["anio"]}, {e(ultima["partido"])}: {e(ultima["resultado"])}</td></tr>'
        )
    return "\n".join(filas)


def ficha(a, fuentes):
    p = []
    p.append(f'            <article class="candidato" id="{a["id"]}" aria-labelledby="t-{a["id"]}">')
    p.append('              <div class="candidato-cabecera">')
    p.append(f"                {avatar(a)}")
    p.append(f'                <h3 id="t-{a["id"]}">{e(a["nombre"])}</h3>')
    linea = [estado_html(a["estado"])]
    if a.get("alias"):
        linea.append(f'«{e(a["alias"])}»')
    linea.append(f'Partido 2027: {e(a.get("partido_2027") or "sin dato")}')
    if a.get("encuesta") is not None:
        linea.append(f'Encuesta Dicunoc: {porcentaje(a["encuesta"])}')
    p.append(f'                <p>{" · ".join(linea)}</p>')
    p.append("              </div>")
    if a.get("partido_nota") or a.get("encuesta_nota"):
        p.append(f'              <p class="candidato-nota">{e(" ".join(filter(None, [a.get("partido_nota"), a.get("encuesta_nota")])))}</p>')
    p.append('              <div class="candidato-secciones">')
    if a.get("perfil"):
        p.append('                <div class="ancha">')
        p.append("                  <h4>Perfil</h4>")
        p.append(f'                  <p>{e(a["perfil"])} {citar(a["perfil_fuentes"], fuentes)}</p>')
        p.append("                </div>")
    p.append('                <div class="ancha">')
    p.append("                  <h4>Candidaturas</h4>")
    p.append("                  <ul>")
    for h in a["historial"]:
        p.append(f'                    <li><strong>{h["anio"]}</strong> · {e(h["cargo"])} · {e(h["partido"])}: {e(h["resultado"])} {citar(h["f"], fuentes)}</li>')
    p.append("                  </ul>")
    p.append("                </div>")
    for titulo, hechos in a.get("secciones", {}).items():
        ancha = ' class="ancha"' if len(hechos) > 2 or len(a.get("secciones", {})) == 1 else ""
        p.append(f"                <div{ancha}>")
        p.append(f"                  <h4>{e(titulo)}</h4>")
        p.append("                  <ul>")
        for h in hechos:
            p.append(f'                    <li>{e(h["t"])} {citar(h["f"], fuentes)}</li>')
        p.append("                  </ul>")
        p.append("                </div>")
    if a.get("pendientes"):
        p.append('                <div class="alerta-osint ancha">')
        p.append("                  <h4>Por verificar</h4>")
        p.append("                  <ul>")
        for t in a["pendientes"]:
            p.append(f"                    <li>{e(t)}</li>")
        p.append("                  </ul>")
        p.append("                </div>")
    p.append("              </div>")
    p.append("            </article>")
    return "\n".join(p)


def reemplazar(texto, marca, contenido):
    patron = re.compile(rf"(<!-- {marca}:inicio -->).*?(\r?\n *<!-- {marca}:fin -->)", re.S)
    nuevo, n = patron.subn(lambda m: m.group(1) + "\n" + contenido + m.group(2), texto)
    if n != 1:
        raise SystemExit(f"No encontré los marcadores de «{marca}» en {PAGINA}")
    return nuevo


def main():
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    fuentes = datos["fuentes"]
    texto = PAGINA.read_text(encoding="utf-8")
    texto = reemplazar(texto, "resumen", resumen(datos))
    texto = reemplazar(texto, "fichas", "\n\n".join(ficha(a, fuentes) for a in ordenar(datos["aspirantes"])))
    PAGINA.write_text(texto, encoding="utf-8", newline="\n")
    print(f"{len(datos['aspirantes'])} fichas escritas en {PAGINA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
