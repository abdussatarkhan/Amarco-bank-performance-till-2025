# Contributing

Thank you for contributing to this project!

## Development Setup

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. For lightweight CI/unit-test verification (or if `requirements-ci.txt` is present):
   ```bash
   pip install -r requirements-ci.txt
   pytest tests/ -v
   ```
3. Check syntax & critical lints before pushing:
   ```bash
   python -m compileall -q .
   ```
