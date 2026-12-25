# Notes for contributors and agents

- Custom Home Assistant integration, domain `weger_modbus`. Read only: do not add
  writes, a test fails on any.
- `catalog.py` is the single table of registers, pure Python; names go to
  `strings.json` and both files in `translations/` (a test compares them).
- There is no official register list. Compare a new address with the display
  before enabling it by default, and keep the table in the README honest.
- Checks: `pip install -r requirements_test.txt ruff`, `ruff check .`,
  `ruff format --check .`, `pytest`.
- Release: raise the version in `manifest.json`, add a section to `CHANGELOG.md`,
  push to `main`. For now only `x.y.z-beta.n`.
- Code and comments in English, README and changelog in German.
