"""Genera las fichas de aspirantes a la alcaldía de Xela 2027.

Lee data/candidatos_xela_2027.json y:
- reescribe, en miscelanea/candidatos-xela-2027.html, lo que está entre los
  marcadores resumen, fichas y ld-aspirantes (<!-- marca:inicio --> / <!-- marca:fin -->);
- escribe una página por aspirante en miscelanea/candidatos-xela-2027/<id>.html;
- actualiza las URL de esas páginas en sitemap.xml (marcadores candidatos).

Fotos: assets/img/candidatos/<id>.<ext>. Si no hay foto, se muestran las iniciales.
Fotos del grafo de conexiones: assets/img/conexiones/<id>.<ext>.

Uso: python analisis/generar_candidatos.py
"""
import html
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "candidatos_xela_2027.json"
PAGINA = RAIZ / "miscelanea" / "candidatos-xela-2027.html"
CARPETA_PERFILES = RAIZ / "miscelanea" / "candidatos-xela-2027"
SITEMAP = RAIZ / "sitemap.xml"
FOTOS = RAIZ / "assets" / "img" / "candidatos"
FOTOS_CONEXIONES = RAIZ / "assets" / "img" / "conexiones"
EXTENSIONES = (".webp", ".avif", ".jpg", ".jpeg", ".png")
SITIO = "https://juli0f.github.io/ie-guatemala/"
SCRIPT_GRAFO = '\n  <script src="../../assets/js/conexiones.js" type="module"></script>'
URL_INDICE = SITIO + "miscelanea/candidatos-xela-2027.html"

ETIQUETA_ESTADO = {
    "proclamado": "Proclamado",
    "reportado": "Reportado",
    "mencionado": "Mencionado",
    "recurrente": "Recurrente",
    "otro-cargo": "Otro cargo",
}
ORDEN_ESTADO = {"proclamado": 0, "reportado": 1, "mencionado": 2, "recurrente": 3, "otro-cargo": 4}
# Cómo se nombra a cada aspirante en títulos y descripciones, según su estado
ROL = {
    "proclamado": "candidato a alcalde de Xela 2027",
    "reportado": "aspirante a alcalde de Xela 2027",
    "mencionado": "posible aspirante a alcalde de Xela 2027",
    "recurrente": "excandidato a alcalde de Quetzaltenango",
    "otro-cargo": "excandidato a alcalde de Xela, candidato a diputado 2027",
}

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


def foto_de(a):
    for ext in EXTENSIONES:
        foto = FOTOS / f'{a["id"]}{ext}'
        if foto.is_file():
            return foto.name
    return None


def avatar(a, raiz):
    nombre = foto_de(a)
    if nombre:
        return (f'<img class="inicial foto" src="{raiz}assets/img/candidatos/{nombre}" alt="Foto de {e(a["nombre"])}"'
                ' width="96" height="96" loading="lazy" decoding="async">')
    return f'<span class="inicial" aria-hidden="true">{iniciales(a["nombre"])}</span>'


PAGINA_ENCUESTA = "encuesta-candidatos-xela-2027.html"
ALERTA = ('<button type="button" class="alerta-encuesta" commandfor="aviso-encuesta" command="show-modal" '
          'title="Investigación con problemas de método">'
          '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 20.5h20Z" fill="currentColor"/>'
          '<path d="M12 9.5v5.5M12 17.6v.1" stroke="var(--surface)" stroke-width="2.2" stroke-linecap="round"/></svg>'
          '<span class="visualmente-oculto">Advertencia: investigación con problemas de método</span></button>')


def porcentaje(valor):
    return "—" if valor is None else f"{valor:.1f} %"


def porcentaje_con_alerta(valor):
    return "—" if valor is None else f'{porcentaje(valor)} {ALERTA}'


def dialogo_alerta(enlace):
    """Modal único por página; lo abren todos los triángulos de advertencia."""
    return f"""    <dialog id="aviso-encuesta" class="ficha-modal" closedby="any" aria-labelledby="aviso-encuesta-t">
      <h2 id="aviso-encuesta-t">Investigación con problemas de método</h2>
      <p>Los porcentajes vienen de la encuesta del CUNOC (Dicunoc) de mayo de 2026. No explica cómo eligió a las personas, la muestra es mucho más joven que el padrón y no publica la pregunta. Además, los porcentajes son solo de quienes ya habían decidido: casi la mitad no eligió a nadie.</p>
      <p>Úsalos para saber qué nombres suenan, no para saber quién va adelante.</p>
      <p><a href="{enlace}">Por qué esta encuesta no es fiable</a></p>
      <button type="button" class="btn" commandfor="aviso-encuesta" command="close">Cerrar</button>
    </dialog>"""


def estado_html(estado):
    return f'<span class="estado {estado}">{ETIQUETA_ESTADO[estado]}</span>'


def ordenar(aspirantes):
    return sorted(aspirantes, key=lambda a: (ORDEN_ESTADO[a["estado"]], -(a.get("encuesta") or 0)))


def url_perfil(a):
    return f'{SITIO}miscelanea/candidatos-xela-2027/{a["id"]}.html'


def nombre_con_alias(a):
    return f'{a["nombre"]} ({a["alias"]})' if a.get("alias") else a["nombre"]


def resumen_candidaturas(a):
    return "; ".join(f'{h["anio"]}, {h["cargo"].lower()} por {h["partido"]}: {h["resultado"]}' for h in a["historial"])


def descripcion(a):
    # El título dice «Xela»; la descripción usa también «Quetzaltenango» para cubrir ambas búsquedas
    rol = ROL[a["estado"]].replace("Xela", "Quetzaltenango (Xela)", 1)
    partes = [f'{nombre_con_alias(a)}, {rol}.']
    if a.get("partido_2027"):
        partes.append(f'Partido 2027: {a["partido_2027"]}.')
    partes.append("Candidaturas, partidos, conexiones, contratos y procesos, con fuentes.")
    texto = " ".join(partes)
    return texto if len(texto) <= 160 else texto[:157].rsplit(" ", 1)[0] + "…"


# ---------- Bloques de la ficha ----------

def cabecera(a, raiz, nivel, enlace=None):
    titulo = f'<a href="{enlace}">{e(a["nombre"])}</a>' if enlace else e(a["nombre"])
    linea = [estado_html(a["estado"])]
    if a.get("alias"):
        linea.append(f'«{e(a["alias"])}»')
    linea.append(f'Partido 2027: {e(a.get("partido_2027") or "sin dato")}')
    if a.get("encuesta") is not None:
        linea.append(f'Encuesta Dicunoc: {porcentaje_con_alerta(a["encuesta"])}')
    return [
        '              <div class="candidato-cabecera">',
        f"                {avatar(a, raiz)}",
        f'                <{nivel} id="t-{a["id"]}">{titulo}</{nivel}>',
        f'                <p>{" · ".join(linea)}</p>',
        "              </div>",
    ]


def nota(a):
    texto = " ".join(filter(None, [a.get("partido_nota"), a.get("encuesta_nota")]))
    return [f'              <p class="candidato-nota">{e(texto)}</p>'] if texto else []


def bloque_candidaturas(a, fuentes, titulo="h4"):
    p = ['                <div class="ancha">', f"                  <{titulo}>Candidaturas</{titulo}>", "                  <ul>"]
    for h in a["historial"]:
        p.append(f'                    <li><strong>{h["anio"]}</strong> · {e(h["cargo"])} · {e(h["partido"])}: {e(h["resultado"])} {citar(h["f"], fuentes)}</li>')
    p += ["                  </ul>", "                </div>"]
    return p


def ficha_resumida(a, fuentes):
    """Tarjeta de la página general: cabecera, candidaturas y enlace al perfil."""
    enlace = f'candidatos-xela-2027/{a["id"]}.html'
    p = [f'            <article class="candidato" id="{a["id"]}" aria-labelledby="t-{a["id"]}">']
    p += cabecera(a, "../", "h3", enlace)
    p += nota(a)
    p.append('              <div class="candidato-secciones">')
    p += bloque_candidaturas(a, fuentes)
    p.append("              </div>")
    n = sum(len(v) for v in a.get("secciones", {}).values())
    detalle = f"{n} datos más con fuente" if n else "Perfil y fuentes"
    p.append(f'              <p><a class="btn" href="{enlace}">Ficha completa de {e(a.get("alias") or a["nombre"])}</a> <span class="muted">{detalle}</span></p>')
    p.append("            </article>")
    return "\n".join(p)


def ficha_completa(a, fuentes):
    p = ['            <article class="candidato" aria-labelledby="t-ficha">']
    p += [linea.replace(f'id="t-{a["id"]}"', 'id="t-ficha"') for linea in cabecera(a, "../../", "h2")]
    p += nota(a)
    p.append('              <div class="candidato-secciones">')
    if a.get("perfil"):
        p += ['                <div class="ancha">', "                  <h3>Perfil</h3>",
              f'                  <p>{e(a["perfil"])} {citar(a["perfil_fuentes"], fuentes)}</p>', "                </div>"]
    p += bloque_candidaturas(a, fuentes, "h3")
    for titulo, hechos in a.get("secciones", {}).items():
        ancha = ' class="ancha"' if len(hechos) > 2 or len(a.get("secciones", {})) == 1 else ""
        p += [f"                <div{ancha}>", f"                  <h3>{e(titulo)}</h3>", "                  <ul>"]
        p += [f'                    <li>{e(h["t"])} {citar(h["f"], fuentes)}</li>' for h in hechos]
        p += ["                  </ul>", "                </div>"]
    if a.get("pendientes"):
        p += ['                <div class="alerta-osint ancha">', "                  <h3>Por verificar</h3>", "                  <ul>"]
        p += [f"                    <li>{e(t)}</li>" for t in a["pendientes"]]
        p += ["                  </ul>", "                </div>"]
    p += ["              </div>", "            </article>"]
    return "\n".join(p)


# ---------- Árbol: candidato, planilla y siguiente nivel ----------
# En el JSON, cada aspirante puede tener "planilla": una lista de nodos
#   {"id", "nombre", "cargo", "partido"?, "hechos": [{"t", "f"}], "hijos": [nodos]}
# El candidato lleva a su ficha (#t-ficha); cada nodo abre un modal con su mini ficha.

def modal_nodo(n, fuentes):
    """Mini ficha de un integrante; va fuera del árbol para no heredar sus estilos."""
    dlg = f'd-{n["id"]}'
    lineas = [
        f'      <dialog id="{dlg}" class="ficha-modal" closedby="any" aria-labelledby="{dlg}-t">',
        f'        <h2 id="{dlg}-t">{e(n["nombre"])}</h2>',
        f'        <p class="candidato-nota">{e(" · ".join(filter(None, [n["cargo"], n.get("partido")])))}</p>',
    ]
    if n.get("hechos"):
        lineas.append("        <ul>")
        lineas += [f'          <li>{e(h["t"])} {citar(h["f"], fuentes)}</li>' for h in n["hechos"]]
        lineas.append("        </ul>")
    else:
        lineas.append("        <p>Aún no hay datos verificados sobre esta persona.</p>")
    lineas.append(f'        <button type="button" class="btn" commandfor="{dlg}" command="close">Cerrar</button>')
    lineas.append("      </dialog>")
    return "\n".join(lineas)


def nodo_arbol(n, fuentes, sangria, modales):
    s = " " * sangria
    modales.append(modal_nodo(n, fuentes))
    lineas = [
        f'{s}<li>',
        f'{s}  <button type="button" class="nodo" commandfor="d-{n["id"]}" command="show-modal">'
        f'<strong>{e(n["nombre"])}</strong><small>{e(n["cargo"])}</small></button>',
    ]
    if n.get("hijos"):
        lineas.append(f"{s}  <ul>")
        lineas += [nodo_arbol(h, fuentes, sangria + 4, modales) for h in n["hijos"]]
        lineas.append(f"{s}  </ul>")
    lineas.append(f"{s}</li>")
    return "\n".join(lineas)


def arbol(a, fuentes):
    planilla = a.get("planilla") or []
    modales = []
    if planilla:
        hijos = "\n".join(nodo_arbol(n, fuentes, 12, modales) for n in planilla)
        texto = "Haz clic en cada integrante para ver lo que se sabe de él o ella, con sus fuentes."
    else:
        hijos = ('            <li><span class="nodo nodo-pendiente"><strong>Planilla municipal</strong>'
                 '<small>Pendiente: se agrega cuando el partido la publique o el TSE la inscriba</small></span></li>')
        texto = "Todavía no se ha publicado la planilla completa de síndicos y concejales que lo acompaña."
    return f"""    <section aria-labelledby="t-arbol">
      <div class="contenedor prosa">
        <h2 id="t-arbol">Planilla municipal</h2>
        <p>{texto} Haz clic en el aspirante para ir a su ficha.</p>
      </div>
      <div class="contenedor">
        <div class="arbol" tabindex="0" role="region" aria-label="Árbol de la planilla de {e(a["nombre"])}">
          <ul>
            <li>
              <a class="nodo nodo-candidato" href="#t-ficha">{avatar(a, "../../")}<strong>{e(a["nombre"])}</strong><small>{e(ETIQUETA_ESTADO[a["estado"]])} · {e(a.get("partido_2027") or "Sin partido confirmado")}</small></a>
              <ul>
{hijos}
              </ul>
            </li>
          </ul>
        </div>
{chr(10).join(modales)}
      </div>
    </section>
"""


# ---------- Grafo de conexiones ----------
# En el JSON, cada aspirante puede tener "grafo": una lista de nodos
#   {"id", "nombre", "rol", "siglas"?, "directo"?, "foto"?: {"t", "u"} (crédito), "hechos": [{"t", "f"}], "hijos"?: [nodos]}
# "directo" agrega una flecha curva desde el aspirante hasta un nodo de segundo nivel.
# Las líneas las dibuja assets/js/conexiones.js; sin script queda la lista anidada.

def avatar_conexion(n):
    for ext in EXTENSIONES:
        if (FOTOS_CONEXIONES / f'{n["id"]}{ext}').is_file():
            return (f'<img class="inicial foto" src="../../assets/img/conexiones/{n["id"]}{ext}" alt=""'
                    ' width="96" height="96" loading="lazy" decoding="async">')
    if n.get("siglas"):
        return f'<span class="inicial siglas" aria-hidden="true">{e(n["siglas"])}</span>'
    return f'<span class="inicial" aria-hidden="true">{iniciales(n["nombre"])}</span>'


def nodo_grafo(n, fuentes, sangria):
    s = " " * sangria
    tarjeta = f'c-{n["id"]}'
    directo = " data-directo" if n.get("directo") else ""
    lineas = [
        f"{s}<li>",
        f'{s}  <button type="button" class="nodo" popovertarget="{tarjeta}" popovertargetaction="show" interestfor="{tarjeta}"{directo}>'
        f'{avatar_conexion(n)}<strong>{e(n["nombre"])}</strong><small>{e(n["rol"])}</small></button>',
        f'{s}  <div id="{tarjeta}" class="tarjeta-conexion" popover role="group" aria-labelledby="{tarjeta}-t">',
        f'{s}    <div class="tarjeta-cabecera">{avatar_conexion(n)}<h3 id="{tarjeta}-t">{e(n["nombre"])}</h3><p>{e(n["rol"])}</p></div>',
        f"{s}    <ul>",
    ]
    lineas += [f'{s}      <li>{e(h["t"])} {citar(h["f"], fuentes)}</li>' for h in n["hechos"]]
    lineas.append(f"{s}    </ul>")
    if n.get("foto"):
        lineas.append(f'{s}    <p class="fuente credito-foto">Foto: <a href="{e(n["foto"]["u"])}">{e(n["foto"]["t"])}</a></p>')
    lineas.append(f"{s}  </div>")
    if n.get("hijos"):
        lineas.append(f'{s}  <ul class="grafo-hijos">')
        lineas += [nodo_grafo(h, fuentes, sangria + 4) for h in n["hijos"]]
        lineas.append(f"{s}  </ul>")
    lineas.append(f"{s}</li>")
    return "\n".join(lineas)


def conexiones(a, fuentes):
    if not a.get("grafo"):
        return """    <section aria-labelledby="t-conexiones">
      <div class="contenedor prosa">
        <h2 id="t-conexiones">Conexiones políticas</h2>
        <p>En esta sección iré agregando las relaciones del aspirante con partidos, funcionarios, financistas y empresas, cada una con su fuente.</p>
      </div>
    </section>"""
    ramas = "\n".join(nodo_grafo(n, fuentes, 12) for n in a["grafo"])
    return f"""    <section aria-labelledby="t-conexiones">
      <div class="contenedor prosa">
        <h2 id="t-conexiones">Conexiones políticas</h2>
        <p>Partidos y personas con los que se ha relacionado {e(a.get("alias") or a["nombre"])}. Pasa el cursor sobre un recuadro, o tócalo, para ver el dato y su fuente. Una conexión no implica responsabilidad en lo que haga la otra persona.</p>
      </div>
      <div class="contenedor">
        <div class="grafo">
          <a class="nodo nodo-candidato" href="#t-ficha">{avatar(a, "../../")}<strong>{e(a["nombre"])}</strong><small>{e(ETIQUETA_ESTADO[a["estado"]])} · {e(a.get("partido_2027") or "Sin partido confirmado")}</small></a>
          <ul class="grafo-ramas">
{ramas}
          </ul>
        </div>
      </div>
    </section>"""


# ---------- Página general ----------

def resumen(datos):
    filas = []
    for a in ordenar(datos["aspirantes"]):
        ultima = a["historial"][-1]
        filas.append(
            f'                <tr><th scope="row"><a href="candidatos-xela-2027/{a["id"]}.html">{e(a["nombre"])}</a></th>'
            f'<td>{estado_html(a["estado"])}</td>'
            f'<td>{e(a.get("partido_2027") or "Sin dato")}</td>'
            f'<td class="num">{porcentaje_con_alerta(a.get("encuesta"))}</td>'
            f'<td>{ultima["anio"]}, {e(ultima["partido"])}: {e(ultima["resultado"])}</td></tr>'
        )
    return "\n".join(filas)


def variantes(a):
    """Formas en que la gente busca al aspirante: alias, nombre + primer apellido, apellidos.
    Si el JSON trae "variantes", se usan esas en lugar de las automáticas
    (útil cuando la persona usa su segundo nombre, como Fernando López o Raúl Izas)."""
    partes = a["nombre"].split()
    salida = [a["alias"]] if a.get("alias") else []
    if "variantes" in a:
        salida += a["variantes"]
    # Solo con nombres de 4 o más palabras y sin partículas («de la Roca»), para no adivinar mal
    elif len(partes) >= 4 and all(p[0].isupper() for p in partes):
        salida += [f"{partes[0]} {partes[-2]}", f"{partes[0]} {partes[-2]} {partes[-1]}", f"{partes[-2]} {partes[-1]}"]
    vistos, unicas = {a["nombre"].lower()}, []
    for v in salida:
        if v.lower() not in vistos:
            vistos.add(v.lower())
            unicas.append(v)
    return unicas


def persona_ld(a):
    persona = {
        "@type": "Person",
        "@id": url_perfil(a) + "#persona",
        "name": a["nombre"],
        "url": url_perfil(a),
        "description": f'{ROL[a["estado"]][0].upper()}{ROL[a["estado"]][1:]}.',
        "homeLocation": {"@type": "Place", "name": "Quetzaltenango, Guatemala"},
    }
    if variantes(a):
        persona["alternateName"] = variantes(a)
    if a.get("partido_2027"):
        persona["affiliation"] = {"@type": "Organization", "name": a["partido_2027"].split(",")[0]}
    if foto_de(a):
        persona["image"] = f'{SITIO}assets/img/candidatos/{foto_de(a)}'
    return persona


def ld_indice(datos):
    lista = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "@id": URL_INDICE + "#aspirantes",
        "name": "Aspirantes a la alcaldía de Quetzaltenango 2027",
        "numberOfItems": len(datos["aspirantes"]),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": url_perfil(a), "name": a["nombre"]}
            for i, a in enumerate(ordenar(datos["aspirantes"]), 1)
        ],
    }
    cuerpo = json.dumps(lista, ensure_ascii=False, indent=2)
    return f'  <script type="application/ld+json">\n{cuerpo}\n  </script>'


# ---------- Página por aspirante ----------

def extraer(texto, inicio, fin):
    a = texto.index(inicio)
    return texto[a:texto.index(fin, a) + len(fin)]


def a_subcarpeta(fragmento):
    """Ajusta las rutas de miscelanea/ a miscelanea/candidatos-xela-2027/."""
    fragmento = fragmento.replace('href="../', 'href="../../').replace('src="../', 'src="../../')
    return fragmento.replace(' aria-current="page"', "")


def pagina_perfil(a, datos, cabecera_sitio, pie_sitio, fecha):
    fuentes = datos["fuentes"]
    url = url_perfil(a)
    rol = ROL[a["estado"]]
    titulo = f'{nombre_con_alias(a)}: {rol}'
    desc = descripcion(a)
    persona = persona_ld(a)
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "ProfilePage",
                "@id": url + "#pagina",
                "url": url,
                "name": titulo,
                "description": desc,
                "inLanguage": "es-GT",
                "dateModified": fecha,
                "mainEntity": {"@id": persona["@id"]},
                "isPartOf": {"@id": SITIO + "#sitio"},
                "author": {"@id": SITIO + "#autor"},
            },
            persona,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITIO},
                    {"@type": "ListItem", "position": 2, "name": "Candidatos Xela 2027", "item": URL_INDICE},
                    {"@type": "ListItem", "position": 3, "name": a["nombre"], "item": url},
                ],
            },
            {"@type": "WebSite", "@id": SITIO + "#sitio", "name": "IE Guatemala", "url": SITIO},
            {"@type": "Person", "@id": SITIO + "#autor", "name": "Julio Ixcoy", "url": SITIO},
        ],
    }
    imagen = persona.get("image", SITIO + "assets/img/compartir.png")
    # Foto cuadrada: tarjeta pequeña, para que X no la recorte como banner
    tarjeta = "summary" if "image" in persona else "summary_large_image"
    alt_imagen = f'Foto de {a["nombre"]}' if "image" in persona else "Candidatos a alcalde de Xela 2027: fichas OSINT"
    otros = "\n".join(
        f'              <li><a href="{o["id"]}.html">{e(o["nombre"])}</a> · {ETIQUETA_ESTADO[o["estado"]].lower()}</li>'
        for o in ordenar(datos["aspirantes"]) if o["id"] != a["id"]
    )
    otras_formas = variantes(a)
    tambien = (f'Otras formas de su nombre: {e(", ".join(otras_formas[:-1]) + " o " + otras_formas[-1] if len(otras_formas) > 1 else otras_formas[0])}. '
               if otras_formas else "")
    respuesta = (f'{e(nombre_con_alias(a))} es {e(rol)}. {tambien}'
                 f'Sus candidaturas anteriores: {e(resumen_candidaturas(a))}. '
                 'Esta ficha reúne lo que dicen las fuentes públicas sobre su trayectoria, partidos, conexiones, '
                 'empresas, contratos e ingresos; cada dato enlaza a su fuente.')
    return f"""<!doctype html>
<html lang="es-GT">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>try{{document.querySelector('meta[name=color-scheme]').content=localStorage.getItem('color-scheme')??'light dark'}}catch(e){{}}</script>
  <title>{e(titulo)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="author" content="Julio Ixcoy">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#0b7a4b" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#08130e" media="(prefers-color-scheme: dark)">
  <meta property="og:type" content="profile">
  <meta property="og:locale" content="es_GT">
  <meta property="og:site_name" content="IE Guatemala">
  <meta property="og:title" content="{e(titulo)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{imagen}">
  <meta property="og:image:alt" content="{e(alt_imagen)}">
  <meta name="twitter:card" content="{tarjeta}">
  <meta name="twitter:title" content="{e(titulo)}">
  <meta name="twitter:description" content="{e(desc)}">
  <meta name="twitter:image" content="{imagen}">
  <script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
  </script>
  <link rel="icon" href="../../assets/img/icono.svg" type="image/svg+xml">
  <link rel="stylesheet" href="../../assets/css/estilos.css">
  <script src="../../assets/js/nav.js" defer></script>
  <script src="../../assets/js/modales.js" type="module"></script>{SCRIPT_GRAFO if a.get("grafo") else ""}
</head>
<body>
  <a class="skip-link" href="#contenido">Saltar al contenido</a>

  {cabecera_sitio}

  <main id="contenido">
    <section class="hero">
      <div class="contenedor">
        <nav class="migas" aria-label="Ruta de navegación">
          <ol>
            <li><a href="../../index.html">Inicio</a></li>
            <li><a href="../candidatos-xela-2027.html">Candidatos Xela 2027</a></li>
            <li><a href="{a["id"]}.html" aria-current="page">{e(a["nombre"])}</a></li>
          </ol>
        </nav>
        <span class="eyebrow">Candidatos Xela 2027 · Ficha OSINT</span>
        <h1>{e(a["nombre"])}: {e(rol)}</h1>
        <p class="respuesta-corta">{respuesta}</p>
        <p class="firma">Por <a href="../../index.html#perfil" rel="author">Julio Ixcoy</a> · Datos al <time datetime="{fecha}">{fecha_larga(fecha)}</time></p>
      </div>
    </section>

{arbol(a, fuentes)}
    <section aria-labelledby="t-ficha">
      <div class="contenedor">
        <div class="aviso" role="note">
          <p>Solo incluyo información pública sobre la vida política y económica del aspirante. Que alguien tenga un proceso abierto no significa que sea culpable. Lo que no pude confirmar queda en «Por verificar». Si encuentras un error, <a href="https://t.me/JulioPwn">escríbeme por Telegram</a> y lo corrijo.</p>
        </div>
        <div class="fichas-candidatos perfil">
{ficha_completa(a, fuentes)}
        </div>
      </div>
    </section>

{conexiones(a, fuentes)}

    <section aria-labelledby="t-otros">
      <div class="contenedor prosa">
        <h2 id="t-otros">Otros aspirantes a la alcaldía de Xela 2027</h2>
        <ul>
{otros}
        </ul>
        <p><a href="../candidatos-xela-2027.html">← Todos los aspirantes, el calendario del TSE y los partidos inscritos</a></p>
      </div>
    </section>
{dialogo_alerta("../" + PAGINA_ENCUESTA) if a.get("encuesta") is not None else ""}
  </main>

  {pie_sitio}
</body>
</html>
"""


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_larga(iso):
    anio, mes, dia = iso.split("-")
    return f"{int(dia)} de {MESES[int(mes) - 1]} de {anio}"


# ---------- Utilidades ----------

def reemplazar(texto, marca, contenido, archivo):
    patron = re.compile(rf"(<!-- {marca}:inicio -->).*?(\r?\n *<!-- {marca}:fin -->)", re.S)
    nuevo, n = patron.subn(lambda m: m.group(1) + "\n" + contenido + m.group(2), texto)
    if n != 1:
        raise SystemExit(f"No encontré los marcadores de «{marca}» en {archivo}")
    return nuevo


def main():
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    fuentes = datos["fuentes"]
    fecha = datos["meta"]["corte"]
    aspirantes = ordenar(datos["aspirantes"])

    texto = PAGINA.read_text(encoding="utf-8")
    texto = reemplazar(texto, "resumen", resumen(datos), PAGINA)
    texto = reemplazar(texto, "fichas", "\n\n".join(ficha_resumida(a, fuentes) for a in aspirantes), PAGINA)
    texto = reemplazar(texto, "ld-aspirantes", ld_indice(datos), PAGINA)
    texto = reemplazar(texto, "aviso-encuesta", dialogo_alerta(PAGINA_ENCUESTA), PAGINA)
    PAGINA.write_text(texto, encoding="utf-8", newline="\n")

    cabecera_sitio = a_subcarpeta(extraer(texto, '<header class="site-header">', "</header>"))
    pie_sitio = a_subcarpeta(extraer(texto, '<footer class="site-footer">', "</footer>"))
    CARPETA_PERFILES.mkdir(exist_ok=True)
    vigentes = set()
    for a in aspirantes:
        destino = CARPETA_PERFILES / f'{a["id"]}.html'
        destino.write_text(pagina_perfil(a, datos, cabecera_sitio, pie_sitio, fecha), encoding="utf-8", newline="\n")
        vigentes.add(destino.name)
    for viejo in CARPETA_PERFILES.glob("*.html"):
        if viejo.name not in vigentes:
            viejo.unlink()

    urls = "\n".join(f"  <url>\n    <loc>{url_perfil(a)}</loc>\n    <lastmod>{fecha}</lastmod>\n  </url>" for a in aspirantes)
    SITEMAP.write_text(reemplazar(SITEMAP.read_text(encoding="utf-8"), "candidatos", urls, SITEMAP), encoding="utf-8", newline="\n")

    print(f"{len(aspirantes)} fichas resumidas y {len(aspirantes)} perfiles escritos; sitemap actualizado")


if __name__ == "__main__":
    main()
