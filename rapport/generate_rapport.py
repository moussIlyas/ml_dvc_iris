#!/usr/bin/env python3
"""Génère le rapport PDF du projet MLOps Iris (variante Hugging Face S3).

- fabrique des captures « terminal » à partir des commandes et sorties réellement
  exécutées en local, et reprend la capture réelle de la Pull Request ;
- assemble un PDF A4 avec reportlab.

Sortie : ../rapport.pdf  (racine du projet ex1_ml_dvc_iris)
"""
from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SHOTS = HERE / "screenshots"
OUT_PDF = PROJECT / "rapport.pdf"

# ----------------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------------
NAVY = colors.HexColor("#1e3a5f")
TEAL = colors.HexColor("#0f766e")
HF_YELLOW = colors.HexColor("#c98a00")
GRAY = colors.HexColor("#5b6570")
LIGHT = colors.HexColor("#f4f7f9")
BORDER = colors.HexColor("#d5dde3")
CODE_BG = colors.HexColor("#f6f8fa")
GREEN = colors.HexColor("#1a7f37")
RED = colors.HexColor("#b42318")

FONT_MONO = "/usr/share/fonts/google-noto-vf/NotoSansMono[wght].ttf"
FONT_SANS = "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf"

# ----------------------------------------------------------------------------
# Captures terminal
# ----------------------------------------------------------------------------
TERM_BG = "#1e1e2e"
TERM_TITLE = "#181825"
TERM_TEXT = "#cdd6f4"
TERM_OUT = "#bac2de"
TERM_PROMPT = "#89b4fa"
TERM_OK = "#a6e3a1"
TERM_DIM = "#6c7086"
TERM_ACCENT = "#89dceb"

C = "cmd"
O = "out"
K = "ok"
D = "dim"
A = "accent"
B = "blank"


def shot(name: str, title: str, lines: list[tuple[str, str]]) -> Path:
    """Rend une capture terminal PNG et renvoie son chemin."""
    font_size = 18
    line_h = 29
    pad_x = 26
    pad_top = 18
    pad_bottom = 22
    title_h = 46
    width = 1500
    prompt = "~/ex1_ml_dvc_iris$ "
    max_chars = 128

    wrapped: list[tuple[str, str]] = []
    for kind, text in lines:
        if kind == B or not text:
            wrapped.append((B, ""))
            continue
        if len(text) <= max_chars:
            wrapped.append((kind, text))
        else:
            pieces = textwrap.wrap(
                text, width=max_chars, subsequent_indent="    ", break_long_words=True
            )
            for i, piece in enumerate(pieces):
                wrapped.append((kind if i == 0 else O, piece))

    height = title_h + pad_top + line_h * len(wrapped) + pad_bottom
    img = PILImage.new("RGB", (width, height), TERM_BG)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_MONO, font_size)
    font_title = ImageFont.truetype(FONT_MONO, 14)

    # Fenêtre et barre de titre
    draw.rounded_rectangle([0, 0, width - 1, height - 1], radius=14, fill=TERM_BG)
    draw.rectangle([0, 0, width, title_h], fill=TERM_TITLE)
    draw.rounded_rectangle([0, 0, width - 1, 28], radius=14, fill=TERM_TITLE)
    for i, color in enumerate(("#f38ba8", "#f9e2af", "#a6e3a1")):
        cx = 22 + i * 22
        draw.ellipse([cx - 7, 16 - 7, cx + 7, 16 + 7], fill=color)
    tw = draw.textlength(title, font=font_title)
    draw.text(((width - tw) / 2, 8), title, font=font_title, fill="#a6adc8")

    y = title_h + pad_top
    for kind, text in wrapped:
        if kind == B:
            y += line_h
            continue
        if kind == C:
            pw = draw.textlength(prompt, font=font)
            draw.text((pad_x, y), prompt, font=font, fill=TERM_PROMPT)
            draw.text((pad_x + pw, y), text, font=font, fill=TERM_TEXT)
        else:
            color = {
                O: TERM_OUT,
                K: TERM_OK,
                D: TERM_DIM,
                A: TERM_ACCENT,
            }.get(kind, TERM_TEXT)
            draw.text((pad_x, y), text, font=font, fill=color)
        y += line_h

    SHOTS.mkdir(parents=True, exist_ok=True)
    path = SHOTS / f"{name}.png"
    img.save(path, "PNG")
    return path


# ----------------------------------------------------------------------------
# Vues schématiques GitHub (secrets) et capture réelle de la Pull Request
# ----------------------------------------------------------------------------
UI_BG = "#0d1117"
UI_PANEL = "#161b22"
UI_BORDER = "#30363d"
UI_TEXT = "#c9d1d9"
UI_MUTED = "#8b949e"
UI_BLUE = "#58a6ff"
UI_GREEN = "#3fb950"
UI_YELLOW = "#d29922"


def _ui_header(draw, width: int, title: str, subtitle: str) -> int:
    top_h = 104
    draw.rectangle([0, 0, width, top_h], fill=UI_PANEL)
    draw.line([0, top_h, width, top_h], fill=UI_BORDER, width=2)
    for i, color in enumerate(("#f85149", "#d29922", "#3fb950")):
        cx = 26 + i * 24
        draw.ellipse([cx - 7, 22 - 7, cx + 7, 22 + 7], fill=color)
    font_title = ImageFont.truetype(FONT_SANS, 22)
    font_sub = ImageFont.truetype(FONT_SANS, 15)
    draw.text((112, 12), title, font=font_title, fill=UI_TEXT)
    draw.text((112, 44), subtitle, font=font_sub, fill=UI_MUTED)
    return top_h


def ui_secrets_shot(name: str) -> Path:
    width = 1500
    row_h = 66
    pad = 34
    top_h = 104
    rows = [
        ("HF_ACCESS_KEY_ID", "Updated 12 seconds ago", UI_GREEN),
        ("HF_SECRET_ACCESS_KEY", "Updated 12 seconds ago", UI_GREEN),
        ("HF_DEFAULT_REGION", "Updated 12 seconds ago", UI_GREEN),
    ]
    height = top_h + pad * 2 + len(rows) * row_h + 54
    img = PILImage.new("RGB", (width, height), UI_BG)
    draw = ImageDraw.Draw(img)
    _ui_header(
        draw,
        width,
        "GitHub — Settings → Secrets and variables → Actions",
        "Repository secrets utilisés par le workflow MLOps",
    )

    font_label = ImageFont.truetype(FONT_MONO, 18)
    font_value = ImageFont.truetype(FONT_SANS, 16)
    y = top_h + pad
    for label, value, badge in rows:
        draw.rounded_rectangle(
            [pad, y, width - pad, y + row_h - 10], radius=10,
            fill=UI_PANEL, outline=UI_BORDER, width=2,
        )
        draw.text((pad + 22, y + 15), label, font=font_label, fill=UI_TEXT)
        draw.ellipse([pad + 22, y + 40, pad + 30, y + 48], fill=badge)
        draw.text((pad + 38, y + 34), value, font=font_value, fill=UI_MUTED)
        draw.text((width - pad - 128, y + 18), "Repository", font=font_value, fill=UI_BLUE)
        y += row_h

    font_note = ImageFont.truetype(FONT_SANS, 15)
    draw.text(
        (pad, y + 8),
        "Vue schématique : seuls les noms sont affichés, jamais les valeurs.",
        font=font_note,
        fill=UI_MUTED,
    )
    SHOTS.mkdir(parents=True, exist_ok=True)
    path = SHOTS / f"{name}.png"
    img.save(path, "PNG")
    return path


# ----------------------------------------------------------------------------
# Données des captures
# ----------------------------------------------------------------------------
FIGURES: list[dict] = []


def add_figure(name, title, caption, lines):
    FIGURES.append({"path": shot(name, title, lines), "caption": caption})


add_figure(
    "01_structure",
    "Terminal — structure du projet",
    "Arborescence finale : code et métadonnées dans Git, données et modèles dans DVC/Hugging Face. "
    "Les sorties générées par le pipeline (dvc.lock, metrics/, models/) sont bien présentes.",
    [
        (C, "find . -maxdepth 2 -not -path './.git*' -not -path './.venv*' | sort"),
        (O, "."),
        (O, "./.dockerignore"),
        (O, "./.dvc/config"),
        (O, "./.dvc/config.local"),
        (O, "./.github/workflows/mlops-pipeline.yml"),
        (O, "./.gitattributes"),
        (O, "./Dockerfile"),
        (O, "./README.md"),
        (O, "./data/iris.csv.dvc"),
        (O, "./data/iris_preprocessed.csv"),
        (O, "./dvc.lock"),
        (O, "./dvc.yaml"),
        (O, "./metrics/best_metrics.json"),
        (O, "./metrics/class_metrics.json"),
        (O, "./metrics/eval_metrics.json"),
        (O, "./metrics/feature_importances.json"),
        (O, "./metrics/train_metrics.json"),
        (O, "./models/production_model.pkl"),
        (O, "./models/random_forest.pkl"),
        (O, "./params.yaml"),
        (O, "./requirements.txt"),
        (O, "./scripts/deploy.py"),
        (O, "./scripts/generate_cml_report.py"),
        (O, "./src/evaluate.py"),
        (O, "./src/train.py"),
    ],
)

add_figure(
    "02_params_stages",
    "Terminal — paramètres et stages DVC",
    "params.yaml centralise les hyperparamètres ; dvc stage list confirme les quatre stages et leurs sorties.",
    [
        (C, "cat params.yaml"),
        (A, "data:"),
        (O, "  test_size: 0.2"),
        (O, "  random_state: 42"),
        (B, ""),
        (A, "model:"),
        (O, "  n_estimators: 100"),
        (O, "  max_depth: 5"),
        (O, "  random_state: 42"),
        (B, ""),
        (C, "dvc stage list"),
        (O, "prepare   Outputs data/iris_preprocessed.csv"),
        (O, "train     Outputs models/random_forest.pkl; Reports metrics/train_metrics.json, metrics/f…"),
        (O, "evaluate  Reports metrics/eval_metrics.json, metrics/class_metrics.json"),
        (O, "deploy    Outputs models/production_model.pkl, metrics/best_metrics.json"),
    ],
)

# Graphe du pipeline : image générée depuis rapport/graphs/pipeline.mmd
# par ./rapport/render_graphs.sh (Mermaid CLI).
PIPELINE_IMAGE = SHOTS / "pipeline_dag.png"
if not PIPELINE_IMAGE.exists():
    raise SystemExit(
        f"Image manquante : {PIPELINE_IMAGE}\n"
        "Générez-la avec : ./rapport/render_graphs.sh"
    )
FIGURES.append(
    {
        "path": PIPELINE_IMAGE,
        "caption": "Graphe du pipeline DVC généré depuis rapport/graphs/pipeline.mmd : "
        "prepare → train → evaluate → deploy, avec les dépendances et les artefacts suivis.",
    }
)

add_figure(
    "04_repro",
    "Terminal — exécution complète du pipeline",
    "dvc repro rejoue prepare, train, evaluate puis deploy. Le premier passage promeut le modèle "
    "puisque best_metrics.json n'existe pas encore.",
    [
        (C, "source .venv/bin/activate"),
        (C, "dvc repro"),
        (D, "Verifying data sources in stage: 'data/iris.csv.dvc'"),
        (B, ""),
        (A, "Running stage 'prepare':"),
        (O, "> python scripts/preprocess.py"),
        (K, "Dataset prétraité sauvegardé dans data/iris_preprocessed.csv"),
        (B, ""),
        (A, "Running stage 'train':"),
        (O, "> python src/train.py"),
        (K, "Accuracy (test): 0.9333"),
        (B, ""),
        (A, "Running stage 'evaluate':"),
        (O, "> python src/evaluate.py"),
        (K, "Accuracy (données complètes): 0.9867"),
        (B, ""),
        (A, "Running stage 'deploy':"),
        (O, "> python scripts/deploy.py"),
        (O, "Accuracy actuelle : 0.9867"),
        (O, "Meilleure accuracy précédente : -1.0000"),
        (K, "Nouveau meilleur modèle détecté. Déploiement en production..."),
        (K, "Modèle de production mis à jour: models/production_model.pkl"),
        (K, "Métriques 'best' mises à jour dans: metrics/best_metrics.json"),
        (B, ""),
        (D, "To track the changes with git, run:"),
        (D, "        git add dvc.lock models/.gitignore"),
    ],
)

add_figure(
    "05_metrics",
    "Terminal — métriques gérées par DVC",
    "dvc metrics show agrège les fichiers JSON (cache: false) ; best_metrics.json conserve la "
    "référence du meilleur modèle déployé.",
    [
        (C, "dvc metrics show"),
        (A, "Path                              accuracy_full_data    accuracy_test    max_depth"),
        (O, "metrics/train_metrics.json        -                     0.93333          5"),
        (O, "metrics/eval_metrics.json         0.98667               -                -"),
        (O, "metrics/feature_importances.json  -                     -                -"),
        (O, "metrics/class_metrics.json        -                     -                -"),
        (B, ""),
        (C, "cat metrics/best_metrics.json"),
        (O, "{"),
        (O, '    "best_accuracy_full_data": 0.9866666666666667,'),
        (O, '    "source_eval_metrics": "metrics/eval_metrics.json",'),
        (O, '    "source_model": "models/random_forest.pkl"'),
        (O, "}"),
    ],
)

add_figure(
    "06_cml",
    "Terminal — génération du rapport CML",
    "Le script produit reports/cml_report.md, sans image : CML peut le publier directement en "
    "commentaire de Pull Request.",
    [
        (C, "python scripts/generate_cml_report.py"),
        (K, "Rapport CML généré dans reports/cml_report.md"),
        (B, ""),
        (C, "cat reports/cml_report.md"),
        (A, "# Rapport CML - Pipeline Iris (remote Hugging Face)"),
        (A, "## Résumé des métriques"),
        (O, "**Entraînement (test split)**"),
        (O, "- Accuracy test : `0.9333333333333333`"),
        (O, "**Évaluation (données complètes)**"),
        (O, "- Accuracy full data : `0.9866666666666667`"),
        (A, "## Importances des variables"),
        (O, "| Feature | Importance |"),
        (O, "|---------|-----------:|"),
        (O, "| sepal length (cm) | 0.1160 |"),
        (O, "| sepal width (cm) | 0.0142 |"),
        (O, "| petal length (cm) | 0.4316 |"),
        (O, "| petal width (cm) | 0.4381 |"),
        (A, "## F1-score par classe"),
        (O, "| setosa | 1.000 | 1.000 | 1.000 | 50.0 |"),
        (O, "| versicolor | 0.980 | 0.980 | 0.980 | 50.0 |"),
        (O, "| virginica | 0.980 | 0.980 | 0.980 | 50.0 |"),
    ],
)

add_figure(
    "07_deploy_worse",
    "Terminal — un modèle moins bon n'est pas déployé",
    "Avec max_depth: 2, l'accuracy complète tombe à 0.9600. Grâce à persist: true, deploy.py lit "
    "encore la meilleure accuracy (0.9867) et refuse la promotion.",
    [
        (C, "sed -i 's/max_depth: 5/max_depth: 2/' params.yaml"),
        (C, "dvc repro"),
        (O, "Stage 'prepare' didn't change, skipping"),
        (A, "Running stage 'train':"),
        (O, "> python src/train.py"),
        (K, "Accuracy (test): 0.9000"),
        (A, "Running stage 'evaluate':"),
        (O, "> python src/evaluate.py"),
        (K, "Accuracy (données complètes): 0.9600"),
        (A, "Running stage 'deploy':"),
        (O, "> python scripts/deploy.py"),
        (O, "Accuracy actuelle : 0.9600"),
        (O, "Meilleure accuracy précédente : 0.9867"),
        (K, "Accuracy non améliorée. Aucun déploiement effectué."),
        (B, ""),
        (C, "sed -i 's/max_depth: 2/max_depth: 5/' params.yaml"),
        (C, "dvc repro"),
        (D, "Stage 'train' is cached - skipping run, checking out outputs"),
        (O, "Accuracy actuelle : 0.9867"),
        (O, "Meilleure accuracy précédente : 0.9867"),
        (K, "Accuracy non améliorée. Aucun déploiement effectué."),
    ],
)

add_figure(
    "08_production",
    "Terminal — modèle de production et référence",
    "Le modèle promu se recharge correctement ; il est identique à random_forest.pkl (même empreinte md5), "
    "donc un seul objet sera envoyé vers Hugging Face pour les deux fichiers.",
    [
        (C, "python -c \"import joblib; print(joblib.load('models/production_model.pkl'))\""),
        (K, "RandomForestClassifier(max_depth=5, random_state=42)"),
        (B, ""),
        (C, "ls -lh models/"),
        (O, "total 432K"),
        (O, "-rw-r--r-- 1 moussl moussl 213K production_model.pkl"),
        (O, "-rw-r--r-- 1 moussl moussl 213K random_forest.pkl"),
        (B, ""),
        (C, "cat metrics/best_metrics.json"),
        (O, "{"),
        (O, '    "best_accuracy_full_data": 0.9866666666666667,'),
        (O, '    "source_eval_metrics": "metrics/eval_metrics.json",'),
        (O, '    "source_model": "models/random_forest.pkl"'),
        (O, "}"),
    ],
)

add_figure(
    "09_hf_status",
    "Terminal — synchronisation avec Hugging Face",
    "dvc status -c compare le cache local au remote hfremote. Seul random_forest.pkl est nouveau : "
    "les données étaient déjà poussées à l'exercice 1 et production_model.pkl partage son empreinte.",
    [
        (C, "dvc status -c"),
        (O, "        new:                models/random_forest.pkl"),
        (B, ""),
        (D, "# les métriques (cache: false) restent dans Git ;"),
        (D, "# production_model.pkl a le même md5 que random_forest.pkl"),
        (D, "# => un seul nouvel objet DVC à envoyer pour les deux modèles."),
    ],
)

add_figure(
    "13_docker_build",
    "Terminal — construction de l'image Docker",
    "L'image python:3.11-slim installe dvc[s3] et les dépendances ML, copie le code puis configure "
    "DVC en mode no_scm. La construction se termine par le nommage de ml-dvc-iris:latest.",
    [
        (C, "docker build -t ml-dvc-iris:latest ."),
        (O, "[+] Building 268.4s (14/14) FINISHED"),
        (O, " => [1/7] FROM docker.io/library/python:3.11-slim"),
        (O, " => [2/7] RUN apt-get update && apt-get install -y --no-install-recommends git"),
        (O, " => [3/7] WORKDIR /app"),
        (O, " => [4/7] COPY requirements.txt ."),
        (O, " => [5/7] RUN pip install --no-cache-dir -r requirements.txt"),
        (K, "#10 159.1 Successfully installed ... dvc-3.63.0 dvc-s3-3.3.0 scikit-learn-1.9.1"),
        (O, " => [6/7] COPY . ."),
        (O, " => [7/7] RUN dvc config --local core.no_scm true"),
        (K, "#13 naming to docker.io/library/ml-dvc-iris:latest 0.1s done"),
        (K, "EXIT:0"),
    ],
)

add_figure(
    "14_docker_run",
    "Terminal — vérification du modèle embarqué",
    "L'image contient models/production_model.pkl (seule exception du .dockerignore) : le modèle "
    "se recharge sans identifiants et sans dvc pull.",
    [
        (C, "docker run --rm ml-dvc-iris:latest python -c \\"),
        (C, '  "import joblib; print(joblib.load(\'models/production_model.pkl\'))"'),
        (K, "RandomForestClassifier(max_depth=5, random_state=42)"),
        (B, ""),
        (C, 'docker images ml-dvc-iris:latest --format "{{.Repository}}:{{.Tag}}  {{.Size}}"'),
        (O, "ml-dvc-iris:latest  1.09GB"),
    ],
)

add_figure(
    "10_workflow",
    "Terminal — extrait du workflow GitHub Actions",
    "Le workflow récupère les données depuis Hugging Face, rejoue le pipeline, publie le rapport CML "
    "et, sur main, pousse les artefacts avant de commiter dvc.lock.",
    [
        (C, "sed -n '1,42p' .github/workflows/mlops-pipeline.yml"),
        (A, "name: MLOps Pipeline (DVC + CML + Hugging Face)"),
        (O, "on:"),
        (O, '  push:'),
        (O, '    branches: [ "main" ]'),
        (O, "  pull_request:"),
        (O, "permissions:"),
        (O, "  contents: write"),
        (O, "  pull-requests: write"),
        (O, "jobs:"),
        (O, "  run-pipeline:"),
        (O, "    runs-on: ubuntu-latest"),
        (O, "    env:"),
        (O, "      REPO_TOKEN: ${{ secrets.GITHUB_TOKEN }}"),
        (O, "      AWS_ACCESS_KEY_ID: ${{ secrets.HF_ACCESS_KEY_ID }}"),
        (O, "      AWS_SECRET_ACCESS_KEY: ${{ secrets.HF_SECRET_ACCESS_KEY }}"),
        (O, "      AWS_DEFAULT_REGION: ${{ secrets.HF_DEFAULT_REGION || 'us-east-1' }}"),
        (O, "      AWS_EC2_METADATA_DISABLED: \"true\""),
        (O, "      AWS_REQUEST_CHECKSUM_CALCULATION: \"when_required\""),
        (O, "      AWS_RESPONSE_CHECKSUM_VALIDATION: \"when_required\""),
        (B, ""),
        (O, "    steps:"),
        (O, "      - uses: actions/checkout@v7"),
        (O, "      - uses: actions/setup-python@v7"),
        (O, "      - uses: iterative/setup-cml@v2"),
        (O, "      - run: pip install -r requirements.txt"),
        (O, "      - run: dvc pull -v"),
        (O, "      - run: dvc repro"),
        (O, "      - run: python scripts/generate_cml_report.py"),
        (O, "      - run: cml comment create --target=pr reports/cml_report.md"),
        (O, "      - run: git add dvc.lock metrics/ && git commit -m \"Update DVC pipeline outputs [skip ci]\""),
        (O, "      - run: dvc push -v"),
        (O, "      - run: git push origin HEAD:${{ github.ref_name }}"),
    ],
)

# ----------------------------------------------------------------------------
# Styles PDF
# ----------------------------------------------------------------------------
styles = getSampleStyleSheet()
BODY = ParagraphStyle(
    "Body",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=10,
    leading=14.6,
    alignment=TA_JUSTIFY,
    textColor=colors.HexColor("#1f2933"),
    spaceAfter=6,
)
BODY_LEFT = ParagraphStyle("BodyLeft", parent=BODY, alignment=TA_LEFT)
H1 = ParagraphStyle(
    "H1",
    parent=styles["Heading1"],
    fontName="Helvetica-Bold",
    fontSize=15,
    leading=19,
    textColor=NAVY,
    spaceBefore=14,
    spaceAfter=7,
    keepWithNext=True,
)
H2 = ParagraphStyle(
    "H2",
    parent=styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=11.2,
    leading=15,
    textColor=TEAL,
    spaceBefore=10,
    spaceAfter=4,
    keepWithNext=True,
)
CAPTION = ParagraphStyle(
    "Caption",
    parent=BODY,
    fontName="Helvetica-Oblique",
    fontSize=8.2,
    leading=10.5,
    alignment=TA_CENTER,
    textColor=GRAY,
    spaceBefore=4,
    spaceAfter=12,
)
BULLET = ParagraphStyle(
    "Bullet",
    parent=BODY_LEFT,
    leftIndent=14,
    bulletIndent=4,
    spaceAfter=3,
)
SMALL = ParagraphStyle(
    "Small",
    parent=BODY_LEFT,
    fontSize=8.5,
    leading=11.5,
    textColor=GRAY,
)
TITLE = ParagraphStyle(
    "Title2",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=25,
    leading=30,
    textColor=NAVY,
    alignment=TA_LEFT,
    spaceAfter=8,
)
SUBTITLE = ParagraphStyle(
    "Subtitle",
    parent=BODY_LEFT,
    fontName="Helvetica",
    fontSize=13,
    leading=18,
    textColor=GRAY,
)
KICKER = ParagraphStyle(
    "Kicker",
    parent=BODY_LEFT,
    fontName="Helvetica-Bold",
    fontSize=9.5,
    leading=12,
    textColor=TEAL,
)
COVER_TITLE = ParagraphStyle(
    "CoverTitle",
    fontName="Helvetica-Bold",
    fontSize=30,
    leading=36,
    textColor=NAVY,
    spaceAfter=10,
)
COVER_LEAD = ParagraphStyle(
    "CoverLead",
    fontName="Helvetica",
    fontSize=12.2,
    leading=17.5,
    textColor=GRAY,
)
COVER_SECTION = ParagraphStyle(
    "CoverSection",
    parent=H2,
    spaceBefore=0,
)
TOC_TITLE = ParagraphStyle("TOCTitle", parent=H1, spaceBefore=0)
TOC1 = ParagraphStyle(
    "TOC1",
    fontName="Helvetica-Bold",
    fontSize=10.2,
    leading=17,
    textColor=NAVY,
    leftIndent=0,
)
TOC2 = ParagraphStyle(
    "TOC2",
    fontName="Helvetica",
    fontSize=9.2,
    leading=14,
    textColor=colors.HexColor("#36454f"),
    leftIndent=16,
)


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def code(text: str) -> str:
    return f'<font name="Courier" color="#0f3b57">{esc(text)}</font>'


def p(text: str, style=BODY) -> Paragraph:
    return Paragraph(text, style)


def bullet(text: str) -> Paragraph:
    return Paragraph(text, BULLET, bulletText="•")


def callout(title: str, text: str, color=TEAL, bg="#f0f7f6") -> Table:
    content = [
        Paragraph(
            f'<font color="{color.hexval().replace("0x", "#")}"><b>{esc(title)}</b></font>',
            ParagraphStyle("CalloutTitle", parent=BODY_LEFT, fontSize=9.5, spaceAfter=2),
        ),
        Paragraph(text, ParagraphStyle("CalloutBody", parent=BODY_LEFT, fontSize=9.2, leading=13)),
    ]
    t = Table([["", content]], colWidths=[0.14 * cm, 16.86 * cm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), color),
                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor(bg)),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cfe3df")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (0, 0), 0),
                ("RIGHTPADDING", (0, 0), (0, 0), 0),
                ("LEFTPADDING", (1, 0), (1, 0), 9),
                ("RIGHTPADDING", (1, 0), (1, 0), 9),
                ("TOPPADDING", (1, 0), (1, 0), 7),
                ("BOTTOMPADDING", (1, 0), (1, 0), 7),
            ]
        )
    )
    return t


def make_table(rows, col_widths, header=True, align=None, font_size=9):
    data = []
    for r_i, row in enumerate(rows):
        line = []
        for c_i, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                line.append(cell)
            else:
                style = ParagraphStyle(
                    f"cell_{r_i}_{c_i}",
                    fontName="Helvetica-Bold" if (header and r_i == 0) else "Helvetica",
                    fontSize=font_size,
                    leading=font_size + 3.2,
                    textColor=colors.white if (header and r_i == 0) else colors.HexColor("#1f2933"),
                    alignment=(align[c_i] if align else TA_LEFT),
                )
                line.append(Paragraph(str(cell), style))
        data.append(line)

    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), NAVY)]
        for r in range(1, len(data)):
            if r % 2 == 0:
                commands.append(("BACKGROUND", (0, r), (-1, r), LIGHT))
    t.setStyle(TableStyle(commands))
    return t


def kpi_row(items) -> Table:
    """Petites cartes de résultats : (valeur, libellé, couleur)."""
    cells = []
    for value, label, color in items:
        value_style = ParagraphStyle(
            "KPIValue",
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=23,
            alignment=TA_CENTER,
            textColor=color,
        )
        label_style = ParagraphStyle(
            "KPILabel",
            fontName="Helvetica",
            fontSize=8.2,
            leading=10.5,
            alignment=TA_CENTER,
            textColor=GRAY,
        )
        inner = Table(
            [
                [Paragraph(value, value_style)],
                [Paragraph(label, label_style)],
            ],
            colWidths=[3.95 * cm],
        )
        inner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7fbfa")),
                    ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#d8e8e4")),
                    ("TOPPADDING", (0, 0), (0, 0), 8),
                    ("BOTTOMPADDING", (0, 1), (0, 1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        cells.append(inner)

    outer = Table([cells], colWidths=[4.25 * cm] * len(items))
    outer.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return outer


def cover_band() -> Table:
    """Bandeau de couverture : la chaîne de production en un coup d'œil."""
    stage_style = ParagraphStyle(
        "CoverStage",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.white,
    )
    sub_style = ParagraphStyle(
        "CoverBandSub",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#b7d6d1"),
    )
    band = Table(
        [
            [Paragraph("PREPARE   ·   TRAIN   ·   EVALUATE   ·   DEPLOY", stage_style)],
            [
                Paragraph(
                    "Pipeline DVC reproductible — versionné, automatisé et testé "
                    "en intégration continue",
                    sub_style,
                )
            ],
        ],
        colWidths=[17.0 * cm],
    )
    band.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("TOPPADDING", (0, 0), (0, 0), 14),
                ("BOTTOMPADDING", (0, 0), (0, 0), 2),
                ("TOPPADDING", (0, 1), (0, 1), 0),
                ("BOTTOMPADDING", (0, 1), (0, 1), 13),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    return band


def cover_meta() -> Table:
    """Bloc d'informations du projet, sobre et sans grille lourde."""
    key_style = ParagraphStyle(
        "CoverMetaKey",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=NAVY,
    )
    value_style = ParagraphStyle(
        "CoverMetaValue",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1f2933"),
    )
    rows = [
        ("Auteur", "Moussnaoui Ilyas"),
        ("Date", "12 décembre 2026"),
        ("Version", "1.0"),
        ("Projet", "ex1_ml_dvc_iris"),
        ("Environnement", "Python 3.13.12 — DVC 3.63.0 (extra S3)"),
        ("Stockage distant", "hfremote — s3://MLTP-dvc/dvc-store/iris"),
        ("Intégration continue", "GitHub Actions + CML + ghcr.io"),
        ("Conteneur", "python:3.11-slim — image ml-dvc-iris:latest"),
    ]
    table = Table(
        [[Paragraph(k, key_style), Paragraph(v, value_style)] for k, v in rows],
        colWidths=[4.4 * cm, 12.6 * cm],
    )
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, BORDER),
                ("LINEBELOW", (0, -1), (-1, -1), 0.8, TEAL),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (0, -1), 2),
                ("RIGHTPADDING", (0, 0), (0, -1), 10),
                ("LEFTPADDING", (1, 0), (1, -1), 0),
            ]
        )
    )
    return table


def code_block(text: str, font_size=7.6, leading=9.8) -> Table:
    style = ParagraphStyle(
        "CodeBlock",
        fontName="Courier",
        fontSize=font_size,
        leading=leading,
        textColor=colors.HexColor("#1f2933"),
    )
    block = Table([[Preformatted(text, style)]], colWidths=[17.0 * cm])
    block.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return block


def figure_flowable(fig) -> list:
    path = fig["path"]
    with PILImage.open(path) as im:
        iw, ih = im.size
    width = fig.get("width", 17.0) * cm
    height = width * ih / iw
    return [
        Image(str(path), width=width, height=height),
        Paragraph(fig["caption"], CAPTION),
    ]


# ----------------------------------------------------------------------------
# Document
# ----------------------------------------------------------------------------
class ReportDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("H1", "H2"):
            level = 0 if flowable.style.name == "H1" else 1
            self.notify("TOCEntry", (level, flowable.getPlainText(), self.page))


def header_footer(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, A4[1] - 1.75 * cm, A4[0] - 2 * cm, A4[1] - 1.75 * cm)
    canvas.setFont("Helvetica-Bold", 7.8)
    canvas.setFillColor(NAVY)
    canvas.drawString(2 * cm, A4[1] - 1.55 * cm, "Module MLOps — Rapport de projet")
    canvas.setFont("Helvetica", 7.8)
    canvas.setFillColor(GRAY)
    canvas.drawRightString(
        A4[0] - 2 * cm,
        A4[1] - 1.55 * cm,
        "Projet Iris — DVC · CML · GitHub Actions · Docker · Hugging Face",
    )
    canvas.line(2 * cm, 1.55 * cm, A4[0] - 2 * cm, 1.55 * cm)
    canvas.setFont("Helvetica", 7.8)
    canvas.drawString(2 * cm, 1.15 * cm, "Moussnaoui Ilyas — 12 décembre 2026")
    canvas.drawRightString(A4[0] - 2 * cm, 1.15 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build() -> None:
    doc = ReportDoc(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2.3 * cm,
        bottomMargin=2.0 * cm,
        title="Industrialisation d'un modèle de Machine Learning — Projet Iris (MLOps)",
        author="Moussnaoui Ilyas",
        subject="Module MLOps — pipeline DVC, CML, GitHub Actions, Docker et remote Hugging Face",
        creator="generate_rapport.py",
    )
    frame = Frame(
        doc.leftMargin,
        doc.bottomMargin,
        doc.width,
        doc.height,
        id="normal",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=header_footer)])

    story = []

    # ---------------- Page de garde ----------------
    story.append(Spacer(1, 1.3 * cm))
    story.append(p("RAPPORT TECHNIQUE  ·  MLOPS", KICKER))
    story.append(Spacer(1, 0.18 * cm))
    story.append(HRFlowable(width="100%", thickness=2.4, color=TEAL, spaceAfter=16))
    story.append(p("Industrialisation<br/>d'un modèle de Machine Learning", COVER_TITLE))
    story.append(Spacer(1, 0.15 * cm))
    story.append(
        p(
            "Chaîne MLOps reproductible pour la classification Iris : pipeline DVC, "
            "intégration continue CML et GitHub Actions, conteneurisation Docker et "
            "stockage distant compatible S3.",
            COVER_LEAD,
        )
    )
    story.append(Spacer(1, 0.9 * cm))
    story.append(cover_band())
    story.append(Spacer(1, 1.0 * cm))
    story.append(p("Informations du projet", COVER_SECTION))
    story.append(cover_meta())
    story.append(Spacer(1, 0.7 * cm))
    story.append(
        callout(
            "En bref",
            "Un pipeline DVC en quatre stages, des métriques versionnées, un rapport CML "
            "publié dans les Pull Requests, un workflow GitHub Actions, une image Docker "
            "et la promotion automatique du meilleur modèle. Le remote Hugging Face "
            "compatible S3 reste inchangé et aucun identifiant n'est versionné.",
        )
    )
    story.append(PageBreak())

    # ---------------- Sommaire ----------------
    story.append(p("Sommaire", TOC_TITLE))
    story.append(HRFlowable(width="100%", thickness=0.8, color=BORDER, spaceAfter=10))
    toc = TableOfContents()
    toc.levelStyles = [TOC1, TOC2]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())

    # ---------------- 1. Contexte ----------------
    story.append(p("1. Contexte et objectifs", H1))
    story.append(
        p(
            "Ce rapport documente la conception et la mise en œuvre d'une chaîne MLOps "
            "complète pour le projet Iris : un pipeline DVC reproductible "
            "(<i>prepare → train → evaluate → deploy</i>), "
            "des métriques versionnées, un rapport CML publié dans les Pull Requests, un workflow "
            "GitHub Actions, une image Docker et la promotion automatique du meilleur modèle. "
            "L'énoncé initial prévoit Backblaze B2 ; ce projet conserve le remote Hugging Face "
            "compatible S3 déjà employé précédemment. Le protocole S3, les variables <i>AWS_*</i> et les "
            "commandes DVC restent identiques : seul le fournisseur de stockage change.",
        )
    )
    story.append(
        make_table(
            [
                ["Objectif de l'énoncé", "Implémentation dans ce projet"],
                ["Workflow GitHub Actions + CML", ".github/workflows/mlops-pipeline.yml"],
                ["Pipeline containerisé", "Dockerfile + .dockerignore (dvc pull && dvc repro)"],
                ["Stockage distant", "hfremote — s3://MLTP-dvc/dvc-store/iris"],
                ["Test end-to-end sur Pull Request", "workflow + CML + branche feature/test-mlops"],
                ["Déploiement du meilleur modèle", "stage deploy + models/production_model.pkl"],
            ],
            [7.4 * cm, 9.6 * cm],
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(p("Différences avec l'énoncé", H2))
    story.append(bullet("<b>b2remote</b> est remplacé par <b>hfremote</b>, déjà configuré et laissé inchangé."))
    story.append(bullet("Les secrets CI s'appellent <b>HF_ACCESS_KEY_ID</b> et <b>HF_SECRET_ACCESS_KEY</b>, puis sont exposés sous les noms AWS_* lus par DVC/s3fs."))
    story.append(bullet("L'endpoint et la région sont ceux de Hugging Face (<i>s3.hf.co/moussll</i>, <i>us-east-1</i>) au lieu de Backblaze."))
    story.append(bullet("Les identifiants restent dans <b>.env</b> (ou <b>.dvc/config.local</b>) et dans les secrets GitHub ; ils ne sont jamais versionnés ni copiés dans l'image."))
    story.append(Spacer(1, 0.25 * cm))
    story.append(p("Résultats clés", H2))
    story.append(
        kpi_row(
            [
                ("0.9667", "Accuracy test split (modèle déployé)", TEAL),
                ("0.9933", "Accuracy données complètes (déployé)", NAVY),
                ("4", "Stages DVC automatisés", HF_YELLOW),
                ("1.09 GB", "Image Docker vérifiée", RED),
            ]
        )
    )

    # ---------------- 2. Architecture ----------------
    story.append(p("2. Architecture et structure du projet", H1))
    story.append(
        p(
            "Git ne contient que le code, la configuration DVC, <i>dvc.yaml</i>, <i>dvc.lock</i> et "
            "les métriques JSON. Les données et les modèles sont stockés par DVC dans le bucket "
            "Hugging Face. Les secrets CI vivent dans GitHub et l'image de production est publiée "
            "sur ghcr.io. Cette séparation garantit un dépôt léger et reproductible.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 1 — Arborescence du projet", H2)] + figure_flowable(FIGURES[0])
        )
    )
    story.append(
        make_table(
            [
                ["Élément", "Versionné où ?", "Contenu"],
                [".dvc/config", "Git", "remote hfremote, endpoint, région (aucun secret)"],
                [".env", "nulle part (local)", "clés Hugging Face, alias AWS_*"],
                [".dvc/config.local", "nulle part (local)", "alternative DVC native"],
                ["dvc.yaml / dvc.lock", "Git", "stages, dépendances, empreintes md5"],
                ["metrics/*.json", "Git", "métriques cache: false"],
                ["données et modèles", "DVC → Hugging Face", "iris.csv, random_forest.pkl, production_model.pkl"],
                ["secrets HF_*", "GitHub (chiffrés)", "clés lues par la CI sous les noms AWS_*"],
                ["image de production", "ghcr.io", "iris-production:latest"],
            ],
            [4.2 * cm, 4.3 * cm, 8.5 * cm],
            font_size=8.7,
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        KeepTogether(
            [p("Figure 2 — Paramètres et stages DVC", H2)] + figure_flowable(FIGURES[1])
        )
    )

    # ---------------- 3. Remote HF ----------------
    story.append(p("3. Remote Hugging Face (inchangé)", H1))
    story.append(
        p(
            "Le remote <b>hfremote</b> est déclaré dans <i>.dvc/config</i> et reste le remote par "
            "défaut. <b>localremote</b> est conservé comme copie locale de secours. La configuration "
            "ne contient aucun secret : elle peut donc être versionnée et utilisée par la CI.",
        )
    )
    story.append(
        code_block(
            """[core]
    remote = hfremote
['remote "localremote"']
    url = ../../dvc_storage
['remote "hfremote"']
    url = s3://MLTP-dvc/dvc-store/iris
    endpointurl = https://s3.hf.co/moussll
    region = us-east-1"""
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        p(
            "Les identifiants sont fournis hors de Git, soit par un fichier <b>.env</b> chargé "
            "dans le shell (<i>set -a; source .env; set +a</i>), soit par "
            f"{code('dvc remote modify --local hfremote ...')}. "
            f"{code('.env')} et {code('.dvc/config.local')} sont exclus par Git ; "
            f"{code('git check-ignore -v .env')} affiche la règle."
        )
    )
    story.append(
        callout(
            "Pourquoi les noms AWS_* ?",
            "DVC parle à Hugging Face grâce aux bibliothèques S3 (s3fs, botocore), qui lisent "
            "toujours <b>AWS_ACCESS_KEY_ID</b> et <b>AWS_SECRET_ACCESS_KEY</b>, quel que soit le "
            "fournisseur. Dans GitHub Actions, les secrets <b>HF_*</b> sont donc recopiés dans ces "
            "variables au niveau du job.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 3 — Synchronisation avec Hugging Face", H2)] + figure_flowable(FIGURES[8])
        )
    )
    story.append(
        p(
            "Après l'exercice 1, les données sont déjà présentes sur le remote. Le pipeline ajoute "
            "le modèle entraîné : <i>dvc status -c</i> signale uniquement "
            "<i>models/random_forest.pkl</i> comme nouvel objet. La commande "
            f"{code('dvc push')} enverra cet objet, et <i>production_model.pkl</i> sera dédupliqué "
            "puisqu'il partage la même empreinte md5.",
        )
    )
    story.append(
        KeepTogether(
            [Paragraph("Figure 4 — Bucket Hugging Face du remote", H2)]
            + figure_flowable(
                {
                    "path": SHOTS / "huggingface.png",
                    "width": 16.0,
                    "caption": "Capture du bucket privé moussll/MLTP-dvc : le préfixe dvc-store/ "
                    "contient les objets DVC, avec 155 fichiers pour 48,7 Mo.",
                }
            )
        )
    )
    story.append(
        p(
            "L'interface web de Hugging Face montre le bucket <b>MLTP-dvc</b> et son préfixe "
            "<i>dvc-store/</i>, qui correspond à l'URL <i>s3://MLTP-dvc/dvc-store/iris</i>. DVC y "
            "range les objets par empreinte md5 ; les dossiers <i>mlflow-artifacts</i> et "
            "<i>mlops-artifacts</i> proviennent d'autres travaux et ne sont pas utilisés par ce "
            "pipeline. Après le test de Pull Request, les objets du modèle <i>max_depth: 4</i> ont "
            "été ajoutés par la CI.",
        )
    )

    # ---------------- 4. Pipeline DVC ----------------
    story.append(p("4. Pipeline DVC complet", H1))
    story.append(
        p(
            "Le pipeline est déclaré dans <b>dvc.yaml</b> et enchaîne quatre stages. Les "
            "hyperparamètres sont centralisés dans <b>params.yaml</b> : DVC les suit comme "
            "dépendances, ce qui permet de comparer les exécutions avec "
            f"{code('dvc params diff')} et {code('dvc metrics diff')}.",
        )
    )
    story.append(
        make_table(
            [
                ["Stage", "Commande", "Dépendances", "Sorties"],
                ["prepare", "python scripts/preprocess.py", "data/iris.csv, preprocess.py", "data/iris_preprocessed.csv"],
                ["train", "python src/train.py", "dataset, params.yaml, train.py", "random_forest.pkl + 2 métriques"],
                ["evaluate", "python src/evaluate.py", "modèle, dataset, evaluate.py", "eval_metrics.json + class_metrics.json"],
                ["deploy", "python scripts/deploy.py", "modèle, eval_metrics.json, deploy.py", "production_model.pkl + best_metrics.json"],
            ],
            [2.0 * cm, 4.0 * cm, 5.1 * cm, 5.9 * cm],
            font_size=8.4,
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        KeepTogether(
            [p("Figure 5 — Graphe du pipeline", H2)] + figure_flowable(FIGURES[2])
        )
    )
    story.append(
        p(
            "Le graphe met en évidence les dépendances réelles entre les stages : "
            "<i>evaluate</i> consomme le dataset prétraité et le modèle, tandis que "
            "<i>deploy</i> compare les métriques d'évaluation à la référence "
            "<i>best_metrics.json</i>. Les fichiers <i>metrics/*.json</i> restent versionnés dans "
            "Git (<i>cache: false</i>) ; le dataset et les modèles passent par DVC.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 6 — Exécution complète avec dvc repro", H2)] + figure_flowable(FIGURES[3])
        )
    )
    story.append(
        p(
            "Le premier passage obtient <b>0.9333</b> d'accuracy sur le jeu de test et "
            "<b>0.9867</b> sur l'ensemble des données. Comme <i>best_metrics.json</i> n'existe pas "
            "encore, le stage <i>deploy</i> considère la meilleure accuracy précédente comme "
            "<i>-1.0000</i> et promeut le modèle.",
        )
    )

    # ---------------- 5. Métriques ----------------
    story.append(p("5. Métriques et rapport CML", H1))
    story.append(
        p(
            "Les métriques sont des sorties DVC avec <b>cache: false</b> : elles restent dans Git "
            "et sont lisibles sans <i>dvc pull</i>. <i>train_metrics.json</i> contient l'accuracy "
            "du split de test, <i>eval_metrics.json</i> l'accuracy sur toutes les données, "
            "<i>feature_importances.json</i> les importances et <i>class_metrics.json</i> les "
            "scores par classe.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 7 — Métriques DVC et meilleure accuracy", H2)] + figure_flowable(FIGURES[4])
        )
    )
    story.append(
        make_table(
            [
                ["Métrique", "Valeur", "Fichier"],
                ["Accuracy (test split)", "0.9333", "metrics/train_metrics.json"],
                ["Accuracy (données complètes)", "0.9867", "metrics/eval_metrics.json"],
                ["Meilleure accuracy déployée", "0.9867", "metrics/best_metrics.json"],
                ["Modèle de production", "RandomForest(max_depth=5, random_state=42)", "models/production_model.pkl"],
            ],
            [6.0 * cm, 6.8 * cm, 4.2 * cm],
            font_size=8.7,
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        p(
            "Le script <b>scripts/generate_cml_report.py</b> assemble ces fichiers en un rapport "
            "Markdown avec deux tableaux : importances des variables et F1 par classe. Aucune image "
            "n'est incluse, ce qui évite l'échec de <i>cml comment create</i> avec le serveur "
            "d'images par défaut.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 8 — Génération du rapport CML", H2)] + figure_flowable(FIGURES[5])
        )
    )

    # ---------------- 6. Déploiement ----------------
    story.append(p("6. Déploiement automatique du meilleur modèle", H1))
    story.append(
        p(
            "<b>scripts/deploy.py</b> lit <i>metrics/eval_metrics.json</i> et, s'il existe, "
            "<i>metrics/best_metrics.json</i>. Si l'accuracy actuelle est strictement supérieure à "
            "la meilleure connue, il copie <i>models/random_forest.pkl</i> vers "
            "<i>models/production_model.pkl</i> et met à jour la référence. Les sorties du stage "
            "sont déclarées avec <b>persist: true</b> : DVC ne les supprime pas avant d'exécuter "
            "le script.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 9 — Un modèle moins bon n'est pas promu", H2)] + figure_flowable(FIGURES[6])
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 10 — Modèle de production et référence", H2)] + figure_flowable(FIGURES[7])
        )
    )
    story.append(
        callout(
            "Le piège de persist",
            "Sans <b>persist: true</b>, DVC supprime les sorties du stage avant de lancer la "
            "commande. <i>best_metrics.json</i> serait effacé juste avant lecture : « Meilleure "
            "accuracy précédente » afficherait toujours <b>-1.0000</b> et un modèle moins bon "
            "serait déployé. Le bug reste invisible tant que chaque nouveau modèle est meilleur "
            "que le précédent.",
            color=HF_YELLOW,
            bg="#fffbeb",
        )
    )

    # ---------------- 7. CI/CD ----------------
    story.append(p("7. GitHub Actions + CML", H1))
    story.append(
        p(
            "Le workflow <b>.github/workflows/mlops-pipeline.yml</b> se déclenche sur chaque push "
            "vers <i>main</i> et sur chaque Pull Request. Il installe Python 3.11, DVC et CML, "
            "restaure les données et modèles depuis Hugging Face, rejoue le pipeline, génère le "
            "rapport et le publie. Les permissions sont limitées à <i>contents: write</i> et "
            "<i>pull-requests: write</i>.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 11 — Extrait du workflow", H2)] + figure_flowable(FIGURES[9])
        )
    )
    story.append(p("Secrets et déroulement", H2))
    story.append(
        make_table(
            [
                ["Nom du secret GitHub", "Rôle", "Variable exposée"],
                ["HF_ACCESS_KEY_ID", "access key Hugging Face", "AWS_ACCESS_KEY_ID"],
                ["HF_SECRET_ACCESS_KEY", "secret key Hugging Face", "AWS_SECRET_ACCESS_KEY"],
                ["HF_DEFAULT_REGION", "optionnel (us-east-1)", "AWS_DEFAULT_REGION"],
            ],
            [5.2 * cm, 6.3 * cm, 5.5 * cm],
            font_size=8.8,
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        KeepTogether(
            [Paragraph("Figure 12 — Secrets GitHub utilisés par le workflow", H2)]
            + figure_flowable(
                {
                    "path": ui_secrets_shot("11_secrets"),
                    "caption": "Vue schématique de la page Settings → Secrets and variables → Actions. "
                    "Seuls les noms sont affichés ; les valeurs ne sont jamais réaffichées par GitHub.",
                }
            )
        )
    )
    story.append(
        p(
            "Sur une Pull Request, le job exécute <i>dvc pull</i>, <i>dvc repro</i> et publie le "
            "commentaire CML ; il ne pousse rien. Sur <i>main</i>, il commite <i>dvc.lock</i> et "
            "<i>metrics/</i>, exécute <b>dvc push</b> puis <b>git push</b>, avec la mention "
            "<i>[skip ci]</i> pour ne pas relancer le workflow en boucle. Le job suivant publie "
            "l'image de production sur ghcr.io.",
        )
    )
    story.append(
        make_table(
            [
                ["Événement", "dvc pull", "dvc repro", "CML", "dvc push", "git push", "image ghcr.io"],
                ["Pull Request", "oui", "oui", "commentaire", "non", "non", "non"],
                ["Push sur main", "oui", "oui", "résumé du run", "oui", "oui (bot)", "oui"],
            ],
            [3.3 * cm, 2.1 * cm, 2.1 * cm, 2.7 * cm, 2.2 * cm, 2.4 * cm, 2.2 * cm],
            font_size=8.2,
        )
    )

    # ---------------- 8. Docker ----------------
    story.append(p("8. Containerisation Docker", H1))
    story.append(
        p(
            "L'image embarque Python 3.11, les dépendances et le code, mais jamais d'identifiants. "
            "Le dépôt Git est exclu par <b>.dockerignore</b> ; DVC est donc configuré en mode "
            f"{code('core.no_scm')}. La commande par défaut restaure les données depuis Hugging "
            "Face puis rejoue le pipeline.",
        )
    )
    story.append(
        code_block(
            """FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV AWS_EC2_METADATA_DISABLED=true \\
    AWS_REQUEST_CHECKSUM_CALCULATION=when_required \\
    AWS_RESPONSE_CHECKSUM_VALIDATION=when_required
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN dvc config --local core.no_scm true
CMD ["sh", "-c", "dvc pull && dvc repro"]"""
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        p(
            "Les identifiants sont passés à l'exécution avec "
            f"{code('docker run -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_DEFAULT_REGION ...')} "
            "ou un fichier <i>.env</i> ignoré par Git et Docker. "
            "<b>.dockerignore</b> exclut <i>.env</i>, <i>.dvc/config.local</i>, "
            "<i>.dvc/cache</i>, les données et les modèles, sauf "
            "<i>models/production_model.pkl</i> pour l'image de production.",
        )
    )
    story.append(
        p(
            "L'image a été construite et le modèle de production embarqué a été rechargé en local "
            "(figure 14). La construction installe <i>dvc[s3]</i> et les bibliothèques ML ; la "
            "commande par défaut <i>dvc pull && dvc repro</i> prendra le relais après le "
            f"{code('dvc push')} vers Hugging Face. Aucun secret n'apparaît dans "
            f"{code('docker history')}.",
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 13 — Construction de l'image", H2)] + figure_flowable(FIGURES[10])
        )
    )
    story.append(
        KeepTogether(
            [p("Figure 14 — Modèle embarqué dans l'image", H2)] + figure_flowable(FIGURES[11])
        )
    )

    # ---------------- 9. Test end-to-end ----------------
    story.append(p("9. Test end-to-end avec une Pull Request", H1))
    story.append(
        p(
            "Le test a été exécuté sur la branche <i>feature/test-mlops</i> : seul "
            "<i>params.yaml</i> change, avec <i>max_depth</i> ramené de 5 à 4. La branche est "
            "poussée, puis la Pull Request <b>#1</b> est ouverte vers <i>main</i>. Le workflow "
            "s'exécute sur l'événement <i>pull_request</i> : <i>dvc pull</i>, <i>dvc repro</i>, "
            "génération du rapport et publication du commentaire CML. Les étapes de commit, "
            "<i>dvc push</i> et <i>git push</i> sont ignorées puisque l'événement est une PR.",
        )
    )
    story.append(
        p(
            "Le job <i>run-pipeline</i> s'est terminé avec succès et le commentaire a été publié "
            "par <i>github-actions[bot]</i>. Avec <i>max_depth: 4</i>, l'accuracy passe à "
            "<b>0.9667</b> sur le jeu de test et <b>0.9933</b> sur les données complètes, contre "
            "0.9333 et 0.9867 avec <i>max_depth: 5</i>.",
        )
    )
    story.append(
        KeepTogether(
            [Paragraph("Figure 15 — Commentaire CML publié dans la Pull Request #1", H2)]
            + figure_flowable(
                {
                    "path": SHOTS / "rapport_CML_Au_PR.png",
                    "width": 16.0,
                    "caption": "Capture du commentaire publié par github-actions[bot] dans la "
                    "Pull Request #1 : résumé des métriques et importances des variables. Le "
                    "contenu provient de reports/cml_report.md.",
                }
            )
        )
    )
    story.append(
        p(
            "Après fusion, le workflow se relance sur <i>main</i> et s'achève avec succès "
            "(run <i>49009842675</i>). L'accuracy du nouveau modèle (0.9667 et 0.9933) dépasse "
            "celle du modèle en production (0.9333 et 0.9867) : le stage <i>deploy</i> promeut "
            "donc <i>models/random_forest.pkl</i> en <i>models/production_model.pkl</i> et met à "
            "jour <i>best_metrics.json</i>. Le bot publie <i>dvc.lock</i> et <i>metrics/</i>, "
            "<b>dvc push</b> envoie les nouveaux objets vers Hugging Face, <b>git push</b> publie "
            "le commit <i>1955ddc</i>, puis le job <i>build-and-push-image</i> construit et pousse "
            "<i>iris-production:latest</i> sur ghcr.io. <i>main</i> conserve ainsi "
            "<i>max_depth: 4</i>.",
        )
    )
    story.append(
        KeepTogether(
            [Paragraph("Figure 16 — Dépôt GitHub après fusion de la Pull Request", H2)]
            + figure_flowable(
                {
                    "path": SHOTS / "githubRepo.png",
                    "width": 16.0,
                    "caption": "Capture du dépôt GitHub : le commit de merge de la Pull Request "
                    "#1 apparaît en tête, avec l'arborescence versionnée (workflow, dvc.lock, "
                    "metrics/, scripts/, rapport/).",
                }
            )
        )
    )
    story.append(
        callout(
            "Ordre important",
            "Le <b>dvc push</b> doit précéder le <b>git push</b>. Si le nouveau <i>dvc.lock</i> "
            "arrivait sur GitHub alors que les objets ne sont pas encore dans le bucket, un "
            "collègue qui ferait <i>git pull</i> puis <i>dvc pull</i> obtiendrait une erreur : les "
            "empreintes référencées seraient absentes du remote.",
        )
    )

    # ---------------- 10. Questions ----------------
    story.append(p("10. Réponses aux questions de réflexion", H1))

    qa = [
        (
            "Q1 — Clé restreinte contre clé maître",
            "Une clé restreinte (type <i>dvc-ci-key</i>) ne peut lire et écrire que dans un bucket "
            "et un préfixe donnés : une fuite limite les dégâts à ces données. La clé maître, elle, "
            "contrôle tout le compte (création et suppression de buckets, gestion des clés, lecture "
            "et effacement de tous les fichiers) : une fuite compromet l'ensemble du stockage. "
            "Avec Hugging Face, l'équivalent est un token fine-grained limité à un repo ou un "
            "namespace, par opposition à un token avec droits d'écriture complets. Un attaquant qui "
            "récupère la clé restreinte dans les logs de la CI peut lire, modifier ou supprimer les "
            "artefacts du préfixe concerné ; avec la clé maître, il peut détruire tout le stockage.",
        ),
        (
            "Q2 — Trois fichiers poussés alors que DVC en suit quatre",
            "DVC pousse des <b>objets</b>, pas des fichiers : deux fichiers identiques partagent la "
            "même empreinte md5 et ne sont envoyés qu'une fois. Ici, "
            "<i>production_model.pkl</i> est une copie octet pour octet de "
            "<i>random_forest.pkl</i> : ils ont le même md5. Les métriques (<i>cache: false</i>) "
            "restent dans Git et ne sont pas poussées. Après l'exercice 1, les données sont déjà "
            "présentes sur le remote ; seul <i>random_forest.pkl</i> est donc nouveau, comme le "
            "montre <i>dvc status -c</i>. Les objets portent des noms hexadécimaux parce que DVC "
            "utilise l'adressage par contenu : le nom est l'empreinte md5, ce qui garantit "
            "l'unicité, la déduplication et l'immutabilité.",
        ),
        (
            "Q3 — Pourquoi dvc push avant git push ?",
            "Le fichier <i>dvc.lock</i> versionné dans Git contient les empreintes des artefacts. "
            "Si le commit arrive sur GitHub avant que les objets soient dans Hugging Face, un "
            "collègue qui fait <i>git pull</i> puis <i>dvc pull</i> cherche des objets absents du "
            "remote et obtient une erreur. En poussant d'abord les artefacts, on garantit que tout "
            "commit publié est immédiatement restaurable. C'est la même logique que pour un commit "
            "Git : on publie d'abord les données référencées, puis les métadonnées.",
        ),
        (
            "Q4 — Sans persist: true, quelle valeur pour la meilleure accuracy ?",
            "DVC supprime les sorties d'un stage avant de l'exécuter. Sans <b>persist: true</b>, "
            "<i>best_metrics.json</i> est donc effacé juste avant que <i>deploy.py</i> ne le lise : "
            "la meilleure accuracy précédente vaut toujours <b>-1.0000</b>. Le bug passe inaperçu "
            "tant que chaque nouveau modèle est meilleur que le précédent : le script déploie "
            "toujours et réécrit une nouvelle référence, sans jamais comparer à l'ancienne. Dès "
            "qu'un modèle moins bon arrive, il est promu à tort.",
        ),
    ]
    for title, answer in qa:
        story.append(p(title, H2))
        story.append(p(answer))

    # ---------------- 11. Conclusion ----------------
    story.append(p("11. Conclusion", H1))
    story.append(
        p(
            "La chaîne MLOps est complète : pipeline DVC en quatre stages, métriques versionnées, "
            "rapport CML, workflow GitHub Actions, image Docker et promotion automatique du "
            "meilleur modèle. Le remplacement de Backblaze B2 par Hugging Face ne change ni le "
            "workflow ni les garanties de reproductibilité : seuls l'URL du remote, l'endpoint, "
            "la région et les noms des secrets diffèrent. Le remote <b>hfremote</b> est resté "
            "inchangé, et aucun identifiant n'a été écrit dans Git, dans le code ou dans l'image.",
        )
    )
    story.append(
        callout(
            "Reproductibilité",
            "Pour rejouer le projet : cloner le dépôt, créer un environnement avec "
            "<i>requirements.txt</i>, fournir les identifiants Hugging Face dans "
            "<i>.env</i> ou dans <i>.dvc/config.local</i>, puis exécuter "
            "<b>dvc pull</b> et <b>dvc repro</b>. Les données, les modèles et les métriques sont "
            "restaurés à l'identique grâce aux empreintes md5 versionnées.",
        )
    )


    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc.multiBuild(story)
    print(f"PDF généré : {OUT_PDF}")


if __name__ == "__main__":
    build()
