# Industrialisation d'un modèle de Machine Learning — Projet Iris (MLOps)

Ce projet prolonge l'Exercice 1 (DVC + Iris) avec l'intégration MLOps complète de
l'Exercice 4 : pipeline DVC `prepare → train → evaluate → deploy`, métriques,
workflow GitHub Actions + CML, containerisation Docker et promotion automatique
du meilleur modèle.

Le stockage distant demandé par l'énoncé est **Backblaze B2**. Dans ce projet, il
est remplacé par le **remote Hugging Face compatible S3 déjà configuré**
(`hfremote`, `s3://MLTP-dvc/dvc-store/iris`). Le reste de la démarche est identique.
Le document de référence est `Exercice_4_Integration_MLOps_B2.pdf`.

Dépôt GitHub : <https://github.com/moussIlyas/ml_dvc_iris>

## 1. Prérequis

- Python 3.10+ (3.11 recommandé), `pip`, `git`
- Docker (pour l'étape 3)
- Un compte GitHub avec Actions activé
- Les identifiants S3 Hugging Face (access key / secret key) déjà utilisés pour
  `hfremote`

## 2. Installation

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
dvc --version                    # 3.63.0
```

`requirements.txt` contient `dvc[s3]==3.63.0` (support S3, utilisé pour joindre
Hugging Face), `pathspec<1` (DVC 3.63.0 casse avec `pathspec` 1.x :
`cannot import name '_DIR_MARK'`), ainsi que `pandas`, `scikit-learn`, `pyyaml`
et `joblib`.

## 3. Remote Hugging Face (inchangé)

La configuration est déjà versionnée dans `.dvc/config` :

```ini
[core]
    remote = hfremote
['remote "localremote"']
    url = ../../dvc_storage
['remote "hfremote"']
    url = s3://MLTP-dvc/dvc-store/iris
    endpointurl = https://s3.hf.co/moussll
    region = us-east-1
```

`hfremote` est le remote par défaut ; `localremote` reste disponible comme copie
locale de secours. Ni l'endpoint ni la région ne sont des secrets.

Fournir les identifiants **hors de Git**, au choix :

Option A – fichier `.env` (recommandé, utilisé aussi par Docker) :

```bash
cp .env.example .env
# éditer .env et renseigner HF_ACCESS_KEY_ID / HF_SECRET_ACCESS_KEY
set -a
source .env
set +a
git check-ignore -v .env
```

Option B – configuration locale DVC `.dvc/config.local` :

```bash
dvc remote modify --local hfremote access_key_id "<HF_ACCESS_KEY_ID>"
dvc remote modify --local hfremote secret_access_key "<HF_SECRET_ACCESS_KEY>"
git check-ignore -v .dvc/config.local
```

`.env` et `.dvc/config.local` sont exclus par Git : ils ne doivent jamais être
committés ni copiés dans une image Docker.

## 4. Pipeline DVC

```bash
dvc repro
```

Le pipeline est déclaré dans `dvc.yaml` :

| Stage | Entrées | Sorties |
|-------|---------|---------|
| `prepare` | `data/iris.csv`, `scripts/preprocess.py` | `data/iris_preprocessed.csv` |
| `train` | `data/iris_preprocessed.csv`, `src/train.py`, `params.yaml` | `models/random_forest.pkl`, `metrics/train_metrics.json`, `metrics/feature_importances.json` |
| `evaluate` | `models/random_forest.pkl`, `data/iris_preprocessed.csv`, `src/evaluate.py` | `metrics/eval_metrics.json`, `metrics/class_metrics.json` |
| `deploy` | `models/random_forest.pkl`, `metrics/eval_metrics.json`, `scripts/deploy.py` | `models/production_model.pkl`, `metrics/best_metrics.json` |

Le graphe complet est décrit dans `rapport/graphs/pipeline.mmd` (source Mermaid)
et rendu en image dans le rapport.

Les hyperparamètres sont dans `params.yaml` :

```yaml
data:
  test_size: 0.2
  random_state: 42

model:
  n_estimators: 100
  max_depth: 5
  random_state: 42
```

Résultat observé en local :

```text
Accuracy (test): 0.9333
Accuracy (données complètes): 0.9867
Accuracy actuelle : 0.9867
Meilleure accuracy précédente : -1.0000
Nouveau meilleur modèle détecté. Déploiement en production...
```

Les métriques (`cache: false`) sont versionnées dans Git. Le modèle et les
données sont gérés par DVC : `dvc push` les envoie vers `hfremote`, `dvc pull`
les restaure.

### Promotion du meilleur modèle

`scripts/deploy.py` compare `accuracy_full_data` à la meilleure accuracy connue
dans `metrics/best_metrics.json`. Si le modèle courant est meilleur, il copie
`models/random_forest.pkl` vers `models/production_model.pkl` et met à jour
`best_metrics.json`.

Le stage `deploy` utilise `persist: true` sur ses sorties : DVC ne les supprime
pas avant d'exécuter le script, ce qui permet de lire le meilleur score
précédent. Sans cela, `best_metrics.json` serait effacé avant lecture et
« Meilleure accuracy précédente » afficherait toujours `-1.0000`.

Test avec un modèle volontairement moins bon (`max_depth: 2`) :

```text
Accuracy actuelle : 0.9600
Meilleure accuracy précédente : 0.9867
Accuracy non améliorée. Aucun déploiement effectué.
```

## 5. Rapport CML

```bash
python scripts/generate_cml_report.py
cat reports/cml_report.md
```

Le script lit les quatre fichiers de métriques et produit un rapport Markdown
(tableaux d'importances et de F1 par classe), sans image. C'est ce rapport que
CML publie dans la Pull Request.

## 6. GitHub Actions + CML

Le workflow est dans `.github/workflows/mlops-pipeline.yml`. Secrets à créer dans
**Settings → Secrets and variables → Actions** :

| Nom du secret | Valeur |
|---------------|--------|
| `HF_ACCESS_KEY_ID` | access key Hugging Face |
| `HF_SECRET_ACCESS_KEY` | secret key Hugging Face |
| `HF_DEFAULT_REGION` | optionnel, `us-east-1` par défaut |

Le workflow expose ces secrets sous les noms `AWS_ACCESS_KEY_ID` /
`AWS_SECRET_ACCESS_KEY` lus par DVC/s3fs, jamais dans un fichier versionné.

> **Avant le premier push GitHub** : lancer `dvc push` en local pour envoyer les
> objets référencés par `dvc.lock` (notamment `models/random_forest.pkl`). Sans
> cela, l'étape `dvc pull` de la CI échoue car le bucket ne contient pas encore
> ces objets.

Déroulement :

1. `dvc pull` restaure données et modèles depuis Hugging Face ;
2. `dvc repro` réexécute `prepare`, `train`, `evaluate` et `deploy` ;
3. le rapport CML est publié en commentaire de Pull Request et dans le résumé du run ;
4. sur `main` uniquement : le bot commite `dvc.lock` et `metrics/`, exécute
   `dvc push` **avant** `git push`, avec `[skip ci]` pour éviter une boucle ;
5. le job `build-and-push-image` publie `iris-production:latest` sur ghcr.io.

## 7. Docker

```bash
docker build -t ml-dvc-iris:latest .

docker run --rm \
  -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_DEFAULT_REGION \
  ml-dvc-iris:latest
```

Variante avec le fichier `.env` (ignoré par Git et Docker) :

```bash
docker run --rm --env-file .env ml-dvc-iris:latest
```

L'image exécute `dvc pull && dvc repro`. Les identifiants sont fournis **à
l'exécution** : aucun `ENV`, `ARG` ou `COPY .env` dans l'image.
`.dockerignore` exclut `.git`, `.dvc/cache`, `.dvc/config.local`, `.env`, les
données et les modèles, sauf `models/production_model.pkl` nécessaire à l'image
de production.

## 8. Test end-to-end avec une Pull Request

```bash
git checkout -b feature/test-mlops
# modifier params.yaml, par exemple max_depth: 5 -> 4
git add params.yaml
git commit -m "Test: change max_depth for CI"
git push -u origin feature/test-mlops
```

Ouvrir une Pull Request vers `main` : le workflow se déclenche, `dvc pull` et
`dvc repro` s'exécutent, CML commente les métriques. Une PR ne pousse rien vers
Hugging Face et ne modifie pas `main`. Après fusion, le stage `deploy` promeut le
modèle si l'accuracy s'améliore, le bot publie `dvc.lock`/`metrics/`, puis
l'image de production est publiée sur ghcr.io.

Récupérer ensuite le travail de la CI :

```bash
git checkout main
git pull
dvc pull
cat metrics/best_metrics.json
```

## 9. Sécurité

- Les identifiants Hugging Face ne vont **jamais** dans Git, dans le code, dans
  les logs ni dans l'image Docker.
- `.env`, `.env.local` et `.dvc/config.local` sont ignorés.
- En cas de fuite : révoquer la clé côté Hugging Face et en créer une nouvelle ;
  la retirer du dernier commit ne suffit pas, elle reste dans l'historique Git.

## 10. Récapitulatif des commandes

```bash
pip install -r requirements.txt
dvc pull
dvc repro
python scripts/generate_cml_report.py
dvc push
docker build -t ml-dvc-iris:latest .
git add dvc.yaml dvc.lock params.yaml src/ scripts/ metrics/ models/.gitignore \
        .github/ Dockerfile .dockerignore .gitattributes requirements.txt README.md
git commit -m "Exercise 4: full MLOps integration with Hugging Face remote"
git push
```

Le rapport détaillé avec captures est disponible dans `rapport.pdf`. Le graphe du
pipeline est décrit dans `rapport/graphs/pipeline.mmd` et rendu en image par
Mermaid CLI. Les figures 15 et 16 sont de vraies captures de la Pull Request #1
et du dépôt GitHub, et la figure 4 est une capture du bucket Hugging Face ;
toutes sont stockées dans `rapport/screenshots/`. Pour régénérer le
rapport :

```bash
./rapport/render_graphs.sh          # Node.js requis (npx)
pip install reportlab pillow
python rapport/generate_rapport.py
```
