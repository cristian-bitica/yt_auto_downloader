#!/usr/bin/env bash
# Runs the full project acceptance pipeline:
#   1. Parse every .feature file with the APS gherkin-parser into ./tmp/ir/*.json
#   2. Run the project-specific acceptance entrypoint generator
#   3. Run the generated executable tests
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

IR_DIR="./tmp/ir"
GENERATED_DIR="./acceptance/generated"

rm -rf "$IR_DIR"
mkdir -p "$IR_DIR"

while IFS= read -r -d '' feature_file; do
  stem=$(echo "$feature_file" | sed -e 's#^\./##' -e 's#/#__#g' -e 's/\.feature$//')
  gherkin-parser "$feature_file" "$IR_DIR/$stem.json"
done < <(find features -name '*.feature' -print0 | sort -z)

python3 -m acceptance.generate_tests "$IR_DIR" "$GENERATED_DIR"

uv run pytest "$GENERATED_DIR" -q
