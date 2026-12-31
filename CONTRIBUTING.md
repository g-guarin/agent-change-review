# Contributing

## Non-negotiable engineering rules

1. **Zero external runtime dependencies.** All four packages use only the Python standard library (Python >= 3.10) plus system OpenSSL 3 for signing.
2. **Fail closed (`CANNOT_TELL`).** Missing evidence, non-independent cases, altered copies, or unverified conditions never silently produce `ACCEPTABLE` or `NOT_REFUTED`.
3. **Never claim correctness.** Passing tests is reported strictly as `NOT_REFUTED`, and every review sheet states what passing does not prove.
4. **Keep embedded parts synchronized.** After modifying `agent-step-record`, `signed-lineage`, or `independent-change-check`, run `python research-change-review/tools/sync_parts.py` and verify all 107 package tests plus all 14 comparator tests pass.
5. **No secrets, personal data, or local machine paths.** Never commit keys, prompts containing private data, or workstation-specific file paths.
6. **Licensing.** Contributions are submitted under the licence that covers the file they change; `NOTICE` says which one.
