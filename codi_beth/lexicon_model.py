"""
Enfocament 1: model de sentiment basat en lexicon (ML-SentiCon + diccionari del domini).
Es pot importar des d'altres scripts o executar directament per provar-lo.
"""
import re
import xml.etree.ElementTree as ET
from collections import defaultdict

import pandas as pd
import spacy

# --- Paràmetres del model -------------------------------------------------
NEGADORS = {"no", "mai", "gens", "ni", "tampoc", "sense"}
FINESTRA = 3          # quantes paraules després d'un negador s'inverteixen
TALLS = {"però"}      # paraules que tallen la negació (a més de la puntuació)


# ---  Diccionari ----------------------------------------------------------
def carregar_lexicon(xml="senticon.ca.xml", domini="lexicon_domini.csv"):
    """Retorna un diccionari {lema: polaritat}."""
    valors = defaultdict(list)
    for lema in ET.parse(xml).getroot().iter("lemma"):
        text = lema.text.strip()
        if "_" not in text:                       # descartem expressions de diverses paraules
            valors[text].append(float(lema.get("pol")))
    # Si un lema surt amb diverses categories ('brut' adjectiu i nom), en fem la mitjana
    lexicon = {lema: sum(v) / len(v) for lema, v in valors.items()}

    # El diccionari del domini té prioritat: afegeix paraules noves i corregeix les existents
    dom = pd.read_csv(domini, encoding="utf-8-sig")
    for lema, pol in zip(dom["lema"], dom["polaritat"]):
        lexicon[lema.strip()] = float(pol)
    return lexicon


# ---  Normalització del text ----------------------------------------------
LLETRA = "a-zàèéíïòóúüç"
GEMINADA_MAL_ESCRITA = re.compile(rf"(?<=[{LLETRA}])l[.\-]l(?=[{LLETRA}])")

def normalitza(text):
    text = text.replace("’", "'").replace("´", "'")          # apòstrofs tipogràfics -> apòstrof normal
    text = GEMINADA_MAL_ESCRITA.sub("l·l", text)              # col.legi / col-legi -> col·legi
    return text


# ---  Puntuació d'una ressenya --------------------------------------------
nlp = spacy.load("ca_core_news_sm", disable=["ner", "parser"])
LEXICON = carregar_lexicon()

def puntua(text, explica=False):
    doc = nlp(normalitza(text))
    total = 0.0
    queden = 0                                   # paraules que encara cauen dins la negació
    for t in doc:
        paraula, lema = t.lower_, t.lemma_.lower()

        if t.is_punct or paraula in TALLS:       # la negació s'acaba a la puntuació o amb 'però'
            queden = 0
            continue

        if paraula in NEGADORS:                  # 'no ... gens' = una sola negació (concordança negativa)
            queden = FINESTRA
            if explica:
                print(f"    {t.text:14} NEGACIÓ -> s'inverteixen les {FINESTRA} paraules següents")
            continue

        pol = LEXICON.get(lema, 0.0)
        invertida = queden > 0 and pol != 0
        if invertida:
            pol = -pol
        if queden > 0:
            queden -= 1
        total += pol

        if explica and pol != 0:
            nota = "  (invertida per la negació)" if invertida else ""
            print(f"    {t.text:14} lema '{lema}'  {pol:+.3f}{nota}")
    return total


def classifica(puntuacio):
    if puntuacio > 0:
        return "positiu"
    if puntuacio < 0:
        return "negatiu"
    return "neutre"


# ---  Proves -----------------------------------------------------------------
if __name__ == "__main__":
    print("Paraules al lexicon:", len(LEXICON))
    proves = [
        "El menjar era boníssim i el servei excel·lent.",
        "No m'ha agradat gens.",
        "El menjar no era dolent.",
        "Un servei excel.lent i molt amable.",
        "Tot molt car i el peix estava fred.",
        "Plats cremats i cambrers lents. Pèssim.",
        "No era car, però era bo.",
        "Vam dinar dissabte amb la família.",
        "Mai més hi tornarem.",
    ]
    for frase in proves:
        print(f"\n{frase}")
        p = puntua(frase, explica=True)
        print(f"  => puntuació {p:+.3f} -> {classifica(p).upper()}")