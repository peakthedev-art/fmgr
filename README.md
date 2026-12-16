# File Manager

Simple file manager console application initially generated for educational purposes on unit testing. The original class is not testable, so the goal is to refactor it to make it testable (see version history for more details). 

## Running the tests

Unit tests use the standard `unittest` module (no extra dependency, Python 3.9+):

```bash
python3 -m unittest discover -v -s . -p "test_*.py"
```

In VS Code, the Testing panel uses the same configuration (see `.vscode/settings.json`).

## Code coverage

Install the dev tools once (in a virtual environment):

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

Run the tests with line **and** branch (if/else) coverage:

```bash
.venv/bin/pytest --cov=futils --cov-branch --cov-report=term-missing
```

Add `--cov-report=html` to get a browsable report in `htmlcov/`.

## Mutation testing

Mutation testing uses [mutmut](https://github.com/boxed/mutmut) (configured in `setup.cfg`):

```bash
.venv/bin/mutmut run        # generate and test the mutants
.venv/bin/mutmut results    # list surviving mutants
.venv/bin/mutmut show <id>  # show the diff of a mutant
```
