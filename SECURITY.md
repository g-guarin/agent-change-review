# Security

Please report a problem privately, with GitHub's «Report a vulnerability» button on the Security tab, not in a public issue.

What these tools do not protect against is in the README of each one. There has been no external security review.

Signatures are made with the OpenSSL program of your system: keep it up to date. On Windows it warns if the OpenSSL in use is older than the reference of its branch (3.5.10, 4.0.4 or 4.1.1, published on 2026-12-01) or if its branch is not among them: update it before signing. On Linux it shows the version and does not compare it, because distributions fix faults without changing the number. It is only a warning: it blocks nothing, changes no result and uses no network.
