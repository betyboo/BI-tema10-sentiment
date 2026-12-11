"""
Pas 1 del lexicon: descarregar ML-SentiCon (català) i explorar-lo.
"""
import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd

# 1. Descarregem el diccionari 
URL = "https://raw.githubusercontent.com/ITALIC-US/ML-Senticon/main/senticon.ca.xml"
urllib.request.urlretrieve(URL, "senticon.ca.xml")

# 2. Llegim l'XML i el convertim en una taula
arbre = ET.parse("senticon.ca.xml")
files = []
for capa in arbre.getroot().findall("layer"):
    nivell = int(capa.get("level"))
    for grup in capa:                        
        for lema in grup.findall("lemma"):
            files.append({
                "lema": lema.text.strip(),
                "categoria": lema.get("pos"),
                "polaritat": float(lema.get("pol")),
                "desviacio": float(lema.get("std")),
                "capa": nivell,
            })
lex = pd.DataFrame(files)

# 3. Resum general
print("Total d'entrades:", len(lex))
print("Lemes diferents:", lex["lema"].nunique())
print("Positius:", (lex["polaritat"] > 0).sum(), "| Negatius:", (lex["polaritat"] < 0).sum())
print("\nEntrades per capa:")
print(lex.groupby("capa").size())

# 4. Comprovar paraules típiques de ressenyes de restaurants
paraules = ["bo", "excel·lent", "boníssim", "agradar", "recomanable",
            "dolent", "pèssim", "car", "lent", "fred"]
print("\nParaules de ressenyes:")
for p in paraules:
    trobades = lex[lex["lema"] == p]
    if len(trobades) == 0:
        print(f"  {p:12} -> NO HI ÉS")
    else:
        for _, f in trobades.iterrows():
            print(f"  {p:12} -> polaritat {f['polaritat']:+.3f}  ({f['categoria']}, capa {f['capa']})")