"""
Pas 4 del lexicon:
  A) triar el llindar de la zona neutra amb train.csv
  B) aplicar el model a test.csv, mesurar el temps i desar prediccions_lexicon.csv
  C) calcular les mètriques i comparar-les amb el baseline
"""
import os
import time

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from lexicon_model import puntua          

ETIQUETES = ["positiu", "neutre", "negatiu"]
LLINDARS = [0, 0.1, 0.25, 0.5, 0.75, 1.0]


def classifica(puntuacio, llindar):
    """Neutre si la puntuació cau dins la zona (-llindar, +llindar)."""
    if puntuacio > llindar:
        return "positiu"
    if puntuacio < -llindar:
        return "negatiu"
    return "neutre"


def f1_macro(real, predit):
    return f1_score(real, predit, labels=ETIQUETES, average="macro", zero_division=0)


# ---------------------------------------------------------------------------
# A) Triar el llindar amb train.csv (mai amb test.csv)
# ---------------------------------------------------------------------------
train = pd.read_csv("../train.csv", encoding="utf-8-sig")
print(f"A) Puntuant les {len(train)} ressenyes de train (pot trigar uns minuts)...")
puntuacions_train = [puntua(text) for text in train["text"]]

print("\n   Llindar | F1 macro (train)")
resultats = []
for llindar in LLINDARS:
    predit = [classifica(p, llindar) for p in puntuacions_train]
    f1 = f1_macro(train["sentiment_real"], predit)
    resultats.append((llindar, f1))
    print(f"   {llindar:7} | {f1:.3f}")

millor_llindar, millor_f1 = max(resultats, key=lambda r: r[1])
print(f"\n   Llindar triat: {millor_llindar} (F1 macro a train = {millor_f1:.3f})")

# ---------------------------------------------------------------------------
# B) Aplicar el model a test.csv i mesurar el temps de cada ressenya
# ---------------------------------------------------------------------------
test = pd.read_csv("../test.csv", encoding="utf-8-sig")
print(f"\nB) Puntuant les {len(test)} ressenyes de test...")
puntuacions, temps = [], []
for text in test["text"]:
    inici = time.perf_counter()
    puntuacions.append(puntua(text))
    temps.append((time.perf_counter() - inici) * 1000)       # en mil·lisegons

test["puntuacio"] = puntuacions
test["sentiment_predit"] = [classifica(p, millor_llindar) for p in puntuacions]
test["temps_ms"] = [round(t, 3) for t in temps]
test["cost_eur"] = 0.0                                         # s'executa en local: sense cost d'API

os.makedirs("../prediccions", exist_ok=True)
test[["id", "sentiment_predit", "temps_ms", "cost_eur"]].to_csv(
    "../prediccions/prediccions_lexicon.csv", index=False, encoding="utf-8-sig")
test[["id", "text", "sentiment_real", "puntuacio", "sentiment_predit"]].to_csv(
    "/detall_lexicon.csv", index=False, encoding="utf-8-sig")
print("   Desat: ../prediccions/prediccions_lexicon.csv i ../detall_lexicon.csv")

# ---------------------------------------------------------------------------
# C) Mètriques sobre test.csv i comparació amb el baseline
# ---------------------------------------------------------------------------
real = test["sentiment_real"]
predit = test["sentiment_predit"]
baseline = ["positiu"] * len(test)                             # "model" que diu sempre positiu

print("\nC) RESULTATS SOBRE TEST")
print(f"   Ressenyes sense cap paraula del lexicon (puntuació 0): {(test['puntuacio'] == 0).sum()}")
print(f"   Temps mitjà per ressenya: {test['temps_ms'].mean():.2f} ms | Temps total: {test['temps_ms'].sum() / 1000:.1f} s")

print("\n                 Accuracy | F1 macro")
print(f"   Baseline     |  {accuracy_score(real, baseline):.3f}   |  {f1_macro(real, baseline):.3f}")
print(f"   Lexicon      |  {accuracy_score(real, predit):.3f}   |  {f1_macro(real, predit):.3f}")

print("\n   Resultats per classe (lexicon):")
print(classification_report(real, predit, labels=ETIQUETES, digits=3, zero_division=0))

print("   Matriu de confusió (files = real, columnes = predit):")
matriu = confusion_matrix(real, predit, labels=ETIQUETES)
print(pd.DataFrame(matriu, index=ETIQUETES, columns=ETIQUETES).to_string())