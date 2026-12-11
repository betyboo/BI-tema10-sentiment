"""
Pas 2 del lexicon: buscar a train.csv paraules del domini que no són a ML-SentiCon.
Només fem servir train.csv, mai test.csv (per evitar fuga de dades).
"""
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter

import pandas as pd
import spacy

# 1. Carregar spaCy (desactivem el que no necessitem perquè vagi més ràpid)
nlp = spacy.load("ca_core_news_sm", disable=["ner", "parser"])

# 2. Lemes que ja són al diccionari ML-SentiCon
arbre = ET.parse("senticon.ca.xml")
lemes_lexicon = {l.text.strip() for l in arbre.getroot().iter("lemma")}
print("Lemes al diccionari:", len(lemes_lexicon))

# 3. Llegir NOMÉS el conjunt d'entrenament
train = pd.read_csv("../train.csv", encoding="utf-8-sig")
n_classe = train["sentiment_real"].value_counts()
print("Ressenyes per classe a train:", n_classe.to_dict())

# 4. Per a cada ressenya, obtenir el conjunt de lemes amb significat
CATEGORIES = {"ADJ", "VERB", "NOUN", "ADV"}           # adjectius, verbs, noms i adverbis
PARAULA = re.compile(r"[a-zàèéíïòóúüç·]+")              # només lletres (inclou la ela geminada)

def lemes_ressenya(doc):
    lemes = set()
    for t in doc:
        lema = t.lemma_.lower()
        if t.pos_ in CATEGORIES and not t.is_stop and len(lema) > 2 and PARAULA.fullmatch(lema):
            lemes.add(lema)
    return lemes

comptes = {classe: Counter() for classe in n_classe.index}
print("Analitzant ressenyes amb spaCy (pot trigar un minut)...")
for doc, classe in zip(nlp.pipe(train["text"], batch_size=200), train["sentiment_real"]):
    comptes[classe].update(lemes_ressenya(doc))

# 5. Calcular, per a cada lema que NO és al diccionari, com de típic és de cada classe
n_neg, n_pos = n_classe["negatiu"], n_classe["positiu"]
files = []
for lema in set(comptes["negatiu"]) | set(comptes["positiu"]):
    if lema in lemes_lexicon:
        continue
    neg, pos = comptes["negatiu"][lema], comptes["positiu"][lema]
    pct_neg = (neg + 1) / (n_neg + 2)                    # suavitzat: +1 per no dividir mai per 0
    pct_pos = (pos + 1) / (n_pos + 2)
    files.append({
        "lema": lema,
        "ressenyes_neg": neg,
        "ressenyes_pos": pos,
        "pct_neg": round(100 * neg / n_neg, 1),
        "pct_pos": round(100 * pos / n_pos, 1),
        "puntuacio": round(math.log2(pct_neg / pct_pos), 2),  # >0: més típic de negatives
    })
cand = pd.DataFrame(files)

# 6. Triar les millors candidates de cada tipus
negatives = (cand[(cand["ressenyes_neg"] >= 5) & (cand["puntuacio"] >= 1)]
             .sort_values("puntuacio", ascending=False).head(40))
positives = (cand[(cand["ressenyes_pos"] >= 30) & (cand["puntuacio"] <= -1)]
             .sort_values("puntuacio").head(40))

# 7. Desar-ho (per documentar el procés) i mostrar-ho
negatives.assign(tipus="negativa").to_csv("candidats_domini.csv", index=False, encoding="utf-8-sig")
positives.assign(tipus="positiva").to_csv("candidats_domini.csv", index=False, encoding="utf-8-sig", mode="a", header=False)

pd.set_option("display.width", 120)
print("\n=== CANDIDATES NEGATIVES ===")
print(negatives.to_string(index=False))
print("\n=== CANDIDATES POSITIVES ===")
print(positives.to_string(index=False))