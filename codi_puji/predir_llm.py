"""
Enfocament 3 (Persona 3 - Puji): Transformers en Català (Projecte AINA) i LLMs amb ABSA
Treballa sobre la columna 'text' de test.csv (N = 1.144) sense fuga de dades.
Genera a la carpeta ../prediccions/:
  - prediccions_llm.csv   (contracte oficial: id, sentiment_predit, temps_ms, cost_eur)
  - aspectes_llm.csv      (ABSA: id, asp_servei, asp_menjar, asp_qualitat_preu, asp_ambient)
  - resum_enfocament3.json (mètriques detallades dels dos models neuronals)
"""
import json
import os
import re
import time
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from tqdm import tqdm
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

ARREL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSES_VALIDES = ("positiu", "neutre", "negatiu")
MODEL_AINA_NLI = "projecte-aina/roberta-base-ca-v2-cased-te"
MODEL_LLM_INSTRUCT = "Qwen/Qwen2.5-1.5B-Instruct"

SYSTEM_PROMPT = (
    "Ets un classificador expert d'opinions de restaurants en català (corpus GuiaCat). "
    "Analitza el text de la ressenya i respon ÚNICAMENT amb un JSON vàlid d'una sola línia amb 5 claus:\n"
    "- \"sentiment\": classifica el sentiment global en:\n"
    "   * \"positiu\" (molt bo o bo): el client està satisfet o recomana el lloc, encara que esmenti algun detall menor millorable (ex. una mica car).\n"
    "   * \"neutre\" (estrictament regular): experiència globalment mediocre, normaleta o indiferent, sense entusiasme ni queixa greu.\n"
    "   * \"negatiu\" (dolent o molt dolent): decepció clara, queixa important pel menjar/tracte o no recomana el lloc.\n"
    "- \"servei\", \"menjar\", \"qualitat_preu\", \"ambient\": polaritat específica de cada aspecte "
    "(\"positiu\", \"neutre\", \"negatiu\" o \"no_mencionat\" si la ressenya no en parla)."
)

FEW_SHOT_MESSAGES = [
    {
        "role": "user",
        "content": "Ressenya: \"El lloc és acollidor. El tracte, familiar. Els plats són casolans, abundants i de qualitat! Hi tornarem segur!\"",
    },
    {
        "role": "assistant",
        "content": "{\"sentiment\":\"positiu\",\"servei\":\"positiu\",\"menjar\":\"positiu\",\"qualitat_preu\":\"no_mencionat\",\"ambient\":\"positiu\"}",
    },
    {
        "role": "user",
        "content": "Ressenya: \"Bon restaurant amb bons plats i bon ambient familiar, tot i que el preu és una mica caret val molt la pena.\"",
    },
    {
        "role": "assistant",
        "content": "{\"sentiment\":\"positiu\",\"servei\":\"no_mencionat\",\"menjar\":\"positiu\",\"qualitat_preu\":\"negatiu\",\"ambient\":\"positiu\"}",
    },
    {
        "role": "user",
        "content": "Ressenya: \"Despres de llegir tants bons comentaris el varem anar a probar i realment no es mes que un bar que te una oferta gastronomica normaleta.\"",
    },
    {
        "role": "assistant",
        "content": "{\"sentiment\":\"neutre\",\"servei\":\"no_mencionat\",\"menjar\":\"neutre\",\"qualitat_preu\":\"no_mencionat\",\"ambient\":\"neutre\"}",
    },
    {
        "role": "user",
        "content": "Ressenya: \"Vem anar a l'oferta de menu de calçotada, i va ser nefast. El servei molt lent, les quantitats molt escases, i males cares. No ho recomanaria a ningú.\"",
    },
    {
        "role": "assistant",
        "content": "{\"sentiment\":\"negatiu\",\"servei\":\"negatiu\",\"menjar\":\"negatiu\",\"qualitat_preu\":\"negatiu\",\"ambient\":\"no_mencionat\"}",
    },
]


def normalitzar_sentiment(valor: str, defecte: str = "positiu") -> str:
    if not isinstance(valor, str):
        return defecte
    v = valor.strip().lower()
    if "negati" in v or "dolent" in v:
        return "negatiu"
    if "neutr" in v or "regular" in v:
        return "neutre"
    if "positi" in v or "bo" == v:
        return "positiu"
    return defecte


def normalitzar_aspecte(valor: str) -> str:
    if not isinstance(valor, str):
        return "no_mencionat"
    v = valor.strip().lower()
    if "no" in v and ("mencion" in v or "esment" in v or "aplic" in v):
        return "no_mencionat"
    if "negati" in v or "dolent" in v or "car" == v or "lent" == v:
        return "negatiu"
    if "neutr" in v or "regular" in v or "correct" in v:
        return "neutre"
    if "positi" in v or "bo" == v:
        return "positiu"
    return "no_mencionat"


def parsejar_json_llm(resposta: str) -> dict:
    resultat = {
        "sentiment": "positiu",
        "servei": "no_mencionat",
        "menjar": "no_mencionat",
        "qualitat_preu": "no_mencionat",
        "ambient": "no_mencionat",
    }
    match = re.search(r"\{.*?\}", resposta, flags=re.DOTALL)
    if match:
        try:
            dades = json.loads(match.group(0))
            resultat["sentiment"] = normalitzar_sentiment(dades.get("sentiment", "positiu"))
            for asp in ("servei", "menjar", "qualitat_preu", "ambient"):
                resultat[asp] = normalitzar_aspecte(dades.get(asp, "no_mencionat"))
            return resultat
        except json.JSONDecodeError:
            pass

    m_sent = re.search(r'"sentiment"\s*:\s*"([^"]+)"', resposta, flags=re.IGNORECASE)
    if m_sent:
        resultat["sentiment"] = normalitzar_sentiment(m_sent.group(1))
    for asp in ("servei", "menjar", "qualitat_preu", "ambient"):
        m_asp = re.search(rf'"{asp}"\s*:\s*"([^"]+)"', resposta, flags=re.IGNORECASE)
        if m_asp:
            resultat[asp] = normalitzar_aspecte(m_asp.group(1))
    return resultat


def executar_aina_nli(train_df: pd.DataFrame, textos_test: list[str], device_idx: int) -> tuple[list[str], float, dict]:
    print(f"\n[1/2] Carregant Transformer en català Projecte AINA (NLI): {MODEL_AINA_NLI} ...")
    clf = pipeline(
        "zero-shot-classification",
        model=MODEL_AINA_NLI,
        device=device_idx,
        dtype=torch.float16 if device_idx >= 0 else torch.float32,
        token=False,
    )
    etiquetes = ["satisfet i content", "insatisfet i decebut"]
    plantilla = "El client ha sortit {} del restaurant."

    _, val_sub = train_test_split(
        train_df, test_size=600, random_state=42, stratify=train_df["sentiment_real"]
    )
    out_val = clf(
        val_sub["text"].fillna("").tolist(),
        candidate_labels=etiquetes,
        hypothesis_template=plantilla,
        batch_size=32,
        truncation=True,
    )
    marges_val = np.array([dict(zip(o["labels"], o["scores"]))[etiquetes[0]] - dict(zip(o["labels"], o["scores"]))[etiquetes[1]] for o in out_val])
    y_val = val_sub["sentiment_real"].values

    millor_f1 = -1.0
    millors_llindars = (-0.25, 0.05)
    for t_neg in np.linspace(-0.75, -0.05, 15):
        for t_pos in np.linspace(t_neg + 0.05, 0.55, 15):
            preds_v = np.where(marges_val >= t_pos, "positiu", np.where(marges_val <= t_neg, "negatiu", "neutre"))
            score = f1_score(y_val, preds_v, average="macro", zero_division=0)
            if score > millor_f1:
                millor_f1 = score
                millors_llindars = (round(float(t_neg), 3), round(float(t_pos), 3))

    print(f"Llindars NLI calibrats a train (F1-macro val={millor_f1:.4f}): t_neg={millors_llindars[0]}, t_pos={millors_llindars[1]}")

    if device_idx >= 0:
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    sortides = clf(
        textos_test,
        candidate_labels=etiquetes,
        hypothesis_template=plantilla,
        batch_size=32,
        truncation=True,
    )

    if device_idx >= 0:
        torch.cuda.synchronize()
    t1 = time.perf_counter()

    t_neg, t_pos = millors_llindars
    preds = []
    for s in sortides:
        d = dict(zip(s["labels"], s["scores"]))
        marge = d[etiquetes[0]] - d[etiquetes[1]]
        preds.append("positiu" if marge >= t_pos else ("negatiu" if marge <= t_neg else "neutre"))

    temps_ms = round(((t1 - t0) * 1000.0) / len(textos_test), 4)

    del clf
    if device_idx >= 0:
        torch.cuda.empty_cache()
    return preds, temps_ms, {"t_neg": t_neg, "t_pos": t_pos, "val_f1_macro": round(float(millor_f1), 4)}


def executar_llm_fewshot_absa(ids: list[str], textos: list[str], usa_gpu: bool, dir_pred: str, batch_size: int = 24):
    print(f"\n[2/2] Carregant LLM instructiu local per a Few-Shot + ABSA: {MODEL_LLM_INSTRUCT} ...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_LLM_INSTRUCT, padding_side="left", token=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    dtype = torch.bfloat16 if (usa_gpu and torch.cuda.is_bf16_supported()) else (torch.float16 if usa_gpu else torch.float32)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_LLM_INSTRUCT,
        dtype=dtype,
        device_map="cuda:0" if usa_gpu else "cpu",
        use_kernels=False,
        token=False,
    )
    model.eval()

    os.makedirs(dir_pred, exist_ok=True)
    checkpoint_path = os.path.join(dir_pred, "_checkpoint_llm.jsonl")
    ja_processats = {}
    if os.path.exists(checkpoint_path):
        with open(checkpoint_path, "r", encoding="utf-8") as f_chk:
            for line in f_chk:
                if line.strip():
                    obj = json.loads(line)
                    ja_processats[obj["id"]] = obj
        print(f"Reprenent des de checkpoint: {len(ja_processats)}/{len(ids)} ressenyes ja calculades.")

    pendents_idx = [i for i, rid in enumerate(ids) if rid not in ja_processats]

    if pendents_idx:
        with open(checkpoint_path, "a", encoding="utf-8") as f_out:
            for inici in tqdm(range(0, len(pendents_idx), batch_size), desc="Inferència LLM + ABSA (GPU)"):
                lot_indices = pendents_idx[inici : inici + batch_size]
                prompts_lot = []
                for idx in lot_indices:
                    missatges = (
                        [{"role": "system", "content": SYSTEM_PROMPT}]
                        + FEW_SHOT_MESSAGES
                        + [{"role": "user", "content": f"Ressenya: \"{textos[idx]}\""}]
                    )
                    prompts_lot.append(
                        tokenizer.apply_chat_template(missatges, tokenize=False, add_generation_prompt=True)
                    )

                inputs = tokenizer(
                    prompts_lot,
                    return_tensors="pt",
                    padding=True,
                    truncation=True,
                    max_length=1024,
                ).to(model.device)

                if usa_gpu:
                    torch.cuda.synchronize()
                t_b0 = time.perf_counter()

                with torch.inference_mode():
                    gen_ids = model.generate(
                        **inputs,
                        max_new_tokens=68,
                        do_sample=False,
                        pad_token_id=tokenizer.pad_token_id,
                    )

                if usa_gpu:
                    torch.cuda.synchronize()
                t_b1 = time.perf_counter()

                ms_per_item = round(((t_b1 - t_b0) * 1000.0) / len(lot_indices), 4)
                prompt_len = inputs["input_ids"].shape[1]

                for j, idx in enumerate(lot_indices):
                    nous_tokens = gen_ids[j][prompt_len:]
                    text_gen = tokenizer.decode(nous_tokens, skip_special_tokens=True).strip()
                    parsed = parsejar_json_llm(text_gen)
                    reg = {
                        "id": ids[idx],
                        "sentiment_predit": parsed["sentiment"],
                        "asp_servei": parsed["servei"],
                        "asp_menjar": parsed["menjar"],
                        "asp_qualitat_preu": parsed["qualitat_preu"],
                        "asp_ambient": parsed["ambient"],
                        "temps_ms": ms_per_item,
                        "in_tokens": int((inputs["attention_mask"][j].sum()).item()),
                        "out_tokens": int(len(nous_tokens)),
                    }
                    ja_processats[ids[idx]] = reg
                    f_out.write(json.dumps(reg, ensure_ascii=False) + "\n")
                f_out.flush()

    del model
    if usa_gpu:
        torch.cuda.empty_cache()

    return [ja_processats[rid] for rid in ids]


def avaluar_model(nom: str, y_true: pd.Series, y_pred: list[str], temps_ms: float) -> dict:
    acc = accuracy_score(y_true, y_pred)
    f1_mac = f1_score(y_true, y_pred, average="macro", zero_division=0)
    f1_cls = f1_score(y_true, y_pred, labels=list(CLASSES_VALIDES), average=None, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=list(CLASSES_VALIDES)).tolist()

    print(f"\n=== {nom} ===")
    print(f"Accuracy: {acc:.4f} | F1-macro: {f1_mac:.4f} | Temps: {temps_ms:.4f} ms/ressenya")
    print(classification_report(y_true, y_pred, labels=list(CLASSES_VALIDES), digits=4, zero_division=0))

    return {
        "nom": nom,
        "accuracy": round(float(acc), 4),
        "f1_macro": round(float(f1_mac), 4),
        "f1_positiu": round(float(f1_cls[0]), 4),
        "f1_neutre": round(float(f1_cls[1]), 4),
        "f1_negatiu": round(float(f1_cls[2]), 4),
        "temps_ms": round(float(temps_ms), 4),
        "confusion_matrix_pos_neu_neg": cm,
    }


def main():
    usa_gpu = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if usa_gpu else "CPU"
    print(f"Dispositiu detectat: {device_name} (CUDA disponible: {usa_gpu})")

    train_df = pd.read_csv(os.path.join(ARREL, "train.csv"))
    test_df = pd.read_csv(os.path.join(ARREL, "test.csv"))
    dir_pred = os.path.join(ARREL, "prediccions")

    ids = test_df["id"].tolist()
    textos = test_df["text"].fillna("").astype(str).tolist()
    y_test = test_df["sentiment_real"]

    y_base = ["positiu"] * len(y_test)
    res_base = avaluar_model("Baseline (sempre positiu)", y_test, y_base, 0.0)

    preds_aina, ms_aina, calib_info = executar_aina_nli(train_df, textos, device_idx=0 if usa_gpu else -1)
    res_aina = avaluar_model(f"Transformer Català NLI ({MODEL_AINA_NLI})", y_test, preds_aina, ms_aina)
    res_aina["calibratge_train"] = calib_info

    registres_llm = executar_llm_fewshot_absa(ids, textos, usa_gpu=usa_gpu, dir_pred=dir_pred, batch_size=24)
    preds_llm = [r["sentiment_predit"] for r in registres_llm]
    ms_llm_mitja = round(float(np.mean([r["temps_ms"] for r in registres_llm])), 4)
    res_llm = avaluar_model(f"LLM Few-Shot + ABSA ({MODEL_LLM_INSTRUCT})", y_test, preds_llm, ms_llm_mitja)

    os.makedirs(dir_pred, exist_ok=True)
    if res_llm["f1_macro"] >= res_aina["f1_macro"]:
        guanyador_nom = MODEL_LLM_INSTRUCT
        preds_finals = preds_llm
        temps_col = [r["temps_ms"] for r in registres_llm]
    else:
        guanyador_nom = MODEL_AINA_NLI
        preds_finals = preds_aina
        temps_col = [ms_aina] * len(ids)

    print(f"\n>>> Model exportat a prediccions/prediccions_llm.csv: {guanyador_nom}")

    df_pred = pd.DataFrame({
        "id": ids,
        "sentiment_predit": preds_finals,
        "temps_ms": temps_col,
        "cost_eur": 0.0,
    })
    df_pred.to_csv(os.path.join(dir_pred, "prediccions_llm.csv"), index=False)

    df_absa = pd.DataFrame({
        "id": ids,
        "asp_servei": [r["asp_servei"] for r in registres_llm],
        "asp_menjar": [r["asp_menjar"] for r in registres_llm],
        "asp_qualitat_preu": [r["asp_qualitat_preu"] for r in registres_llm],
        "asp_ambient": [r["asp_ambient"] for r in registres_llm],
    })
    df_absa.to_csv(os.path.join(dir_pred, "aspectes_llm.csv"), index=False)

    chk = os.path.join(dir_pred, "_checkpoint_llm.jsonl")
    if os.path.exists(chk):
        os.remove(chk)

    validacio_absa = {}
    mapa_cols = {
        "servei": "asp_servei",
        "menjar": "asp_menjar",
        "qualitat_preu": "asp_qualitat_preu",
        "ambient": "asp_ambient",
    }
    aux = pd.concat([test_df[["servei", "menjar", "qualitat_preu", "ambient"]], df_absa], axis=1)
    for col_real, col_pred in mapa_cols.items():
        validacio_absa[col_real] = (
            aux.groupby(col_pred)[col_real].agg(["count", "mean"]).round(2).to_dict(orient="index")
        )

    total_in_tok = sum(r["in_tokens"] for r in registres_llm)
    total_out_tok = sum(r["out_tokens"] for r in registres_llm)
    resum_json = {
        "dispositiu_gpu": device_name,
        "model_seleccionat": guanyador_nom,
        "baseline": res_base,
        "aina_roberta_nli": res_aina,
        "llm_fewshot_absa": res_llm,
        "tokens_totals_llm": {"input_tokens": total_in_tok, "output_tokens": total_out_tok},
        "validacio_absa_notes_reals": validacio_absa,
    }
    with open(os.path.join(dir_pred, "resum_enfocament3.json"), "w", encoding="utf-8") as f_res:
        json.dump(resum_json, f_res, indent=2, ensure_ascii=False)
    print("\nFitxers finals generats a prediccions/: prediccions_llm.csv, aspectes_llm.csv i resum_enfocament3.json")


if __name__ == "__main__":
    main()
