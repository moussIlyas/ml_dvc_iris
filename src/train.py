"""Entraîne un RandomForest sur le dataset Iris prétraité.

Sorties :
- models/random_forest.pkl
- metrics/train_metrics.json        (accuracy sur le jeu de test)
- metrics/feature_importances.json  (importance de chaque variable)
"""

import json
from pathlib import Path

import joblib
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split


def main():
    with open("params.yaml", "r", encoding="utf-8") as f:
        params = yaml.safe_load(f)

    df = pd.read_csv("data/iris_preprocessed.csv")
    X = df.drop(columns=["target"])
    y = df["target"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=params["data"]["test_size"],
        random_state=params["data"]["random_state"],
        stratify=y,
    )

    model = RandomForestClassifier(
        n_estimators=params["model"]["n_estimators"],
        max_depth=params["model"]["max_depth"],
        random_state=params["model"]["random_state"],
    )
    model.fit(X_train, y_train)

    accuracy_test = accuracy_score(y_test, model.predict(X_test))

    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    joblib.dump(model, models_dir / "random_forest.pkl")

    metrics_dir = Path("metrics")
    metrics_dir.mkdir(exist_ok=True)
    with (metrics_dir / "train_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(
            {
                "accuracy_test": accuracy_test,
                "n_estimators": params["model"]["n_estimators"],
                "max_depth": params["model"]["max_depth"],
                "test_size": params["data"]["test_size"],
            },
            f,
            indent=4,
        )

    feature_importances = [
        {"feature": feature, "importance": float(importance)}
        for feature, importance in zip(X.columns, model.feature_importances_)
    ]
    with (metrics_dir / "feature_importances.json").open("w", encoding="utf-8") as f:
        json.dump(feature_importances, f, indent=4)

    print(f"Accuracy (test): {accuracy_test:.4f}")


if __name__ == "__main__":
    main()
