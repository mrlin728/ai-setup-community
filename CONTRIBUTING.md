# Contributing

Keep the core lightweight and dependency-free. Prefer small contributions with tests and clear use cases.

- Open an issue describing a reproducible problem or proposed capability.
- Keep skills narrowly scoped and independent of private data or vendor credentials.
- Do not copy third-party code, prompts, assets or skills without verified redistribution rights and required notices.
- Add isolated regression tests for CLI changes. Use temporary directories and never require a real agent account.
- Run `python -m unittest discover -s tests -v` and `python ai_setup.py rules check`.
- In your pull request, report tested platforms, risks and unverified assumptions.
