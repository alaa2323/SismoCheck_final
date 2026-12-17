"""AI-EXPERT : apprend un arbre de décision sur le dataset du séisme (Népal) et écrit ai_model.json.

Fichier attendu : data/Earthquake_train.csv (caractéristiques + colonne damage_grade).
Si ce fichier n'existe pas, on utilise la version en deux fichiers du guide :
data/train_values.csv et data/train_labels.csv.
"""
import json
import os

import pandas as pd
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, export_text

COLUMNS = {"age": "age", "count_floors_pre_eq": "nb_etages"}   # colonne du dataset -> champ SismoCheck
LEVELS = {1: "faible", 2: "moyen", 3: "eleve"}                 # damage_grade -> niveau

# 1. Charger et nettoyer
if os.path.exists("data/Earthquake_train.csv"):
    df = pd.read_csv("data/Earthquake_train.csv")
else:
    df = pd.read_csv("data/train_values.csv").merge(pd.read_csv("data/train_labels.csv"), on="building_id")
rows_before = len(df)
df = df.dropna(subset=list(COLUMNS) + ["damage_grade"])
df = df[df["age"] < 200]                                        # les âges 995 sont aberrants
print(f"Lignes lues : {rows_before} | lignes utilisées : {len(df)} (âges aberrants retirés : {rows_before - len(df)})")
X = df[list(COLUMNS)].rename(columns=COLUMNS)
y = df["damage_grade"].map(LEVELS)
print("Répartition des niveaux :", y.value_counts().to_dict())

# 2. Entraîner et évaluer
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
model = DecisionTreeClassifier(max_depth=3, min_samples_leaf=500, class_weight="balanced", random_state=42)
model.fit(X_train, y_train)
score = balanced_accuracy_score(y_test, model.predict(X_test))
print(f"Précision équilibrée : {score:.2f} (hasard = 0.33)")
print(export_text(model, feature_names=list(X.columns)))

# 3. Transformer les feuilles « moyen » et « eleve » en règles SismoCheck
tree = model.tree_
leaf_of_row = model.apply(X_train)


def leaves(node=0, bounds=None):
    bounds = bounds or {}
    if tree.children_left[node] == -1:
        yield node, bounds
        return
    field, limit = X.columns[tree.feature[node]], int(tree.threshold[node])   # entiers : <= 17.5 équivaut à <= 17
    yield from leaves(tree.children_left[node], {**bounds, (field, "<="): limit})
    yield from leaves(tree.children_right[node], {**bounds, (field, ">"): limit})


rules = []
for node, bounds in leaves():
    level = model.classes_[tree.value[node][0].argmax()]
    if level == "faible":                                       # « faible » est déjà le niveau par défaut
        continue
    group = y_train[leaf_of_row == node]
    share = round(100 * (group == level).mean())
    number = len(rules) + 1
    rules.append({
        "name": f"IA{number:02d} - Règle apprise (Népal)",
        "level": level,
        "conditions": [{"field": f, "op": op, "value": str(v)} for (f, op), v in bounds.items()],
        "message": f"Dataset Népal : {share} % des {len(group)} bâtiments de ce groupe ont des dommages de niveau {level}.",
    })

with open("ai_model.json", "w", encoding="utf-8") as f:
    json.dump({"dataset": "Richter's Predictor (séisme de Gorkha, Népal, 2015)", "rows": len(df),
               "score": round(score, 2), "rules": rules}, f, ensure_ascii=False, indent=2)
print(f"{len(rules)} règle(s) écrite(s) dans ai_model.json")
