# Guia Pas a Pas de Power BI — Model en Estrella, Power Query (M) i DAX

Aquesta guia et permet muntar el quadre de comandament de **Power BI Desktop** en menys de 20 minuts copiats i enganxats directament, evitant els dos errors més habituals en Windows en català/castellà:
1. **Trencament d'accents i ela geminada (`l·l`)**: totes les consultes M forcen `Encoding=65001` (UTF-8).
2. **Error de separador decimal (`.` vs `,`)**: els CSV generats amb Python usen punt decimal (`0.0321`); totes les conversions numèriques forcen cultura `"en-US"` perquè Power BI no ho converteixi per error en enters (`321`).

---

## Pas 1. Crear el paràmetre `RutaProjecte` a Power Query

1. Obre **Power BI Desktop** → pestanya **Inici** → **Transforma les dades** (obre Power Query).
2. A la cinta superior: **Administra els paràmetres** → **Paràmetre nou**:
   - **Nom**: `RutaProjecte`
   - **Tipus**: `Text`
   - **Valor actual**: `C:\Users\User\.gemini\antigravity\scratch\BI-tema10-sentiment` *(o la ruta on tinguis la carpeta del repositori sense barra final)*.

---

## Pas 2. Enganxar les taules a Power Query (`Consulta en blanc` → `Editor avançat`)

Per a cadascuna de les 6 taules següents: clica **Origen nou** → **Consulta en blanc**, canvia-li el nom a la dreta i enganxa el codi dins d'**Editor avançat**.

### 2.1. `Dim_Tema`
```powerquery
let
    Origen = Csv.Document(File.Contents(RutaProjecte & "\temes_test.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Capcaleres = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),
    Tipus = Table.TransformColumnTypes(Capcaleres, {{"tema_id", Int64.Type}, {"tema_nom", type text}}, "en-US"),
    Columnes = Table.SelectColumns(Tipus, {"tema_id", "tema_nom"}),
    Unics = Table.Distinct(Columnes, {"tema_id"}),
    Ordenat = Table.Sort(Unics, {{"tema_id", Order.Ascending}})
in
    Ordenat
```

### 2.2. `Dim_Model`
```powerquery
let
    Origen = #table(
        type table [model_id = text, nom_model = text, familia = text, ordre = Int64.Type],
        {
            {"prediccions_lexicon", "1. Lexicon (ML-SentiCon)", "Basat en regles / Diccionari", 1},
            {"prediccions_ml", "2. ML Clàssic (TF-IDF + LogReg)", "Aprenentatge supervisat clàssic", 2},
            {"prediccions_llm", "3. Transformer / LLM (Català)", "Deep Learning / Models de llenguatge", 3}
        }
    )
in
    Origen
```

### 2.3. `Dim_Sentiment`
```powerquery
let
    Origen = #table(
        type table [sentiment = text, etiqueta = text, ordre = Int64.Type, color_hex = text],
        {
            {"positiu", "Positiu", 1, "#2ECC71"},
            {"neutre", "Neutre", 2, "#F39C12"},
            {"negatiu", "Negatiu", 3, "#E74C3C"}
        }
    )
in
    Origen
```

### 2.4. `Fact_Ressenyes` (1.144 files: `test.csv` + `tema_id` de `temes_test.csv`)
```powerquery
let
    TestAmbCsvQuotes = Csv.Document(File.Contents(RutaProjecte & "\test.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    TestCap = Table.PromoteHeaders(TestAmbCsvQuotes, [PromoteAllScalars=true]),
    TestTipus = Table.TransformColumnTypes(
        TestCap,
        {
            {"id", type text},
            {"text", type text},
            {"data", type date},
            {"servei", Int64.Type},
            {"menjar", Int64.Type},
            {"qualitat_preu", Int64.Type},
            {"ambient", Int64.Type},
            {"sentiment_real", type text}
        },
        "en-US"
    ),
    TemesCsv = Csv.Document(File.Contents(RutaProjecte & "\temes_test.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    TemesCap = Table.PromoteHeaders(TemesCsv, [PromoteAllScalars=true]),
    TemesTipus = Table.TransformColumnTypes(TemesCap, {{"id", type text}, {"tema_id", Int64.Type}, {"probabilitat_tema", type number}}, "en-US"),
    JoinTemes = Table.NestedJoin(TestTipus, {"id"}, TemesTipus, {"id"}, "Temes", JoinKind.LeftOuter),
    ExpandeixTemes = Table.ExpandTableColumn(JoinTemes, "Temes", {"tema_id", "probabilitat_tema"}, {"tema_id", "probabilitat_tema"})
in
    ExpandeixTemes
```

### 2.5. `Fact_Prediccions` (Llegeix automàticament TOTA la carpeta `prediccions/`)
> **Nota:** Només llegeix els fitxers `prediccions_lexicon.csv`, `prediccions_ml.csv` i `prediccions_llm.csv` (ignora `aspectes_llm.csv` perquè no comença per `prediccions_`). Quan la Persona 1 pugi el seu `prediccions_lexicon.csv` definitiu, només hauràs de prémer **Actualitza** a Power BI!

```powerquery
let
    Carpeta = Folder.Files(RutaProjecte & "\prediccions"),
    FiltraModels = Table.SelectRows(
        Carpeta,
        each Text.StartsWith([Name], "prediccions_") and Text.EndsWith([Name], ".csv")
    ),
    LlegeixFitxer = Table.AddColumn(
        FiltraModels,
        "Dades",
        each Table.PromoteHeaders(
            Csv.Document([Content], [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            [PromoteAllScalars=true]
        )
    ),
    ModelId = Table.AddColumn(LlegeixFitxer, "model_id", each Text.BeforeDelimiter([Name], ".csv"), type text),
    Selecciona = Table.SelectColumns(ModelId, {"model_id", "Dades"}),
    Expandeix = Table.ExpandTableColumn(Selecciona, "Dades", {"id", "sentiment_predit", "temps_ms", "cost_eur"}),
    Tipus = Table.TransformColumnTypes(
        Expandeix,
        {
            {"model_id", type text},
            {"id", type text},
            {"sentiment_predit", type text},
            {"temps_ms", type number},
            {"cost_eur", type number}
        },
        "en-US"
    ),
    NetejaEtiqueta = Table.TransformColumns(Tipus, {{"sentiment_predit", each Text.Lower(Text.Trim(_)), type text}}),
    JoinReal = Table.NestedJoin(NetejaEtiqueta, {"id"}, Fact_Ressenyes, {"id"}, "Ressenya", JoinKind.LeftOuter),
    ExpandeixReal = Table.ExpandTableColumn(JoinReal, "Ressenya", {"sentiment_real"}, {"sentiment_real"})
in
    ExpandeixReal
```

### 2.6. `Fact_Aspectes` (Unpivot de les 4 notes GuiaCat + ABSA predit per l'LLM)
```powerquery
let
    Base = Table.SelectColumns(Fact_Ressenyes, {"id", "servei", "menjar", "qualitat_preu", "ambient"}),
    UnpivotReals = Table.UnpivotOtherColumns(Base, {"id"}, "aspecte_codi", "nota_real_1_10"),
    AspectesLlmCsv = Csv.Document(File.Contents(RutaProjecte & "\prediccions\aspectes_llm.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    AspectesLlmCap = Table.PromoteHeaders(AspectesLlmCsv, [PromoteAllScalars=true]),
    RenombraLlm = Table.RenameColumns(
        AspectesLlmCap,
        {
            {"asp_servei", "servei"},
            {"asp_menjar", "menjar"},
            {"asp_qualitat_preu", "qualitat_preu"},
            {"asp_ambient", "ambient"}
        }
    ),
    UnpivotLlm = Table.UnpivotOtherColumns(RenombraLlm, {"id"}, "aspecte_codi", "polaritat_llm"),
    JoinAbsa = Table.NestedJoin(UnpivotReals, {"id", "aspecte_codi"}, UnpivotLlm, {"id", "aspecte_codi"}, "ABSA", JoinKind.LeftOuter),
    ExpandeixAbsa = Table.ExpandTableColumn(JoinAbsa, "ABSA", {"polaritat_llm"}, {"polaritat_llm"}),
    NomLlegible = Table.AddColumn(
        ExpandeixAbsa,
        "Aspecte",
        each if [aspecte_codi] = "servei" then "Servei"
             else if [aspecte_codi] = "menjar" then "Menjar"
             else if [aspecte_codi] = "qualitat_preu" then "Qualitat-Preu"
             else "Ambient",
        type text
    ),
    Tipus = Table.TransformColumnTypes(NomLlegible, {{"nota_real_1_10", Int64.Type}, {"polaritat_llm", type text}}, "en-US")
in
    Tipus
```

Clica **Tanca i aplica** a Power Query.

---

## Pas 3. Crear `Dim_Calendari` en DAX

A la vista de Dades o Model de Power BI → **Taula nova**, enganxa:

```dax
Dim_Calendari =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2025, 12, 31 ) ),
    "Any", YEAR ( [Date] ),
    "Trimestre", "T" & FORMAT ( [Date], "Q" ),
    "Mes_Num", MONTH ( [Date] ),
    "Mes_Nom",
        SWITCH (
            MONTH ( [Date] ),
            1, "Gener", 2, "Febrer", 3, "Març", 4, "Abril",
            5, "Maig", 6, "Juny", 7, "Juliol", 8, "Agost",
            9, "Setembre", 10, "Octubre", 11, "Novembre", 12, "Desembre"
        )
)
```
*(Marca `Dim_Calendari` com a taula de dates sobre `[Date]`, i ordena la columna `Mes_Nom` per `Mes_Num`, `Dim_Model[nom_model]` per `ordre`, i `Dim_Sentiment[etiqueta]` per `ordre`)*.

---

## Pas 4. Relacions de l'Esquema en Estrella (Vista de Model)

Configura exactament aquestes **6 relacions actives** (`1` a `*`, direcció de filtre **Única** de Dimensió cap a Fets):

1. `Dim_Calendari[Date]` (`1`) → `Fact_Ressenyes[data]` (`*`)
2. `Dim_Tema[tema_id]` (`1`) → `Fact_Ressenyes[tema_id]` (`*`)
3. `Dim_Sentiment[sentiment]` (`1`) → `Fact_Ressenyes[sentiment_real]` (`*`)
4. `Fact_Ressenyes[id]` (`1`) → `Fact_Prediccions[id]` (`*`) *(direcció única de `Fact_Ressenyes` cap a `Fact_Prediccions` perquè els filtres de Data i Tema filtrin les prediccions dels 3 models!)*
5. `Fact_Ressenyes[id]` (`1`) → `Fact_Aspectes[id]` (`*`)
6. `Dim_Model[model_id]` (`1`) → `Fact_Prediccions[model_id]` (`*`)

---

## Pas 5. Afegir les Mesures DAX i estructura de les 3 pàgines

Copia les mesures del fitxer [mesures_DAX.dax](file:///C:/Users/User\.gemini/antigravity/scratch/BI-tema10-sentiment/powerbi/mesures_DAX.dax) dins d'una taula buida `_Mesures`:

- **Pàgina 1 — Visió de Negoci i ABSA (GuiaCat)**:
  - *Targetes KPI*: `[Total Ressenyes]`, `[% Ressenyes Positives (Real)]`, `[% Ressenyes Negatives (Real)]`, `[Nota Global Mitjana (1-10)]`.
  - *Segmentadors superiors*: `Dim_Tema[tema_nom]` i `Dim_Calendari[Trimestre]`.
  - *Gràfic de barres per aspectes (`Fact_Aspectes`)*: Nota mitjana (`nota_real_1_10`) i desglossament `%` de `polaritat_llm` (`positiu`, `neutre`, `negatiu`, `no_mencionat`) per `Aspecte` (Servei, Menjar, Qualitat-Preu, Ambient).
  - *Gràfic de línies mensual*: Volum de ressenyes i `% Negatives` per `Mes_Nom` *(amb nota al peu: "Dates simulades sobre l'any 2025 segons contracte inicial")*.
- **Pàgina 2 — Benchmark de Models i ROI (`Lexicon` vs. `ML Clàssic` vs. `LLM`)**:
  - *Gràfic de columnes agrupades*: Eix X = `Dim_Model[nom_model]`, Valors = `[F1-Macro]` i `[Accuracy]`, amb línies constants del Baseline (`0,3237` F1-Macro i `94,41%` Accuracy).
  - *Gràfic de barres per classe*: `[F1 Positiu]`, `[F1 Negatiu]` i `[F1 Neutre]` per `nom_model` (on es veu visualment per què el model avançat supera el lèxic en classes minoritàries).
  - *Taula comparativa / Scatter Plot*: `[F1-Macro]` vs. `[Temps Mitjà Inferència (ms)]` i `[Cost per 10.000 Ressenyes (€)]`.
  - *Matriu de confusió*: Files = `Fact_Prediccions[sentiment_real]`, Columnes = `Fact_Prediccions[sentiment_predit]`, Valors = `[Total Prediccions]`, amb selector de `Dim_Model[nom_model]`.
- **Pàgina 3 — Explorador Qualitatiu d'Errors i Casos Límit**:
  - Taula de detall amb `Fact_Ressenyes[id]`, `Dim_Tema[tema_nom]`, `Fact_Ressenyes[sentiment_real]`, predicció de cada model i `Fact_Ressenyes[text]` per ensenyar en directe casos de *code-switching* (`R00007`), crítica ambigua o ressenyes mixtes (`R00006`, `R00019`).
