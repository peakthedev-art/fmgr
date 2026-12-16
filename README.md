# File Manager

Simple file manager console application initially generated for educational purposes on unit testing. The original class is not testable, so the goal is to refactor it to make it testable (see version history for more details). 

## Running the tests

Unit tests use the standard `unittest` module (no extra dependency, Python 3.9+):

```bash
python3 -m unittest discover -v -s . -p "test_*.py"
```

In VS Code, the Testing panel uses the same configuration (see `.vscode/settings.json`).
