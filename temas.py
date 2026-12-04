#!/usr/bin/env python3
"""
Etiquetas temáticas de las fichas.

Cada tema se detecta por frases típicas en el texto completo de la resolución.
Para evitar etiquetar menciones al pasar, cada tema exige un mínimo de
apariciones (MIN). El tipo de operación investigada se detecta en todo el texto.

USO
  python3 temas.py              # muestra cuántas fichas tiene cada tema
  python3 temas.py --aplicar    # escribe la línea "temas:" en cada ficha
                                # y la columna "temas" en INDICE.csv
  python3 temas.py --ficha ID   # muestra los temas de una ficha y por qué

Las etiquetas son una ayuda para filtrar (buscar.py --tema). No reemplazan
la búsqueda en el texto completo: una ficha puede tratar un tema con palabras
que no están en la lista.
"""
import argparse, csv, glob, os, re, sys, unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))

# tema: (expresiones regulares sobre texto sin tildes y en minúsculas, mínimo de apariciones)
TEMAS = {
    "art. 1 inc. a": (r"art\w*\.? 1(o|°|º)?,? inc\w*\.? a\b|inciso a\)", 1),
    "art. 1 inc. b": (r"art\w*\.? 1(o|°|º)?,? inc\w*\.? b\b|inciso b\)", 1),
    "art. 1 inc. c": (r"art\w*\.? 1(o|°|º)?,? inc\w*\.? c\b|inciso c\)", 1),
    "art. 1 inc. e": (r"art\w*\.? 1(o|°|º)?,? inc\w*\.? e\b|inciso e\)", 1),
    "art. 1 inc. f": (r"art\w*\.? 1(o|°|º)?,? inc\w*\.? f\b|inciso f\)", 1),
    "prescripción": (r"prescrip", 3),
    "secuela de juicio / actos interruptivos": (r"secuela de juicio|actos? interruptivos?|interrump\w* (el curso de )?la prescripcion|art\w*\.? 67", 2),
    "ley penal más benigna / retroactividad": (r"ley penal mas benigna|retroactiv|benignidad|art\w*\.? 2 del c(odigo)?\.? ?p|609/19|decreto 609", 2),
    "decreto 609/19": (r"609/19|decreto 609|decreto n(o|°|º)? 609", 1),
    "comunicaciones del B.C.R.A. / ley penal en blanco": (r"comunicacion .?a.? ?\d|comunicaciones .?a|ley penal en blanco|norma(s)? (de )?complement", 3),
    "dolo / tipo subjetivo": (r"\bdolo|doloso|tipo subjetivo|aspecto subjetivo|elemento subjetivo|conocimiento y voluntad", 2),
    "culpa / negligencia": (r"\bculpa\b|culposo|negligen|imprudencia", 3),
    "error de prohibición / error de tipo": (r"error de prohibicion|error (de tipo|invencible|inevitable|vencible)", 1),
    "principio de culpabilidad / responsabilidad objetiva": (r"principio de culpabilidad|responsabilidad objetiva", 1),
    "responsabilidad de la persona jurídica y sus directivos": (r"persona (de existencia ideal|juridica)|art\w*\.? 2(o|°|º)?,? inc\w*\.? f|directores?|representantes? legal|integrantes de (los|sus) organos|organos de administracion", 3),
    "infracción formal / delito de peligro / bien jurídico": (r"infraccion formal|delito de peligro|peligro abstracto|bien juridico|lesividad|insignifican", 2),
    "fuerza mayor / imposibilidad / incumplimiento del comprador": (r"fuerza mayor|caso fortuito|imposibilidad|incumplimiento del (importador|comprador)|insolvencia|falta de pago del (importador|comprador)", 2),
    "inconstitucionalidad / principio de legalidad": (r"inconstitucional|principio de legalidad", 2),
    "nulidad": (r"nulidad", 3),
    "plazo razonable": (r"plazo razonable|duracion del proceso|duracion razonable", 2),
    "non bis in idem / cosa juzgada": (r"non bis in idem|ne bis in idem|cosa juzgada", 2),
    "monto / graduación de la multa": (r"monto de la multa|graduacion|minimo legal|proporcional|razonabilidad|desproporcion", 3),
    "multa en moneda extranjera / conversión a pesos": (r"conversion a pesos|convert\w* (a|en) pesos|multa (expresada |fijada )?en (moneda extranjera|dolares)|tipo de cambio (vendedor|comprador|del dia|vigente)|cotizacion", 2),
    "condena condicional / inhabilitación": (r"condena(cion)? condicional|art\w*\.? 26 del c|suspension del cumplimiento|inhabilitacion", 2),
    "costas (eximición)": (r"razon (plausible|fundada|suficiente) para litigar|costas (en el orden causado|por su orden)|exim\w* (de|del pago de las) costas|eximicion de costas", 1),
}

ESPECIALES = {}

# Tipo de operación investigada (se busca en todo el texto).
MATERIAS = {
    "exportaciones: falta de ingreso o liquidación de divisas": r"permiso(s)? de embarque|exportador|ingreso (y|e) liquidacion|ingreso de (las )?divisas|liquidacion de (las )?divisas",
    "importaciones / pagos al exterior": r"importaci|despacho a plaza|pago anticipado",
    "compraventa de moneda sin autorización (casas de cambio, cuevas)": r"casa de cambio|agencia de cambio|entidad no autorizada|sin autorizacion del b|arbolito|cueva|compraventa de moneda extranjera",
    "egreso de divisas / transferencias al exterior": r"egreso de divisas|transferencias? al exterior|giros? al exterior|atesoramiento|formacion de activos externos",
}

MATERIA_LIMITE = 0
MATERIA_MIN = 2




def normal(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", s)


def separar(raw):
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    return (m.group(1), raw[m.end():]) if m else ("", raw)


BOILERPLATE = []


def detectar(cuerpo):
    t = normal(cuerpo)
    for b in BOILERPLATE:
        t = re.sub(b, " ", t)
    temas, motivo = [], {}
    for tema, (pat, minimo) in TEMAS.items():
        hits = [m.group(0) for m in re.finditer(pat, t)]
        if tema in ESPECIALES:
            ok = bool(re.search(ESPECIALES[tema], t))
        else:
            ok = len(hits) >= minimo
        if ok:
            temas.append(tema)
            motivo[tema] = sorted(set(hits))[:5]
    cab = t[:MATERIA_LIMITE] if MATERIA_LIMITE else t
    materias = [m for m, pat in MATERIAS.items() if len(re.findall(pat, cab)) >= MATERIA_MIN]
    return temas, materias, motivo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--ficha")
    a = ap.parse_args()
    fichas = sorted(glob.glob(os.path.join(BASE, "textos", "*.md")))
    if a.ficha:
        fichas = [os.path.join(BASE, "textos", a.ficha + ".md")]
    conteo, por_id = {}, {}
    for f in fichas:
        raw = open(f, encoding="utf-8").read()
        meta, cuerpo = separar(raw)
        temas, materias, motivo = detectar(cuerpo)
        fid = os.path.basename(f)[:-3]
        por_id[fid] = (temas, materias)
        for x in temas + materias:
            conteo[x] = conteo.get(x, 0) + 1
        if a.ficha:
            print(f"{fid}\n  materia: {', '.join(materias) or '-'}")
            for tma in temas:
                print(f"  {tma}: {', '.join(motivo[tma])}")
        if a.aplicar:
            linea = "temas: " + (" | ".join(materias + temas) or "-")
            meta = re.sub(r"\ntemas: .*", "", "\n" + meta).lstrip("\n")
            meta = meta.replace("\notros_temas:", "\n" + linea + "\notros_temas:", 1) if "\notros_temas:" in "\n" + meta else meta + "\n" + linea
            open(f, "w", encoding="utf-8").write("---\n" + meta + "\n---\n" + cuerpo)
    if not a.ficha:
        print(f"Fichas: {len(fichas)}")
        for k, v in sorted(conteo.items(), key=lambda x: -x[1]):
            print(f"  {v:4d}  {k}")
    if a.aplicar:
        ruta = os.path.join(BASE, "INDICE.csv")
        filas = list(csv.reader(open(ruta, encoding="utf-8-sig"), delimiter=";"))
        cab = filas[0]
        if "temas" not in cab:
            cab.append("temas")
            for fl in filas[1:]:
                fl.append("")
        i = cab.index("temas")
        for fl in filas[1:]:
            if fl[0] in por_id:
                tm, ma = por_id[fl[0]]
                fl[i] = " | ".join(ma + tm)
        csv.writer(open(ruta, "w", newline="", encoding="utf-8-sig"), delimiter=";").writerows(filas)
        print("Aplicado en fichas e INDICE.csv")


if __name__ == "__main__":
    main()
