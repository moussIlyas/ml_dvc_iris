"""Évalue le modèle entraîné sur l'ensemble des données prétraitées.

Sorties :
- metrics/eval_metrics.json   (accuracy sur toutes les données)
- metrics/class_metrics.json  (precision / recall / f1 / support par classe)
"""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.metrics import accuracy_score, classification_report


def main():
    model = joblib.load("models/random_forest.pkl")

    df = pd.read_csv("data/iris_preprocessed.csv")
    X = df.drop(columns=["target"])
    y = df["target"]

    predictions = model.predict(X)
    accuracy_full_data = accuracy_score(y, predictions)

    metrics_dir = Path("metrics")
    metrics_dir.mkdir(exist_ok=True)
    with (metrics_dir / "eval_metrics.json").open("w", encoding="utf-8") as f:
        json.dump({"accuracy_full_data": accuracy_full_data}, f, indent=4)

    report = classification_report(
        y, predictions, output_dict=True, zero_division=0
    )
    target_names = load_iris().target_names
    class_metrics = []
    for label, values in report.items():
        if label in ("accuracy", "macro avg", "weighted avg"):
            continue
        class_name = target_names[int(label)] if str(label).isdigit() else str(label)
        class_metrics.append(
            {
                "class": class_name,
                "precision": values["precision"],
                "recall": values["recall"],
                "f1": values["f1-score"],
                "support": values["support"],
            }
        )

    with (metrics_dir / "class_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(class_metrics, f, indent=4)

    print(f"Accuracy (données complètes): {accuracy_full_data:.4f}")


if __name__ == "__main__":
    main()
