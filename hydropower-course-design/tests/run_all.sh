#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1

PYTHON="${PYTHON:-python3}"

"$PYTHON" tests/skill_self_check.py
"$PYTHON" tests/skill_architecture_check.py
"$PYTHON" tests/validator_unit_tests.py
"$PYTHON" -c "from pathlib import Path; [compile(p.read_text(encoding='utf-8'), str(p), 'exec') for p in list(Path('scripts').glob('*.py')) + list(Path('tests').glob('*.py'))]"
"$PYTHON" -c "import json; from pathlib import Path; [json.loads(p.read_text(encoding='utf-8')) for p in list(Path('examples').glob('*.json')) + list(Path('schema').glob('*.json'))]"
"$PYTHON" scripts/validate_calculation_results.py --json examples/calculation_results.template.json >/dev/null

if "$PYTHON" scripts/validate_parameter_card.py --json examples/parameter_card.template.json >/dev/null; then
  echo "template should fail full validation" >&2
  exit 1
fi

if "$PYTHON" scripts/validate_parameter_card.py --json examples/parameter_card.hutao.json >/dev/null; then
  echo "hutao legacy example should fail full validation" >&2
  exit 1
fi

echo "All checks passed"
