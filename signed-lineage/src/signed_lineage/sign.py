"""Ed25519 signatures through the OpenSSL 3 program. No Python package is needed and no cryptography is written here.

The private key is always stored protected by a password. That is what keeps an agent working in the same account from
signing for a person: the key file alone is not enough.
"""
from __future__ import annotations

import base64
import binascii
import functools
import hashlib
import os
import re
import subprocess
import tempfile

_DER = bytes.fromhex("302a300506032b6570032100")       # an Ed25519 public key: this prefix and 32 bytes
_HIDDEN = 0x08000000 if os.name == "nt" else 0         # do not open a console window
MIN_PASSWORD = 8

# The versions of OpenSSL to compare with on Windows, one for each branch, and the day they were published.
REFERENCE_DATE = "2026-12-01"
REFERENCE_VERSIONS = ((3, 5, 10), (4, 0, 4), (4, 1, 1))


class NoOpenSSL(RuntimeError):
    pass


class SignError(ValueError):
    pass


def _candidates():
    given = os.environ.get("SIGNED_LINEAGE_OPENSSL")
    if given:
        yield given
        return
    name = "openssl.exe" if os.name == "nt" else "openssl"
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if os.path.isabs(d):                           # never the current folder: anyone could leave a program there
            yield os.path.join(d, name)
    if os.name == "nt":
        for base in filter(None, (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"))):
            for sub in (r"Git\ucrt64\bin", r"Git\mingw64\bin", r"Git\usr\bin", r"OpenSSL-Win64\bin", r"OpenSSL\bin"):
                yield os.path.join(base, sub, name)


@functools.lru_cache(maxsize=1)
def find_openssl() -> str:
    here = os.path.normcase(os.getcwd())
    for path in _candidates():
        if not os.path.isfile(path) or os.path.normcase(os.path.dirname(os.path.abspath(path))) == here:
            continue
        try:
            v = subprocess.run([path, "version"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL, creationflags=_HIDDEN).stdout.split()
        except (OSError, subprocess.SubprocessError):
            continue
        if len(v) > 1 and v[0] == "OpenSSL" and v[1].split(".")[0].isdigit() and int(v[1].split(".")[0]) >= 3:
            return path
    raise NoOpenSSL("OpenSSL 3 was not found. It comes with Git for Windows and with most Linux systems; "
                    "SIGNED_LINEAGE_OPENSSL can point to it")


def openssl_report(language: str = "en", windows: bool | None = None, version_line: str | None = None) -> list[str]:
    """Which OpenSSL is used and whether to update it. Advice only: it stops nothing, changes no result and uses no network.

    The first line is the path and the version. On Windows a second line appears only as a warning. Elsewhere the numbers
    are not compared: distributions fix faults without changing them, and the comparison would warn without reason.
    """
    es = language == "es"
    windows = os.name == "nt" if windows is None else windows
    path = find_openssl()
    if version_line is None:
        out = subprocess.run([path, "version"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL, creationflags=_HIDDEN).stdout
        version_line = out.strip()
    lines = ["%s: %s (%s)" % ("OpenSSL en uso" if es else "OpenSSL in use", version_line, path)]
    if not windows:
        lines.append("Mantenga su sistema al día." if es else "Keep your system up to date.")
        return lines
    m = re.match(r"OpenSSL (\d+)\.(\d+)\.(\d+)", version_line)
    found = tuple(map(int, m.groups())) if m else ()
    reference = next((r for r in REFERENCE_VERSIONS if r[:2] == found[:2]), None)
    if reference is None:
        branches = ", ".join("%d.%d" % r[:2] for r in REFERENCE_VERSIONS)
        lines.append(("AVISO: esta rama de OpenSSL no está entre las revisadas el %s (%s). Actualícelo antes de firmar." if es else
                      "WARNING: this branch of OpenSSL is not among those checked on %s (%s). Update it before signing.") % (REFERENCE_DATE, branches))
    elif found < reference:
        lines.append(("AVISO: es anterior a la %d.%d.%d, la referencia de su rama el %s. Actualícelo antes de firmar." if es else
                      "WARNING: it is older than %d.%d.%d, the reference of its branch on %s. Update it before signing.") % (*reference, REFERENCE_DATE))
    return lines


def openssl_warning(language: str = "en") -> str | None:
    """The warning of openssl_report, or None."""
    return next((x for x in openssl_report(language)[1:] if x.startswith(("AVISO", "WARNING"))), None)


def _run(args: list[str], password: str | None = None) -> subprocess.CompletedProcess:
    extra = {"stdin": subprocess.DEVNULL} if password is None else {"input": password.encode("utf-8") + b"\n"}
    return subprocess.run([find_openssl(), *args], capture_output=True, timeout=60, creationflags=_HIDDEN, **extra)


def _password(p: str) -> str:
    if not isinstance(p, str) or len(p) < MIN_PASSWORD or "\n" in p or "\r" in p or "\0" in p:
        raise SignError("the password needs %d characters or more, on one line" % MIN_PASSWORD)
    return p


def _write_new(path: str, data: bytes, mode: int) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), mode)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def key_fingerprint(public_pem: str) -> str:
    """SHA-256 of an Ed25519 public key; SignError if it is not one."""
    lines = public_pem.strip().splitlines() if isinstance(public_pem, str) else []
    if len(lines) < 3 or lines[0] != "-----BEGIN PUBLIC KEY-----" or lines[-1] != "-----END PUBLIC KEY-----":
        raise SignError("this is not a public key")
    try:
        der = base64.b64decode("".join(lines[1:-1]), validate=True)
    except (ValueError, binascii.Error):
        raise SignError("the public key cannot be read") from None
    if len(der) != 44 or not der.startswith(_DER):
        raise SignError("the public key is not Ed25519")
    return hashlib.sha256(der).hexdigest()


def new_key(private_path: str, public_path: str, password: str) -> str:
    """Creates a key pair. Never overwrites. Returns the fingerprint of the public key."""
    _password(password)
    for p in (private_path, public_path):
        if os.path.exists(p):
            raise FileExistsError("already exists, not overwritten: " + p)
    with tempfile.TemporaryDirectory() as d:
        k = os.path.join(d, "k")
        if _run(["genpkey", "-algorithm", "ed25519", "-aes256", "-pass", "stdin", "-out", k], password).returncode:
            raise SignError("OpenSSL could not create the key")
        p = _run(["pkey", "-in", k, "-passin", "stdin", "-pubout"], password)
        if p.returncode:
            raise SignError("OpenSSL could not read the new key")
        with open(k, "rb") as f:
            private = f.read()
    if b"ENCRYPTED" not in private.splitlines()[0]:
        raise SignError("the key did not come out protected; it was not saved")
    public = p.stdout.decode("ascii").replace("\r\n", "\n")
    fp = key_fingerprint(public)
    _write_new(private_path, private, 0o600)
    _write_new(public_path, public.encode("ascii"), 0o644)
    return fp


def sign(message: bytes, private_path: str, password: str) -> str:
    _password(password)
    with open(private_path, "rb") as f:
        if b"ENCRYPTED" not in f.readline():
            raise SignError("the private key is not protected by a password")
    with tempfile.TemporaryDirectory() as d:
        m, s = os.path.join(d, "m"), os.path.join(d, "s")
        with open(m, "wb") as f:
            f.write(message)
        if _run(["pkeyutl", "-sign", "-inkey", os.path.abspath(private_path), "-passin", "stdin", "-rawin", "-in", m, "-out", s], password).returncode:
            raise SignError("not signed: wrong password or unreadable key")
        with open(s, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")


def check(message: bytes, signature_b64: str, public_pem: str) -> bool:
    """True only if the signature belongs to that key and that message. NoOpenSSL if it cannot be checked."""
    key_fingerprint(public_pem)
    find_openssl()
    try:
        sig = base64.b64decode(signature_b64, validate=True)
    except (ValueError, TypeError, binascii.Error):
        return False
    if len(sig) != 64:
        return False
    with tempfile.TemporaryDirectory() as d:
        names = [os.path.join(d, n) for n in ("m", "s", "k")]
        for n, data in zip(names, (message, sig, public_pem.encode("ascii"))):
            with open(n, "wb") as f:
                f.write(data)
        return _run(["pkeyutl", "-verify", "-pubin", "-inkey", names[2], "-rawin", "-in", names[0], "-sigfile", names[1]]).returncode == 0
