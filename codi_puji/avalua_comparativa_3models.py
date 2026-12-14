"""
Avaluació comparativa integral dels 3 enfocaments (Lexicon vs. ML Clàssic vs. Transformer/LLM)
+ Validació ABSA i generació de gràfics d'alta resolució per a la presentació i l'informe.
"""
import json
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

plt.rcParams["font.sans-serif"] = "Segoe UI"
plt.rcParams["axes.edgecolor"] = "#CCCCCC"
plt.rcParams["axes.linewidth"] = 0.8

ARREL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_PRED = os.path.join(ARREL, "prediccions")
DIR_OUT = os.path.dirname(os.path.abspath(__file__))
DIR_GRAF = os.path.join(DIR_OUT, "grafics")
os.makedirs(DIR_GRAF, exist_ok=True)

CLASSES = ["positiu", "neutre", "negatiu"]
LABELS_CURTS = ["Positiu", "Neutre", "Negatiu"]


def calcular_metriques(nom: str, y_true: pd.Series, y_pred: pd.Series, temps_ms: float, cost_eur: float) -> dict:
    acc = accuracy_score(y_true, y_pred)
    f1_mac = f1_score(y_true, y_pred, labels=CLASSES, average="macro", zero_division=0)
    f1s = f1_score(y_true, y_pred, labels=CLASSES, average=None, zero_division=0)
    precs = precision_score(y_true, y_pred, labels=CLASSES, average=None, zero_division=0)
    recs = recall_score(y_true, y_pred, labels=CLASSES, average=None, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=CLASSES)
    return {
        "model": nom,
        "accuracy": round(float(acc), 4),
        "f1_macro": round(float(f1_mac), 4),
        "f1_positiu": round(float(f1s[0]), 4),
        "f1_neutre": round(float(f1s[1]), 4),
        "f1_negatiu": round(float(f1s[2]), 4),
        "prec_negatiu": round(float(precs[2]), 4),
        "recall_negatiu": round(float(recs[2]), 4),
        "temps_ms": round(float(temps_ms), 4),
        "cost_eur": round(float(cost_eur), 6),
        "cm": cm,
    }


def main():
    test = pd.read_csv(os.path.join(ARREL, "test.csv"), encoding="utf-8-sig")
    temes = pd.read_csv(os.path.join(ARREL, "temes_test.csv"), encoding="utf-8-sig")
    lex = pd.read_csv(os.path.join(DIR_PRED, "prediccions_lexicon.csv"), encoding="utf-8-sig")
    ml = pd.read_csv(os.path.join(DIR_PRED, "prediccions_ml.csv"), encoding="utf-8-sig")
    llm = pd.read_csv(os.path.join(DIR_PRED, "prediccions_llm.csv"), encoding="utf-8-sig")
    absa = pd.read_csv(os.path.join(DIR_PRED, "aspectes_llm.csv"), encoding="utf-8-sig")

    with open(os.path.join(DIR_PRED, "resum_enfocament3.json"), encoding="utf-8") as f:
        res3 = json.load(f)

    y_true = test["sentiment_real"]
    y_base = pd.Series(["positiu"] * len(test))

    m_base = calcular_metriques("Baseline (Sempre Positiu)", y_true, y_base, 0.0, 0.0)
    m_lex = calcular_metriques("1. Lexicon (ML-SentiCon + Domini)", y_true, lex["sentiment_predit"], lex["temps_ms"].mean(), lex["cost_eur"].mean())
    m_ml = calcular_metriques("2. ML Clàssic (TF-IDF + LogReg)", y_true, ml["sentiment_predit"], ml["temps_ms"].mean(), ml["cost_eur"].mean())

    # Afegim també RoBERTa-ca NLI del resum JSON per tenir la foto completa dels 4 models + baseline
    aina_cm = np.array(res3["aina_roberta_nli"]["confusion_matrix_pos_neu_neg"])
    m_aina = {
        "model": "3a. RoBERTa-base-ca-v2 (AINA NLI)",
        "accuracy": res3["aina_roberta_nli"]["accuracy"],
        "f1_macro": res3["aina_roberta_nli"]["f1_macro"],
        "f1_positiu": res3["aina_roberta_nli"]["f1_positiu"],
        "f1_neutre": res3["aina_roberta_nli"]["f1_neutre"],
        "f1_negatiu": res3["aina_roberta_nli"]["f1_negatiu"],
        "prec_negatiu": round(float(aina_cm[2, 2] / max(1, aina_cm[:, 2].sum())), 4),
        "recall_negatiu": round(float(aina_cm[2, 2] / max(1, aina_cm[2, :].sum())), 4),
        "temps_ms": res3["aina_roberta_nli"]["temps_ms"],
        "cost_eur": 0.0,
        "cm": aina_cm,
    }
    m_llm = calcular_metriques("3b. LLM Few-Shot + ABSA (Qwen2.5)", y_true, llm["sentiment_predit"], llm["temps_ms"].mean(), llm["cost_eur"].mean())

    tots = [m_base, m_lex, m_ml, m_aina, m_llm]
    df_res = pd.DataFrame([{k: v for k, v in m.items() if k != "cm"} for m in tots])
    df_res.to_csv(os.path.join(DIR_OUT, "resultats_comparativa_3models.csv"), index=False, encoding="utf-8-sig")
    print("=== TAULA COMPARATIVA FINAL (TEST.CSV, N=1.144) ===")
    print(df_res.to_string(index=False))

    # Auditoria qualitativa de discrepàncies entre els 3 CSVs oficials
    audit = test[["id", "data", "sentiment_real", "servei", "menjar", "qualitat_preu", "ambient", "text"]].merge(
        temes[["id", "tema_nom"]], on="id"
    )
    audit["pred_lexicon"] = lex["sentiment_predit"]
    audit["pred_ml"] = ml["sentiment_predit"]
    audit["pred_llm"] = llm["sentiment_predit"]
    audit = audit.merge(absa, on="id")
    discrep = audit[
        (audit["pred_lexicon"] != audit["pred_ml"])
        | (audit["pred_ml"] != audit["pred_llm"])
        | (audit["pred_llm"] != audit["sentiment_real"])
    ].copy()
    discrep.to_csv(os.path.join(DIR_OUT, "auditoria_discrepancies_3models.csv"), index=False, encoding="utf-8-sig")

    # Casos on LLM encerta i TANT Lexicon com ML fallen
    llm_unic = audit[
        (audit["pred_llm"] == audit["sentiment_real"])
        & (audit["pred_lexicon"] != audit["sentiment_real"])
        & (audit["pred_ml"] != audit["sentiment_real"])
    ]
    print(f"\nCasos on NOMÉS l'LLM encerta (i fallen tant Lexicon com ML): {len(llm_unic)}")
    for _, r in llm_unic.head(8).iterrows():
        print(f"  {r['id']} | real={r['sentiment_real']} | lex={r['pred_lexicon']} | ml={r['pred_ml']} | llm={r['pred_llm']} | {r['text'][:120]}...")

    # --- GRÀFIC 1: Parany de l'Accuracy vs F1-Macro ---
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=220)
    noms = ["Baseline\n(Sempre +)", "Enfocament 1\nLexicon", "Enfocament 2\nML Clàssic", "Enfocament 3a\nRoBERTa-ca NLI", "Enfocament 3b\nLLM + ABSA"]
    accs = [m["accuracy"] for m in tots]
    f1ms = [m["f1_macro"] for m in tots]
    x = np.arange(len(noms))
    w = 0.36
    b1 = ax.bar(x - w / 2, accs, w, label="Accuracy (enganyosa pel 94,4% de positius)", color="#B0BEC5", edgecolor="#78909C")
    b2 = ax.bar(x + w / 2, f1ms, w, label="F1-Macro (mètrica principal del contracte)", color="#1565C0", edgecolor="#0D47A1")
    ax.axhline(0.9441, color="#78909C", linestyle="--", linewidth=1, alpha=0.7)
    ax.set_ylim(0, 1.22)
    ax.set_xticks(x)
    ax.set_xticklabels(noms, fontsize=10, fontweight="bold")
    ax.set_ylabel("Puntuació (0 - 1)", fontsize=10.5)
    ax.set_title("El Parany de l'Accuracy vs. F1-Macro sobre test.csv (N = 1.144)", fontsize=12.5, fontweight="bold", pad=12)
    ax.legend(loc="upper right", frameon=True)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    for bars, col in [(b1, "#455A64"), (b2, "#0D47A1")]:
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.3f}", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 4),
                        textcoords="offset points", ha="center", va="bottom", fontsize=9, fontweight="bold", color=col)
    fig.tight_layout()
    fig.savefig(os.path.join(DIR_GRAF, "01_comparativa_accuracy_vs_f1macro.png"))
    plt.close(fig)

    # --- GRÀFIC 2: F1 per classe i Recall de Queixes (Negatiu) ---
    models_comp = [m_lex, m_ml, m_aina, m_llm]
    noms_c = ["Lexicon\n(ML-SentiCon)", "ML Clàssic\n(TF-IDF + LogReg)", "RoBERTa-ca\n(AINA Zero-Shot)", "LLM 4-Shot\n(Qwen2.5 + ABSA)"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=220, gridspec_kw={"width_ratios": [1.35, 1]})
    xc = np.arange(len(models_comp))
    wc = 0.25
    ax1.bar(xc - wc, [m["f1_positiu"] for m in models_comp], wc, label="F1 Positiu (N=1.080)", color="#2ECC71")
    ax1.bar(xc, [m["f1_neutre"] for m in models_comp], wc, label="F1 Neutre (N=23)", color="#F39C12")
    b_neg = ax1.bar(xc + wc, [m["f1_negatiu"] for m in models_comp], wc, label="F1 Negatiu (N=41)", color="#E74C3C")
    ax1.set_ylim(0, 1.24)
    ax1.set_xticks(xc)
    ax1.set_xticklabels(noms_c, fontsize=9.5, fontweight="bold")
    ax1.set_title("Desglossament d'F1 per Classe", fontsize=12, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=9)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    for bar in b_neg:
        h = bar.get_height()
        ax1.annotate(f"{h:.2f}", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", fontsize=8.5, fontweight="bold", color="#C0392B")

    rec_neg = [m["recall_negatiu"] * 100 for m in models_comp]
    colors_rec = ["#EF9A9A", "#EF5350", "#E57373", "#B71C1C"]
    br = ax2.bar(xc, rec_neg, 0.52, color=colors_rec, edgecolor="#7F0000")
    ax2.set_ylim(0, 115)
    ax2.set_xticks(xc)
    ax2.set_xticklabels(noms_c, fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("% Clients Insatisfets Detectats", fontsize=10)
    ax2.set_title("Recall Classe Negatiu (% Queixes Detectades)", fontsize=12, fontweight="bold")
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    for bar in br:
        h = bar.get_height()
        ax2.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 4),
                     textcoords="offset points", ha="center", fontsize=9.5, fontweight="bold", color="#7F0000")
    fig.tight_layout()
    fig.savefig(os.path.join(DIR_GRAF, "02_f1_i_recall_per_classe.png"))
    plt.close(fig)

    # --- GRÀFIC 3: Matrius de Confusió dels 3 CSVs oficials ---
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5), dpi=220)
    oficials = [
        ("1. Lexicon (F1-macro = 0,515)", m_lex["cm"]),
        ("2. ML Clàssic (F1-macro = 0,601)", m_ml["cm"]),
        ("3. LLM + ABSA (F1-macro = 0,583)", m_llm["cm"]),
    ]
    for ax, (titol, cm) in zip(axes, oficials):
        cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True)
        im = ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(3))
        ax.set_yticks(range(3))
        ax.set_xticklabels(LABELS_CURTS, fontsize=9.5)
        ax.set_yticklabels(LABELS_CURTS, fontsize=9.5)
        ax.set_xlabel("Sentiment Predit", fontsize=9.5, fontweight="bold")
        ax.set_ylabel("Sentiment Real", fontsize=9.5, fontweight="bold")
        ax.set_title(titol, fontsize=10.5, fontweight="bold", pad=8)
        for i in range(3):
            for j in range(3):
                val = cm[i, j]
                pct = cm_norm[i, j] * 100
                col_txt = "white" if cm_norm[i, j] > 0.55 else "#1A237E"
                ax.text(j, i, f"{val}\n({pct:.1f}%)", ha="center", va="center", color=col_txt, fontsize=9, fontweight="bold")
    fig.suptitle("Matrius de Confusió Comparades sobre test.csv (% per fila / classe real)", fontsize=12.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(DIR_GRAF, "03_matrius_confusio_3models.png"), bbox_inches="tight")
    plt.close(fig)

    # --- GRÀFIC 4: Validació Empírica ABSA contra Notes GuiaCat (1-10) + Volum de Queixes ---
    aspectes_info = [
        ("Servei", "servei", "asp_servei"),
        ("Menjar", "menjar", "asp_menjar"),
        ("Qualitat-Preu", "qualitat_preu", "asp_qualitat_preu"),
        ("Ambient", "ambient", "asp_ambient"),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.0), dpi=220, gridspec_kw={"width_ratios": [1.35, 1]})
    xa = np.arange(len(aspectes_info))
    wa = 0.25
    mitjanes_neg, mitjanes_neu, mitjanes_pos, n_queixes = [], [], [], []
    for _, col_r, col_p in aspectes_info:
        mitjanes_neg.append(test.loc[absa[col_p] == "negatiu", col_r].mean())
        mitjanes_neu.append(test.loc[absa[col_p] == "neutre", col_r].mean())
        mitjanes_pos.append(test.loc[absa[col_p] == "positiu", col_r].mean())
        n_queixes.append(int((absa[col_p] == "negatiu").sum()))

    b_n = ax1.bar(xa - wa, mitjanes_neg, wa, label="LLM prediu Negatiu", color="#E74C3C")
    b_u = ax1.bar(xa, mitjanes_neu, wa, label="LLM prediu Neutre", color="#F39C12")
    b_p = ax1.bar(xa + wa, mitjanes_pos, wa, label="LLM prediu Positiu", color="#2ECC71")
    ax1.set_ylim(0, 10.5)
    ax1.set_xticks(xa)
    ax1.set_xticklabels([a[0] for a in aspectes_info], fontsize=10, fontweight="bold")
    ax1.set_ylabel("Nota Humana Real Mitjana a GuiaCat (1 - 10)", fontsize=10)
    ax1.set_title("Validació ABSA: Nota Real (1-10) segons Polaritat LLM", fontsize=11.5, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=9)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    for bars in (b_n, b_u, b_p):
        for bar in bars:
            h = bar.get_height()
            ax1.annotate(f"{h:.2f}", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", fontsize=8.5, fontweight="bold")

    bq = ax2.barh([a[0] for a in aspectes_info][::-1], n_queixes[::-1], color=["#FF8A65", "#D32F2F", "#EF5350", "#E53935"], height=0.52)
    ax2.set_xlim(0, max(n_queixes) * 1.22)
    ax2.set_xlabel("Nombre de ressenyes amb menció negativa", fontsize=10)
    ax2.set_title("On es concentren les queixes? (ABSA sobre N=1.144)", fontsize=11.5, fontweight="bold")
    ax2.grid(axis="x", linestyle=":", alpha=0.5)
    for bar in bq:
        w_val = bar.get_width()
        pct = (w_val / len(test)) * 100
        ax2.annotate(f"{int(w_val)} ({pct:.1f}%)", xy=(w_val, bar.get_y() + bar.get_height() / 2),
                     xytext=(5, 0), textcoords="offset points", va="center", fontsize=9.5, fontweight="bold", color="#B71C1C")
    fig.tight_layout()
    fig.savefig(os.path.join(DIR_GRAF, "04_validacio_absa_notes_guiacat.png"))
    plt.close(fig)

    # --- GRÀFIC 5: Trade-off Latència (escala log) vs F1-Macro ---
    fig, ax = plt.subplots(figsize=(8.8, 5.0), dpi=220)
    punts = [
        ("ML Clàssic (TF-IDF + LogReg)", m_ml["temps_ms"], m_ml["f1_macro"], m_ml["recall_negatiu"], "#1E88E5", (15, -28)),
        ("RoBERTa-ca-v2 (AINA NLI GPU)", m_aina["temps_ms"], m_aina["f1_macro"], m_aina["recall_negatiu"], "#8E24AA", (0, 16)),
        ("Lexicon (ML-SentiCon + spaCy CPU)", m_lex["temps_ms"], m_lex["f1_macro"], m_lex["recall_negatiu"], "#E65100", (0, -30)),
        ("LLM 4-Shot + ABSA (Qwen2.5 GPU)", m_llm["temps_ms"], m_llm["f1_macro"], m_llm["recall_negatiu"], "#C62828", (-25, 16)),
    ]
    for etiqueta, ms, f1m, recn, col, offset in punts:
        mida = 140 + recn * 300
        ax.scatter(ms, f1m, s=mida, color=col, alpha=0.88, edgecolors="black", linewidth=1.2, zorder=3)
        ax.annotate(f"{etiqueta}\n({ms:.2f} ms | Recall Neg: {recn*100:.0f}%)",
                    xy=(ms, f1m), xytext=offset,
                    textcoords="offset points", ha="center", fontsize=9, fontweight="bold", color=col)
    ax.set_xscale("log")
    ax.set_xlim(0.01, 2500)
    ax.set_ylim(0.46, 0.64)
    ax.set_xlabel("Temps mitjà d'inferència per ressenya en ms (escala logarítmica)", fontsize=10)
    ax.set_ylabel("F1-Macro sobre test.csv", fontsize=10)
    ax.set_title("Compromís Eficiència vs. Qualitat (mida del cercle = Recall de Queixes)", fontsize=11.5, fontweight="bold")
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(DIR_GRAF, "05_tradeoff_latencia_vs_f1.png"))
    plt.close(fig)

    print(f"\nGenerats 5 gràfics PNG d'alta resolució a: {DIR_GRAF}")


if __name__ == "__main__":
    main()
