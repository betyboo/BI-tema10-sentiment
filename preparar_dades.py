"""
Preparació de la base comuna - Tema 10 BI
Genera train.csv (80%) i test.csv (20%) a partir de GuiaCat (Projecte AINA).
"""
import re
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

LLAVOR = 42
URL = "https://huggingface.co/datasets/projecte-aina/GuiaCat/resolve/main/"

# 1. Descarregar i ajuntar les tres parts originals de GuiaCat
parts = [pd.read_csv(URL + nom) for nom in ["train.csv", "dev.csv", "test.csv"]]
df = pd.concat(parts, ignore_index=True)
print("Ressenyes originals:", len(df))

# 2. Posar noms de columnes en català i treure la mitjana (no la fem servir)
df = df.rename(columns={
    "service": "servei",
    "food": "menjar",
    "price-quality": "qualitat_preu",
    "environment": "ambient",
}).drop(columns=["avg"])

# 3. Neteja mínima del text (sense canviar-ne el contingut)
df["text"] = df["text"].astype(str).str.strip()
df["text"] = df["text"].apply(lambda t: re.sub(r"\s+", " ", t))  # espais i salts de línia repetits
df = df[df["text"].str.len() > 0]
abans = len(df)
df = df.drop_duplicates(subset="text")
print("Duplicats eliminats:", abans - len(df))

# 4. Passar de 5 a 3 classes (emocions)
mapa = {
    "molt bo": "positiu", "bo": "positiu",
    "regular": "neutre",
    "dolent": "negatiu", "molt dolent": "negatiu",
}
df["sentiment_real"] = df["label"].str.strip().str.lower().map(mapa)
sense_etiqueta = df["sentiment_real"].isna().sum()
print("Ressenyes amb etiqueta desconeguda (eliminades):", sense_etiqueta)
df = df.dropna(subset=["sentiment_real"]).drop(columns=["label"])

# 5. Identificador únic
df = df.reset_index(drop=True)
df["id"] = ["R" + str(i).zfill(5) for i in range(1, len(df) + 1)]

# 6. Dates simulades durant el 2025 (LIMITACIÓ: no són dates reals)
rng = np.random.default_rng(LLAVOR)
dies = rng.integers(0, 365, size=len(df))
df["data"] = (pd.Timestamp("2025-01-01") + pd.to_timedelta(dies, unit="D")).strftime("%Y-%m-%d")

# 7. Ordre de columnes pactat
df = df[["id", "text", "data", "servei", "menjar", "qualitat_preu", "ambient", "sentiment_real"]]

# 8. Divisió estratificada 80/20
train, test = train_test_split(
    df, test_size=0.2, random_state=LLAVOR, stratify=df["sentiment_real"]
)

# 9. Desar (utf-8-sig perquè Excel i Power BI llegeixin bé els accents)
train.sort_values("id").to_csv("train.csv", index=False, encoding="utf-8-sig")
test.sort_values("id").to_csv("test.csv", index=False, encoding="utf-8-sig")

# 10. Resum per comprovar i per actualitzar l'informe
print("\nTotal final:", len(df))
print("train.csv:", len(train), "| test.csv:", len(test))
print("\nDistribució de classes (%):")
print(pd.DataFrame({
    "train": train["sentiment_real"].value_counts(normalize=True).round(3) * 100,
    "test": test["sentiment_real"].value_counts(normalize=True).round(3) * 100,
}))