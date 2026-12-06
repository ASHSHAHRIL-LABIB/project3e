# Test coverage summary

- **Runner:** pytest
- **Tests:** 8 passed
- **Coverage:** 94% total across the tested core modules
- **Breakdown:** `repository.py` 100%, `services.py` 92%, `stock_strategy.py` 83%
- **Scope:** Authentication delegation and repository success/failure, quantity validation, dispensing with sufficient/insufficient stock, and stock-threshold decisions. Repository database access is mocked.
- **Not covered:** Tkinter UI, database adapter/factory, and other application paths.

Run with:

```text
python -m pytest --cov=services --cov=repository --cov=stock_strategy --cov-report=term-missing tests\test_core.py
```
//just a comment