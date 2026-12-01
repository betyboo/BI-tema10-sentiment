# BI – Tema 10: Mineria de text i anàlisi de sentiment

Repositori del grup per al cas pràctic: tres enfocaments d'anàlisi de sentiment
(lexicon, ML clàssic i LLM) aplicats a ressenyes de restaurants en català.

## Dades (NO MODIFICAR)

- `train.csv`: 4.575 ressenyes (80 %). Només per entrenar el model de ML clàssic.
- `test.csv`: 1.144 ressenyes (20 %). Els tres models s'avaluen sobre aquest fitxer.

Origen: GuiaCat (Projecte AINA / BSC), llicència CC BY-NC-ND 4.0.
Per això el repositori és privat.

Els fitxers es generen amb `prepara_dades.py` (llavor 42, resultat reproduïble).

### Columnes

| Columna | Descripció |
|---|---|
| id | Identificador únic (R00001...). Clau per unir fitxers. |
| text | Text de la ressenya (només neteja mínima). |
| data | Data SIMULADA del 2025 (GuiaCat no té dates). |
| servei, menjar, qualitat_preu, ambient | Puntuacions per aspectes de GuiaCat. |
| sentiment_real | positiu, neutre o negatiu. |

**Important:** els models només poden fer servir la columna `text` per predir.
Les puntuacions per aspectes estan molt relacionades amb l'etiqueta (fuga de dades).

### Distribució de classes (igual a train i test)

positiu 94,4 % · negatiu 3,6 % · neutre 2,0 %

## Format de sortida de cada model

Cada persona desa el seu fitxer a la carpeta `prediccions/`:
`prediccions_lexicon.csv`, `prediccions_ml.csv`, `prediccions_llm.csv`

| Columna | Descripció |
|---|---|
| id | El mateix id de test.csv |
| sentiment_predit | positiu, neutre o negatiu (en minúscules) |
| temps_ms | Temps per ressenya en mil·lisegons |
| cost_eur | Cost per ressenya en euros (0 si és local) |

## Mètriques comunes

F1 macro (principal), F1 per classe, accuracy, temps i cost.
Comparació amb un baseline que prediu sempre "positiu".

## Com començar

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt