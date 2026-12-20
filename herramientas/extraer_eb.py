"""Lee la página pública de EasyBroker de Alianza y saca lo público de cada propiedad.
Uso: python3 -I extraer_eb.py <carpeta_trabajo>
Solo usa lo que ya está publicado en la web (nada de campos internos)."""
import sys, re, html, json, time, urllib.request, os

W = sys.argv[1]
BASE = "https://inmobiliaria-de-alianza-cinco.easybroker.com"
UA = {"User-Agent": "Mozilla/5.0 (prototipo)"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def texto(fragmento):
    s = re.sub(r"<br\s*/?>", "\n", fragmento)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    return "\n".join(l.strip() for l in s.split("\n")).strip()


def numero(s):
    m = re.search(r"[\d,.]+", s or "")
    if not m:
        return None
    v = m.group(0).replace(",", "")
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except ValueError:
        return None


sitemap = get(BASE + "/sitemap.xml")
urls = sorted(set(re.findall(r"<loc>([^<]*/property/[^<]*)</loc>", sitemap)))
os.makedirs(os.path.join(W, "html"), exist_ok=True)
props = []
for i, url in enumerate(urls):
    slug = url.rsplit("/", 1)[-1]
    ruta = os.path.join(W, "html", slug + ".html")
    if os.path.exists(ruta):
        s = open(ruta, encoding="utf-8").read()
    else:
        try:
            s = get(url)
        except Exception as e:  # noqa
            print("falló", url, e, file=sys.stderr)
            continue
        open(ruta, "w", encoding="utf-8").write(s)
        time.sleep(0.8)

    titulo = texto((re.search(r'<h1 class="title">(.*?)</h1>', s, re.S) or [None, ""])[1])
    loc = texto((re.search(r'<h2 class="location">(.*?)</h2>', s, re.S) or [None, ""])[1])
    precios = []
    for pm in re.finditer(r'<li class="price-type">(.*?)</li>', s, re.S):
        bloque = pm.group(1)
        monto = texto((re.search(r'listing-type-price">(.*?)</span>', bloque, re.S) or [None, ""])[1])
        tipo_op = texto((re.search(r'listing-type">(.*?)</small>', bloque, re.S) or [None, ""])[1])
        moneda = "USD" if "USD" in monto else "MXN"
        precios.append({"op": "renta" if "Renta" in tipo_op else "venta", "monto": numero(monto), "moneda": moneda,
                        "texto": monto})
    det = {}
    dm = re.search(r'<div id="main_features".*?</ul>(.*?)</div>\s*</div>', s, re.S)
    for li in re.findall(r"<li[^>]*>(.*?)</li>", s, re.S):
        t = texto(li)
        m = re.match(r"^(Tipo|ID|Antigüedad|Recámaras|Baños|Medios baños|Estacionamientos|Pisos|Construcción|Terreno|Superficie construida|Superficie del terreno|Mantenimiento|Piso|Fondo del terreno|Frente del terreno):\s*(.+)$", t)
        if m and m.group(1) not in det:
            det[m.group(1)] = m.group(2).strip()
    feats = texto((re.search(r'<div id="main_features" class="main-features">(.*?)</div>', s, re.S) or [None, ""])[1])
    m2c = re.search(r"([\d,.]+) m²\s*de construcción", feats)
    m2t = re.search(r"([\d,.]+) m²\s*de terreno", feats)
    est = re.search(r"(\d+) Estacionamiento", feats)
    desc = (re.search(r'<div id="description".*?<div class="info">(.*?)</div>', s, re.S) or [None, ""])[1]
    amen = []
    am = re.search(r'<div class="amenities summary-section">(.*?)<div id="video"', s, re.S)
    if am:
        amen = [texto(x) for x in re.findall(r"<li>(.*?)</li>", am.group(1), re.S)]
    clave = det.get("ID") or ""
    fotos = []
    for big, tmb in re.findall(r'<img class="rsImg"[^>]*data-rsbigimg="([^"]+)"[^>]*data-rsTmb="([^"]+)"', s):
        fotos.append({"g": html.unescape(big), "c": html.unescape(tmb)})
    # primera foto (portada) suele venir sin data-rsbigimg con la misma estructura; asegurar que esté
    primera = re.search(r'<img class="rsImg"[^>]*src="([^"]+)"', s)
    partes = [p.strip() for p in loc.split(",")]
    props.append({
        "clave": clave, "slug": slug, "titulo": titulo, "colonia": partes[0] if partes else "",
        "municipio": partes[1] if len(partes) > 1 else "", "estado": partes[2] if len(partes) > 2 else "",
        "tipo": det.get("Tipo", ""), "precios": precios,
        "recamaras": numero(det.get("Recámaras")), "banos": numero(det.get("Baños")),
        "medios": numero(det.get("Medios baños")), "estac": int(est.group(1)) if est else None,
        "construccion": numero(m2c.group(1)) if m2c else None, "terreno": numero(m2t.group(1)) if m2t else None,
        "descripcion": texto(desc), "amenidades": amen, "fotos": fotos,
    })
    print(f"{i+1}/{len(urls)} {clave} {len(fotos)} fotos · {loc}", file=sys.stderr)

json.dump(props, open(os.path.join(W, "propiedades.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(props), "propiedades")
