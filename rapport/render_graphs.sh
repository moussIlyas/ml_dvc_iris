#!/usr/bin/env bash
# Génère l'image du graphe du pipeline à partir du fichier Mermaid.
# Prérequis : Node.js (npx). L'image produite est utilisée par generate_rapport.py.
set -euo pipefail

cd "$(dirname "$0")"

npx --yes @mermaid-js/mermaid-cli@11.12.0 \
  --input graphs/pipeline.mmd \
  --output screenshots/pipeline_dag.png \
  --configFile graphs/mermaid-config.json \
  --backgroundColor white \
  --width 1800 \
  --scale 2

echo "Image générée : rapport/screenshots/pipeline_dag.png"
