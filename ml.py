"""Entraînement et évaluation des modèles sur Earthquake_train.csv."""
import json, os, tempfile, time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "datasets", "Earthquake_train.csv.gz")
SHIPPED = os.path.join(BASE, "ml_results.json")
LIVE = os.path.join(tempfile.gettempdir(), "sismocheck_ml_results.json")
MODELS = {"tree": "Decision Tree", "forest": "Random Forest", "mlp": "Réseau de neurones"}
SIZES = {10000: "10 000 (rapide)", 30000: "30 000", 0: "Tout le dataset (plusieurs minutes)"}


def load_results():
    for path in (LIVE, SHIPPED):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return None


def train(sample=30000, depth=14, trees=100, out=LIVE):
    import pandas as pd
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
    from sklearn.model_selection import train_test_split
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    df = pd.read_csv(DATA)
    total = len(df)
    if sample and sample < total:
        df, _ = train_test_split(df, train_size=sample, stratify=df.damage_grade, random_state=42)
    y = df.damage_grade
    raw = df.drop(columns=["damage_grade", "building_id"])
    X = pd.get_dummies(raw, dtype="int8")
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    estimators = {
        "tree": DecisionTreeClassifier(max_depth=depth, min_samples_leaf=20, random_state=42),
        "forest": RandomForestClassifier(n_estimators=trees, max_depth=depth + 6, min_samples_leaf=3,
                                         n_jobs=-1, random_state=42),
        "mlp": make_pipeline(StandardScaler(), MLPClassifier((64, 32), batch_size=256, max_iter=60,
                                                             early_stopping=True, random_state=42)),
    }

    def grouped(values):
        # regroupe les colonnes one-hot sous leur variable d'origine
        sums = {}
        for col, v in zip(X.columns, values):
            name = next((c for c in raw.columns if col == c or (col.startswith(c + "_") and c not in X.columns)), col)
            sums[name] = sums.get(name, 0) + float(v)
        return sorted(((k, round(v, 4)) for k, v in sums.items()), key=lambda kv: -kv[1])[:12]

    models = {}
    for key, est in estimators.items():
        start = time.time()
        est.fit(Xtr, ytr)
        seconds = round(time.time() - start, 1)
        pred = est.predict(Xte)
        p, r, f, s = precision_recall_fscore_support(yte, pred, labels=[1, 2, 3], zero_division=0)
        if key == "mlp":
            n = min(3000, len(Xte))
            imp = permutation_importance(est, Xte.iloc[:n], yte.iloc[:n], n_repeats=2, random_state=42).importances_mean
            imp = imp.clip(0)
            imp = imp / (imp.sum() or 1)
        else:
            imp = est.feature_importances_
        models[key] = {
            "name": MODELS[key], "seconds": seconds,
            "accuracy": float(accuracy_score(yte, pred)),
            "train_accuracy": float(accuracy_score(ytr, est.predict(Xtr))),
            "precision": float(p.mean()), "recall": float(r.mean()), "f1": float(f.mean()),
            "f1_micro": float(accuracy_score(yte, pred)),
            "classes": [[float(p[i]), float(r[i]), float(f[i]), int(s[i])] for i in range(3)],
            "confusion": confusion_matrix(yte, pred, labels=[1, 2, 3]).tolist(),
            "importance": grouped(imp),
        }

    numeric = df.drop(columns=["building_id"]).select_dtypes("number")
    top = numeric.corr().damage_grade.abs().sort_values(ascending=False).index[:10]
    corr = numeric[list(top)].corr().round(2)

    def by_grade(col):
        t = pd.crosstab(df[col], df.damage_grade, normalize="index").reindex(columns=[1, 2, 3], fill_value=0)
        return {"labels": [str(i) for i in t.index], "grades": [(t[g] * 100).round(1).tolist() for g in (1, 2, 3)]}

    result = {
        "trained_at": time.strftime("%d/%m/%Y %H:%M"), "total": total, "rows": len(df),
        "features": raw.shape[1], "test_rows": len(yte), "depth": depth, "trees": trees,
        "distribution": [int((y == g).sum()) for g in (1, 2, 3)],
        "baseline": float(y.value_counts(normalize=True).max()),
        "corr": {"labels": list(corr.columns), "values": corr.values.tolist()},
        "factors": {c: by_grade(c) for c in ("foundation_type", "roof_type", "ground_floor_type",
                    "has_superstructure_mud_mortar_stone", "has_superstructure_rc_engineered",
                    "count_floors_pre_eq")},
        "models": models,
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f)
    return result


if __name__ == "__main__":
    r = train(sample=0, out=SHIPPED)
    for m in r["models"].values():
        print(m["name"], *(f"{k}={m[k]:.3f}" for k in ("accuracy", "precision", "recall", "f1")), m["seconds"])
