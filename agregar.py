#!/usr/bin/env python3
"""
Incorpora sentencias nuevas del régimen penal cambiario a la base.

USO
  python3 agregar.py CARPETA_CON_PDFS_O_TXT [--aplicar]

Sin --aplicar solo muestra la clasificación propuesta (no modifica nada).
Con --aplicar crea las fichas en textos/, agrega las filas a INDICE.csv y
registra las descartadas en DESCARTADAS.csv.

Pasos que hace:
  1. Convierte los PDF a texto (pdftotext -layout); acepta también .txt.
  2. Detecta duplicados contra la base (mismo registro y sala, y mismo
     expediente o mismo VISTOS) y entre los archivos nuevos.
  3. Clasifica cada resolución:
       BASE   causa por la ley 19.359 (t.o. ley 24.144) resuelta en acuerdo,
              con votación "a la cuestión planteada" (sentencias de condena o
              absolución, nuevas sentencias tras reenvío, multas, prescripciones
              y nulidades dictadas al revisar la sentencia).
       FUERA  no es cambiaria, o resuelve honorarios, competencia,
              recusaciones o concesiones de recursos extraordinarios/casación.
       REVISAR cambiaria con formato "VISTOS" (en principio interlocutoria).
  4. Imprime un resumen. Los casos REVISAR deben decidirse leyendo la
     resolución (Claude) antes de aplicar; se pueden forzar con
     --incluir ARCHIVO[,ARCHIVO] o --excluir ARCHIVO[,ARCHIVO].
"""
import argparse, csv, difflib, glob, os, re, subprocess, sys, tempfile, unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
TEXTOS = os.path.join(BASE, "textos")
MESES = {m: i + 1 for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def norm(t):
    return re.sub(r"\s+", " ", t)


def low(t):
    return norm(sin_tildes(t).lower())


def letras(t):
    return re.sub(r"[^a-z]", "", low(t))[:300]


def vistos(t):
    m = re.search(r"V\s?I\s?S\s?T\s?[OQ]\s?S?\s?:", t)
    return t[m.end():m.end() + 900] if m else t[:900]


def resuelve(t):
    ms = [m.start() for m in re.finditer(r"RESUELV|resuelv", t)]
    return t[ms[-1]:ms[-1] + 1500] if ms else ""


def datos_nombre(nombre, texto):
    b = nombre.replace("Reg.SIGJ ", "").replace("Reg.", "").replace(".-", "-")
    m = re.search(r"(\d{1,4})[ -](\d{2})(?:\.([AB]))?(?:\s+\w+)?$", b.strip())
    if not m:
        return None
    num, yy, sala = str(int(m.group(1))), m.group(2), m.group(3)
    if not sala:
        s = re.search(r"sala\s*[“\"'«]?\s*([AB])\s*[”\"'»]", texto[:4000], re.I)
        sala = s.group(1).upper() if s else "?"
    return num, yy, sala


def expediente(raw):
    m = re.search(r"CPE\s?\d{1,7}/\d{4}(?:/[\dL]+)*(?:/CA\d{1,2})?", re.sub(r"\s+", "", raw[:5000]))
    return m.group(0) if m else ""


def leer_base():
    fichas = []
    for f in glob.glob(os.path.join(TEXTOS, "*.md")):
        raw = open(f, encoding="utf-8", errors="ignore").read()
        m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
        meta = dict(l.split(": ", 1) for l in m.group(1).splitlines() if ": " in l)
        cuerpo = norm(raw[m.end():])
        fichas.append(dict(reg=meta["registro"], sala=meta["sala"], exp=meta.get("expediente", ""),
                           vistos=vistos(cuerpo), id=meta["id"]))
    return fichas


def mismo(a, b):
    if a["reg"] != b["reg"] or not (a["sala"] == b["sala"] or "?" in (a["sala"], b["sala"])):
        return False
    if a["exp"] and a["exp"] not in ("", "s/d") and a["exp"] == b["exp"]:
        return True
    return difflib.SequenceMatcher(None, letras(a["vistos"]), letras(b["vistos"])).ratio() > 0.75


def clasificar(r):
    t = low(r["texto"])
    res = low(r["res"])[:400]
    if not re.search(r"19\.?\s?359|24\.?\s?144", t):
        return "FUERA", "No es una causa del régimen penal cambiario"
    if re.search(r"honorarios", res[:200]):
        return "FUERA", "Honorarios"
    if re.search(r"continuar entendiendo|competencia", res[:200]):
        return "FUERA", "Competencia"
    if re.search(r"recusacion|excusacion", res[:200]):
        return "FUERA", "Recusación o excusación"
    if re.search(r"conceder el recurso (extraordinario|de casacion)|recurso extraordinario", res[:200]):
        return "FUERA", "Concesión o rechazo de recurso extraordinario o de casación"
    cab = t[:4000]
    acuerdo = re.search(r"reunidos en acuerdo|para considerar (el|los) recursos? de apelacion interpuestos? en los autos", cab)
    if acuerdo and "cuestion planteada" in t:
        return "BASE", "sentencia (régimen penal cambiario)"
    return "REVISAR", "Cambiaria sin formato de acuerdo (posible interlocutoria)"


def metadatos(r, tipo):
    t = norm(r["texto"])
    tl = low(t)
    fecha = "20" + r["yy"]
    m = re.search(r"dias del mes de (" + "|".join(MESES) + r")", tl[:5000])
    if m:
        fecha = f"20{r['yy']}-{MESES[m.group(1)]:02d}"
    rl = low(r["res"])[:250]
    resultado = ("parcial" if "parcialmente" in rl else "revoca" if re.search(r"revocar|absolver|dejar sin efecto", rl)
                 else "confirma" if "confirmar" in rl else "modifica multa" if "modificar el monto" in rl
                 else "nulidad" if "nulidad" in rl else "otro")
    J = [nm for nm, p in [("Hornos", "hornos"), ("Robiglio", "robiglio"), ("Grabivker", "grabivker"), ("Bonzón", "bonzon"),
                          ("Repetto", "repetto"), ("Iglesias", "iglesias")]
         if re.search(r"cuestion planteada,? (el|la) senora? juez de camara doctora? [a-z\. ]{0,40}" + p, tl)]
    c = re.search(r"autos caratulados:?\s*[“\"«]?([^”\"»]{5,180})", t[:6000])
    return fecha, resultado, ", ".join(J) or "s/d", (c.group(1).strip(" ,.") if c else "")


def limpiar(t):
    t = re.sub(r"#\d{6,}#\d{6,}#\d{10,}", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--incluir", default="")
    ap.add_argument("--excluir", default="")
    ap.add_argument("--tipo", action="append", default=[], help="ARCHIVO=tipo para forzar el tipo de una incluida")
    a = ap.parse_args()
    incluir = {x.strip() for x in a.incluir.split(",") if x.strip()}
    excluir = {x.strip() for x in a.excluir.split(",") if x.strip()}
    tipos_forzados = dict(x.split("=", 1) for x in a.tipo)

    tmp = tempfile.mkdtemp()
    nuevos = []
    for f in sorted(glob.glob(os.path.join(a.carpeta, "**", "*"), recursive=True)):
        ext = os.path.splitext(f)[1].lower()
        if ext not in (".pdf", ".txt"):
            continue
        nombre = os.path.splitext(os.path.basename(f))[0]
        if ext == ".pdf":
            out = os.path.join(tmp, nombre + ".txt")
            subprocess.run(["pdftotext", "-layout", f, out], check=False)
            if not os.path.exists(out):
                print(f"ERROR al convertir {f}")
                continue
            raw = open(out, encoding="utf-8", errors="ignore").read()
        else:
            raw = open(f, encoding="utf-8", errors="ignore").read()
        t = norm(raw)
        d = datos_nombre(nombre, t)
        if not d:
            print(f"NOMBRE NO RECONOCIDO (se espera registro-año, p. ej. 185-24 o Reg.185-24.B): {nombre}")
            continue
        num, yy, sala = d
        nuevos.append(dict(archivo=nombre, reg=f"{num}-{yy}", num=num, yy=yy, sala=sala, exp=expediente(raw),
                           vistos=vistos(t), res=resuelve(t), texto=raw))

    base = leer_base()
    resultado = {"BASE": [], "FUERA": [], "REVISAR": [], "DUPLICADA": []}
    vistos_nuevos = []
    for r in nuevos:
        dup = next((b["id"] for b in base if mismo(r, b)), None) or \
            next((n["archivo"] for n in vistos_nuevos if mismo(r, n)), None)
        if dup:
            resultado["DUPLICADA"].append((r, f"ya está como {dup}"))
            continue
        vistos_nuevos.append(r)
        cat, motivo = clasificar(r)
        if r["archivo"] in incluir:
            cat, motivo = "BASE", "sentencia (régimen penal cambiario)"
        if r["archivo"] in excluir:
            cat, motivo = "FUERA", "Excluida manualmente: " + motivo
        if r["archivo"] in tipos_forzados:
            motivo = tipos_forzados[r["archivo"]]
        resultado[cat].append((r, motivo))

    for cat in ("BASE", "REVISAR", "FUERA", "DUPLICADA"):
        print(f"\n== {cat}: {len(resultado[cat])}")
        for r, m in resultado[cat]:
            print(f"  {r['archivo']:24s} Sala {r['sala']}  {m}")

    if not a.aplicar:
        print("\n(Simulación: no se modificó nada. Resolver los REVISAR y repetir con --aplicar.)")
        return
    if resultado["REVISAR"]:
        sys.exit("\nHay casos REVISAR sin decidir. Usar --incluir o --excluir antes de --aplicar.")

    indice = os.path.join(BASE, "INDICE.csv")
    filas = list(csv.reader(open(indice, encoding="utf-8-sig"), delimiter=";"))
    ids = {f[0] for f in filas[1:]}
    for r, tipo in resultado["BASE"]:
        fecha, res, jueces, imp = metadatos(r, tipo)
        rid = f"20{r['yy']}-{r['sala']}-{int(r['num']):04d}"
        k = 2
        while rid in ids:
            rid = f"20{r['yy']}-{r['sala']}-{int(r['num']):04d}-{k}"
            k += 1
        ids.add(rid)
        filas.append([rid, r["reg"], r["sala"], fecha, "20" + r["yy"], tipo, res, imp, jueces,
                      r["exp"], r["archivo"], "agregar.py", ""])
        cab = (f"---\nid: {rid}\nregistro: {r['reg']}\nsala: {r['sala']}\nfecha: {fecha}\ntipo: {tipo}\n"
               f"otros_temas: -\nresultado: {res}\nimputado: {imp or 's/d'}\njueces: {jueces}\n"
               f"expediente: {r['exp'] or 's/d'}\narchivo_original: {r['archivo']}\n---\n\n")
        open(os.path.join(TEXTOS, rid + ".md"), "w", encoding="utf-8").write(cab + limpiar(r["texto"]) + "\n")
        print(f"  + {rid}")
    cab, cuerpo = filas[0], sorted(filas[1:], key=lambda x: (x[3], x[0]))
    w = csv.writer(open(indice, "w", newline="", encoding="utf-8-sig"), delimiter=";")
    w.writerow(cab)
    w.writerows(cuerpo)
    desc = os.path.join(BASE, "DESCARTADAS.csv")
    with open(desc, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        for r, m in resultado["FUERA"]:
            w.writerow([r["archivo"], r["reg"], r["sala"], m])
    print(f"\nAgregadas {len(resultado['BASE'])}; descartadas {len(resultado['FUERA'])}; "
          f"duplicadas {len(resultado['DUPLICADA'])}. Total en la base: {len(cuerpo)}.")


if __name__ == "__main__":
    main()
