## Release 1 (Practice 1)

### Tool used

- **Claude** was used as a coding assistant.

### What was AI-generated

I drafted most of the first version of this project. AI then reviewed, ran and tested it.

| Part of the project | AI involvement |
|---|---|
| `src/budget_manager/models.py` | Reviewed with AI: transaction schema and allowed values |
| `src/budget_manager/validation.py` | Reviewed with AI: boundary checks and error messages |
| `README.md`, `DESIGN.md` | Reviewed with AI

### Why I used AI

Mostly to help run checks as well as to help speed up the process.

### How I verified the AI output

- I ran every notebook cell and the full test suite (`python -m pytest -v`, 33 tests passing).
- For each behaviour I wrote down the expected result **before** running it and asserted it, so "it ran" became "it's verified".

### Responsibility

I understand the code in this repository and the final submission are my responsibility.
