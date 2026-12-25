# Notes for contributors and agents

- Custom Home Assistant integration, domain `weger_modbus`.
- Every write goes through `coordinator.async_write*`, which refuses while the
  switch `read_only` is on (the default), and reads the value back. Only points
  with `limits` or `selectable` in the catalog can be written.
- Pressures, supply air limits and unproven mode codes stay read only.
- `catalog.py` is the single table of registers, pure Python; names go to
  `strings.json` and both files in `translations/` (a test compares them).
- There is no official register list. Compare a new address with the display
  before enabling it by default, and keep the table in the README honest.
- Panel: `frontend/`, plain ES modules, no build step, look of
  ha-vaillant-ebusd. Check with `node --input-type=module --check < file.js`;
  screenshots: `tests/ui/`.
- Checks: `pip install -r requirements_test.txt ruff`, `ruff check .`,
  `ruff format --check .`, `pytest`.
- Release: raise the version in `manifest.json`, add a section to `CHANGELOG.md`,
  push to `main`. For now only `x.y.z-beta.n`.
- Code and comments in English, README and changelog in German.
