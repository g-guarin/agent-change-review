## Summary

- Describe what changed and why.

## Checklist

- [ ] No external runtime dependencies added (Python stdlib + OpenSSL 3 only).
- [ ] `python research-change-review/tools/sync_parts.py` run if any embedded part changed.
- [ ] All 107 package tests (`unittest`), 14 comparator tests and 12 two-model trial tests pass.
- [ ] No keys, personal data, or private workstation paths introduced.
- [ ] Limitations updated honestly in relevant READMEs if behavior or threat model changed.
