# Retail Cashbook & Senior Discount Engine

A retail counter billing, cash drawer reconciliation, discount rule engine, and feature-store snapshot tool built with Python, Pydantic, YAML, Pandas, and Streamlit.

## One-Click Launch (Windows)

1. Double-click **`run_cashbook.bat`** in the project root folder.
2. The script sets `PYTHONPATH=src` and starts the Streamlit server (`src\pricing_engine\ui.py`).
3. Your browser opens to `http://localhost:8501` with the **Counter Billing**, **Cashbook & Drawer**, and **Feature Store Batch** tabs ready to use.

*(Note: Markdown files cannot run local executables directly on click—use `run_cashbook.bat` to launch the app.)*

## Run from Terminal

```powershell
$env:PYTHONPATH="src"
python -m streamlit run src/pricing_engine/ui.py
```

## Run Unit Tests

```powershell
$env:PYTHONPATH="src"
python -m pytest -v
```

## Project Structure

```text
.
├── config/
│   └── pricing_policy.yaml          # Versioned eligibility, discount, and GST defaults
├── src/
│   └── pricing_engine/
│       ├── __init__.py
│       ├── cashbook.py              # Shift cashbook, payment modes, and drawer reconciliation
│       ├── features.py              # Customer feature transformations & JSON snapshots
│       ├── rules.py                 # Policy loader and pricing/discount/GST evaluator
│       ├── schemas.py               # Pydantic input/output validation models
│       └── ui.py                    # Streamlit retail counter interface
├── tests/
│   └── test_cashbook_and_rules.py   # Pytest unit tests
├── requirements.txt
└── run_cashbook.bat                 # Double-click launcher for Windows
```
