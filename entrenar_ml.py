import os
import time
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import classification_report, f1_score, accuracy_score

# 1. Carregar dades (només fem servir 'text' i 'sentiment_real')
train_df = pd.read_csv("train.csv")
test_df = pd.read_csv("test.csv")

X_train = train_df["text"].fillna("")
y_train = train_df["sentiment_real"]
X_test = test_df["text"].fillna("")
y_test = test_df["sentiment_real"]

# Stopwords bàsiques en català (sense eliminar negacions com 'no', 'ni', 'gens', 'mai'!)
stopwords_ca = [
    "a", "al", "als", "amb", "cap", "com", "d", "de", "del", "dels", "des",
    "el", "els", "em", "en", "ens", "entre", "era", "eren", "es", "et", "fins",
    "ha", "han", "hem", "heu", "hi", "ho", "i", "l", "la", "les", "li", "llur",
    "lo", "los", "m", "me", "mes", "meu", "meva", "molt", "molta", "molts",
    "n", "na", "ne", "nosaltres", "o", "on", "pel", "pels", "per", "però",
    "perquè", "puc", "que", "què", "qui", "s", "sa", "se", "ses", "seu", "seva",
    "si", "sóc", "som", "son", "són", "sou", "t", "te", "tes", "teu", "teva",
    "un", "una", "unes", "uns", "us", "va", "vaig", "van", "vas", "veu", "vosaltres"
]

# 2. Definir els 3 models clàssics
models = {
    "Multinomial Naive Bayes": MultinomialNB(alpha=0.5),
    "Regressió Logística (balanced)": LogisticRegression(
        class_weight="balanced", max_iter=1000, C=1.0, random_state=42
    ),
    "Linear SVM (balanced)": LinearSVC(
        class_weight="balanced", C=0.5, random_state=42
    )
}

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
millor_nom = None
millor_f1 = -1
millor_pipeline = None

print("=== VALIDACIÓ CREUADA A TRAIN (5-Fold, mètrica: F1-macro) ===")
for nom, clf in models.items():
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),      # Unigrames + bigrames (ex. "no recomano", "molt bo")
            min_df=3,                # Ignora paraules que surten menys de 3 cops
            max_df=0.90,
            sublinear_tf=True,
            stop_words=stopwords_ca
        )),
        ("clf", clf)
    ])
    scores = cross_val_score(pipe, X_train, y_train, cv=skf, scoring="f1_macro")
    print(f"{nom:32s} -> F1-macro CV: {scores.mean():.4f} (±{scores.std():.4f})")
    
    if scores.mean() > millor_f1:
        millor_f1 = scores.mean()
        millor_nom = nom
        millor_pipeline = pipe

print(f"\n>>> Model seleccionat: {millor_nom}")

# 3. Entrenar el model guanyador amb tot el train i predir sobre test
millor_pipeline.fit(X_train, y_train)

inici = time.perf_counter()
y_pred = millor_pipeline.predict(X_test)
fi = time.perf_counter()

temps_total_ms = (fi - inici) * 1000
temps_per_ressenya_ms = round(temps_total_ms / len(X_test), 4)

# 4. Avaluació contra el baseline (predir sempre 'positiu')
y_baseline = ["positiu"] * len(y_test)

print("\n=== RESULTATS A TEST.CSV ===")
print(f"Baseline (sempre positiu) -> Accuracy: {accuracy_score(y_test, y_baseline):.4f} | F1-macro: {f1_score(y_test, y_baseline, average='macro'):.4f}")
print(f"{millor_nom:25s} -> Accuracy: {accuracy_score(y_test, y_pred):.4f} | F1-macro: {f1_score(y_test, y_pred, average='macro'):.4f}")
print(f"Temps d'inferència per ressenya: {temps_per_ressenya_ms} ms\n")
print("Informe detallat per classe:")
print(classification_report(y_test, y_pred, digits=4))

# 5. Guardar CSV amb el format exacte 
os.makedirs("prediccions", exist_ok=True)
sortida = pd.DataFrame({
    "id": test_df["id"],
    "sentiment_predit": y_pred,
    "temps_ms": temps_per_ressenya_ms,
    "cost_eur": 0.0
})
sortida.to_csv("prediccions/prediccions_ml.csv", index=False)
print("Fitxer desat correctament a: prediccions/prediccions_ml.csv")