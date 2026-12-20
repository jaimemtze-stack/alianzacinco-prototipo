"""Convierte propiedades.json (sacado de la página pública de EasyBroker) en assets/data.js del prototipo.
Uso: python3 -I generar_data.py <propiedades.json> <salida data.js> [fecha]
Sin fecha, usa la de hoy en Monterrey."""
import json, sys, re, datetime

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
P = json.load(open(sys.argv[1], encoding="utf-8"))
SALIDA = sys.argv[2]
if len(sys.argv) > 3:
    FECHA = sys.argv[3]
else:
    hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6))).date()  # Monterrey (sin horario de verano)
    FECHA = f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"

# Agrupación PROVISIONAL de colonias en zonas (por confirmar con Alianza).
ZONAS = [
    {"id": "carretera-nacional", "nombre": "Carretera Nacional", "corto": "Zona sur de Monterrey", "centro": [25.565, -100.245]},
    {"id": "santiago", "nombre": "Santiago", "corto": "Casas de campo, quintas y terrenos", "centro": [25.43, -100.15]},
    {"id": "san-pedro", "nombre": "San Pedro", "corto": "San Pedro Garza García", "centro": [25.655, -100.385]},
    {"id": "san-jeronimo", "nombre": "San Jerónimo", "corto": "Poniente de Monterrey", "centro": [25.678, -100.365]},
    {"id": "monterrey", "nombre": "Monterrey sur y centro", "corto": "Zona Tec, Brisas, Centro", "centro": [25.655, -100.29]},
    {"id": "santa-catarina", "nombre": "Santa Catarina", "corto": "Valle Poniente y alrededores", "centro": [25.66, -100.45]},
    {"id": "fuera", "nombre": "Fuera del área metropolitana", "corto": "Ranchos, bodegas y terrenos", "centro": [25.75, -100.2]},
]
SUR = ["huajuco", "sierra alta", "herradura", "laderas", "pedregal de la monta", "olivos", "vergel", "sienna",
       "bosquencinos", "sierra ventana", "valle alto", "privanzas", "rioja", "cristal", "el barro", "montell"]
CENTROS_MUNICIPIO = {"Apodaca": [25.78, -100.19], "Ramos Arizpe": [25.54, -100.95], "Hualahuises": [24.88, -99.67],
                     "General Zuazua": [25.89, -100.11]}


def zona_de(p):
    m, c = p["municipio"], p["colonia"].lower()
    if m == "Santiago":
        return "santiago"
    if m == "San Pedro Garza García":
        return "san-pedro"
    if m == "Santa Catarina":
        return "santa-catarina"
    if m == "Monterrey":
        if "san jer" in c:
            return "san-jeronimo"
        if any(k in c for k in SUR):
            return "carretera-nacional"
        return "monterrey"
    return "fuera"


def tipo_filtro(t):
    t = t.lower()
    if t.startswith("casa"):
        return "Casa"
    if t.startswith("departamento"):
        return "Departamento"
    if t.startswith("terreno"):
        return "Terreno"
    if t in ("quinta", "rancho"):
        return "Quinta o rancho"
    return "Comercial"


props = []
for p in P:
    z = zona_de(p)
    d = {
        "clave": p["clave"], "titulo": p["titulo"], "tipo": p["tipo"], "tipoFiltro": tipo_filtro(p["tipo"]),
        "colonia": p["colonia"], "municipio": p["municipio"], "zona": z,
        "precios": [{"op": x["op"], "monto": x["monto"], "texto": x["texto"]} for x in p["precios"]],
        "recamaras": p["recamaras"], "banos": p["banos"], "medios": p["medios"], "estac": p["estac"],
        "construccion": p["construccion"], "terreno": p["terreno"],
        "descripcion": p["descripcion"], "amenidades": p["amenidades"],
        "fotos": [f["g"] for f in p["fotos"]], "mini": [f["c"] for f in p["fotos"]],
        "liga": "https://inmobiliaria-de-alianza-cinco.easybroker.com/property/" + p["slug"],
    }
    if z == "fuera":
        d["centro"] = CENTROS_MUNICIPIO.get(p["municipio"], ZONAS[-1]["centro"])
    props.append(d)

# Destacadas: selección PROVISIONAL (casas y depas con más fotos, de zonas distintas). Alianza las elige.
cands = sorted([x for x in props if x["tipoFiltro"] in ("Casa", "Departamento") and len(x["fotos"]) >= 12],
               key=lambda x: -len(x["fotos"]))
usadas, dest = {}, []
for x in cands:
    if usadas.get(x["zona"], 0) < 2 and len(dest) < 6:
        dest.append(x["clave"]); usadas[x["zona"]] = usadas.get(x["zona"], 0) + 1
for x in props:
    x["destacada"] = x["clave"] in dest

# Orden: destacadas primero, luego por precio de mayor a menor dentro de cada tipo (orden simple para el prototipo)
props.sort(key=lambda x: (not x["destacada"], -(x["precios"][0]["monto"] or 0)))

zonas = [z for z in ZONAS if any(p["zona"] == z["id"] for p in props)]
cabecera = f"""/*
 * Datos del PROTOTIPO, generados automáticamente.
 * Propiedades: copia de las publicadas en la página pública de EasyBroker de Alianza ({FECHA}).
 * En la versión final se leen solas de EasyBroker cada día.
 * La agrupación de colonias en zonas y las destacadas son PROVISIONALES: las confirma Alianza.
 */
window.CONFIG = {{
  // Por confirmar con Alianza: ¿este número (el de Sofía en la demo) o el 81 1579 9003?
  whatsapp: "528134328189",
  whatsappVisible: "81 3432 8189",
  telefonoVisible: "(52) 81 1579 9003",
  lema: "Tu inversión, mi compromiso",
  fechaCopia: "{FECHA}",
}};
"""
with open(SALIDA, "w", encoding="utf-8") as f:
    f.write(cabecera)
    f.write("window.ZONAS = " + json.dumps(zonas, ensure_ascii=False, indent=1) + ";\n")
    f.write("window.PROPIEDADES = " + json.dumps(props, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(len(props), "propiedades;", {z["id"]: sum(p["zona"] == z["id"] for p in props) for z in zonas}, "destacadas:", dest)
