import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation

test_df = pd.read_csv("test.csv")
X_test = test_df["text"].fillna("")

stopwords_temes = [
    "a", "al", "als", "amb", "anar", "aquest", "aquesta", "bé", "ben", "bo",
    "bon", "bona", "cap", "com", "d", "de", "del", "dels", "des", "el", "els",
    "em", "en", "ens", "entre", "era", "eren", "es", "és", "et", "fer", "fins",
    "gens", "ha", "han", "he", "hem", "heu", "hi", "ho", "i", "ja", "l", "la",
    "les", "li", "lloc", "llur", "lo", "los", "m", "mai", "me", "mes", "més",
    "meu", "meva", "molt", "molta", "molts", "muy", "n", "na", "ne", "ni", "no",
    "nosaltres", "o", "on", "pel", "pels", "per", "però", "perquè", "por", "puc",
    "que", "què", "qui", "restaurant", "s", "sa", "se", "ses", "seu", "seva",
    "si", "sóc", "som", "son", "són", "sou", "t", "te", "tes", "teu", "teva",
    "tot", "tota", "tots", "un", "una", "unes", "uns", "us", "va", "vaig",
    "vam", "van", "varem", "vas", "veu", "vosaltres"
]

vectorizer = CountVectorizer(
    max_df=0.80,
    min_df=5,
    stop_words=stopwords_temes
)
dtm = vectorizer.fit_transform(X_test)

lda = LatentDirichletAllocation(
    n_components=4,          # 4 temes ben diferenciats per a Power BI
    max_iter=25,
    learning_method="online",
    random_state=42
)
distribucio_temes = lda.fit_transform(dtm)

paraules = vectorizer.get_feature_names_out()
print("=== PARAULES CLAU PER TEMA (LDA) ===")
for idx, topic in enumerate(lda.components_):
    top_words = [paraules[i] for i in topic.argsort()[:-11:-1]]
    print(f"Tema {idx}: {', '.join(top_words)}")

tema_dominant = distribucio_temes.argmax(axis=1)

etiquetes_temes = {
    0: "Menú i Valoració del Preu",
    1: "Vistes, Parella i Grups",
    2: "Local, Ambient i Qualitat-Preu",
    3: "Cuina, Plats i Tracte"
}

temes_df = pd.DataFrame({
    "id": test_df["id"],
    "tema_id": tema_dominant,
    "tema_nom": [etiquetes_temes[t] for t in tema_dominant],
    "probabilitat_tema": distribucio_temes.max(axis=1).round(3)
})

temes_df.to_csv("temes_test.csv", index=False)
print("\nFitxer desat a: temes_test.csv")