@echo off
setlocal
cd /d "%~dp0\.."
set PYTHONDONTWRITEBYTECODE=1

python tests\skill_self_check.py || exit /b 1
python tests\skill_architecture_check.py || exit /b 1
python tests\validator_unit_tests.py || exit /b 1
python -c "from pathlib import Path; [compile(p.read_text(encoding='utf-8'), str(p), 'exec') for p in list(Path('scripts').glob('*.py')) + list(Path('tests').glob('*.py'))]" || exit /b 1
python -c "import json; from pathlib import Path; [json.loads(p.read_text(encoding='utf-8')) for p in list(Path('examples').glob('*.json')) + list(Path('schema').glob('*.json'))]" || exit /b 1
python scripts\validate_calculation_results.py --json examples\calculation_results.template.json >nul || exit /b 1
python scripts\validate_parameter_card.py --json examples\parameter_card.template.json >nul && exit /b 1
python scripts\validate_parameter_card.py --json examples\parameter_card.hutao.json >nul && exit /b 1

echo All checks passed
