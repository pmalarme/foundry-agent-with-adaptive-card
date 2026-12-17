## Summary

<!-- Describe what changed and why, and its impact. -->

## Related issue

<!-- Link an issue with Fixes #123 only if this PR resolves it. -->

## Change type

- [ ] Feature
- [ ] Bug fix
- [ ] Documentation
- [ ] Maintenance

## Verification

<!-- Mark checks you ran successfully. Explain any failures or checks not run. -->

- [ ] `python -m ruff check .`
- [ ] `python -m ruff format --check .`
- [ ] `python -m ruff check --select S .`
- [ ] `python -m bandit -c pyproject.toml -r src scripts`
- [ ] `python -m pytest`

<!-- Mention any manual verification, including the host for card behavior changes. -->

## Review notes

<!-- Note breaking changes or changes to dependencies, permissions, data handling or deployment, if applicable. -->

- [ ] I updated relevant tests and documentation, or explained why no update was needed.
- [ ] The diff contains no secrets, private logs, or real resource identifiers.
