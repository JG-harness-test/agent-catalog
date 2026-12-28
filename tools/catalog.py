"""Checks the skills of this catalog, and builds each into an image whose digest depends on its files alone.

    python3 tools/catalog.py check                       # every skill; exits 1 if one breaks a rule
    python3 tools/catalog.py digest                      # name and digest of each
    python3 tools/catalog.py push <registry> <skill>...  # upload, for example to http://127.0.0.1:5001/skills

The same files give the same digest on every machine with the usual zlib (tried with Python 3.11 to 3.14). So the
digest a cluster allows can be computed from what was reviewed here, and does not depend on what a
registry says. Another compression library may give another digest: that skill is then refused, never swapped.
"""

import hashlib
import io
import json
import re
import struct
import sys
import tarfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
ABOUT = {"owner": str, "team": str, "purpose": str, "teams": list}
OPTIONAL = {"source": str, "trial": str}
MOST_BYTES, MOST_FILES = 200_000, 50
LINK = re.compile(r"https?://[^\s)>\"'`\]]+")
LAYER = "application/vnd.oci.image.layer.v1.tar+gzip"
CONFIG = "application/vnd.oci.image.config.v1+json"
MANIFEST = "application/vnd.oci.image.manifest.v1+json"


def problems(skill: Path) -> list[str]:
    """What keeps the skill out. A person still has to read it: no rule here can tell good advice from bad."""
    found = []
    if not NAME.fullmatch(skill.name) or len(skill.name) > 64:
        found.append("the folder's name has to be lower-case words joined by -")
    extra = {p.name for p in skill.iterdir()} - {"about.json", "files"}
    if extra:
        found.append(f"only about.json and files/ belong here, not {', '.join(sorted(extra))}")
    found += _about(skill / "about.json")
    files = skill / "files"
    if not files.is_dir() or files.is_symlink():
        return [*found, "there is no files/ folder"]
    everything = sorted(files.rglob("*"))
    for path in everything:
        shown = path.relative_to(skill)
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            found.append(f"{shown} is not a plain file")
        elif path.name.startswith(".") or path.name == "__pycache__":
            found.append(f"{shown} is hidden")
        elif path.is_file():
            found += [f"{shown} {problem}" for problem in _text(path.read_bytes())]
    plain = [p for p in everything if p.is_file()]
    if len(plain) > MOST_FILES or sum(p.stat().st_size for p in plain) > MOST_BYTES:
        found.append(f"more than {MOST_FILES} files or {MOST_BYTES} bytes")
    return found + _front(files / "SKILL.md", skill.name)


def _about(path: Path) -> list[str]:
    try:
        about = json.loads(path.read_text())
        wrong = [k for k, kind in ABOUT.items() if not isinstance(about.get(k), kind) or not about[k]]
        wrong += [k for k in about if k not in ABOUT and not isinstance(about[k], OPTIONAL.get(k, ()))]
        teams = about.get("teams")
        if isinstance(teams, list) and not all(isinstance(t, str) and NAME.fullmatch(t) for t in teams):
            wrong.append("teams")
    except (OSError, ValueError, AttributeError):
        return ["about.json is missing or is not a JSON object"]
    return [f"about.json: {key} is missing, unknown or of the wrong kind" for key in sorted(set(wrong))]


def _text(data: bytes) -> list[str]:
    try:
        text = data.decode()
    except UnicodeDecodeError:
        return ["is not text, so nobody can review it"]
    # A reader does not see these, and a model does.
    hidden = {c for c in text if unicodedata.category(c) in ("Cc", "Cf", "Co", "Cn") and c not in "\n\t"}
    return [f"has invisible characters: {', '.join(sorted(f'U+{ord(c):04X}' for c in hidden))}"] if hidden else []


def _front(path: Path, name: str) -> list[str]:
    if not path.is_file():
        return ["files/SKILL.md is missing"]
    lines = path.read_text(errors="replace").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return ["SKILL.md has to start with its name and description between two --- lines"]
    front = dict(line.split(":", 1) for line in lines[1 : lines.index("---", 1)] if re.match(r"[a-z-]+:", line))
    found = [] if front.get("name", "").strip() == name else [f"SKILL.md has to give its name as {name}"]
    return found if front.get("description", "").strip() else [*found, "SKILL.md has no description"]


def notes(skill: Path) -> list[str]:
    """What a reviewer should look at first."""
    found = []
    for path in _files(skill / "files"):
        text, shown = path.read_text(errors="replace"), path.relative_to(skill / "files")
        if path.stat().st_mode & 0o100 or text.startswith("#!") or path.suffix in (".sh", ".py", ".js"):
            found.append(f"script: {shown}")
        if "<!--" in text and path.suffix == ".md":
            found.append(f"comment that a rendered page hides: {shown}")
        found += [f"link in {shown}: {link}" for link in sorted(set(LINK.findall(text)))]
    return found


def _files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file())


def build(skill: Path) -> tuple[bytes, bytes, bytes]:
    """The layer, config and manifest: one layer with SKILL.md at its root, without times or owners."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in _files(skill / "files"):
            info = tarfile.TarInfo(path.relative_to(skill / "files").as_posix())
            info.size, info.mode = path.stat().st_size, 0o755 if path.stat().st_mode & 0o100 else 0o644
            tar.addfile(info, io.BytesIO(path.read_bytes()))
    layer = _gzip(raw.getvalue())
    rootfs = {"type": "layers", "diff_ids": [digest(raw.getvalue())]}
    config = _json({"architecture": "amd64", "os": "linux", "config": {}, "rootfs": rootfs})
    manifest = {
        "schemaVersion": 2,
        "mediaType": MANIFEST,
        "config": {"mediaType": CONFIG, "digest": digest(config), "size": len(config)},
        "layers": [{"mediaType": LAYER, "digest": digest(layer), "size": len(layer)}],
    }
    return layer, config, _json(manifest)


def _gzip(data: bytes) -> bytes:
    """gzip.compress, whose header differs between Python versions."""
    packer = zlib.compressobj(9, zlib.DEFLATED, -zlib.MAX_WBITS)
    packed = packer.compress(data) + packer.flush()
    return b"\x1f\x8b\x08\0\0\0\0\0\x02\xff" + packed + struct.pack("<II", zlib.crc32(data), len(data))


def _json(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True).encode()


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def push(repository: str, skill: Path) -> str:
    """Uploads the skill to <scheme>://<host>/<repository>, without credentials; returns its digest."""
    base = urllib.parse.urlsplit(repository)
    api = f"{base.scheme}://{base.netloc}/v2{base.path}"
    layer, config, manifest = build(skill)
    for blob in (layer, config):
        if _send("HEAD", f"{api}/blobs/{digest(blob)}") is None:
            place = urllib.parse.urljoin(api, _send("POST", f"{api}/blobs/uploads/", b""))
            _send("PUT", f"{place}{'&' if '?' in place else '?'}digest={digest(blob)}", blob, "application/octet-stream")
    _send("PUT", f"{api}/manifests/{skill.name}", manifest, MANIFEST)
    return digest(manifest)


def _send(method: str, url: str, body: bytes | None = None, kind: str = "") -> str | None:
    """The answer's Location, or None if there is no such thing."""
    request = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": kind} if kind else {})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            return reply.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        if method == "HEAD" and e.code == 404:
            return None
        raise


def main(argv: list[str]) -> None:
    skills = sorted(p for p in SKILLS.iterdir() if p.is_dir())
    if argv == ["check"]:
        failed = False
        for skill in skills:
            wrong = problems(skill)
            failed |= bool(wrong)
            print(f"\n### {skill.name}: {'refused' if wrong else 'ok, ' + digest(build(skill)[2])}")
            print("\n".join(f"- {line}" for line in [*(f"PROBLEM: {w}" for w in wrong), *([] if wrong else notes(skill))]))
        sys.exit(failed)
    elif argv == ["digest"]:
        print("\n".join(f"{skill.name} {digest(build(skill)[2])}" for skill in skills))
    elif len(argv) > 2 and argv[0] == "push" and set(argv[2:]) <= {s.name for s in skills}:
        for name in argv[2:]:
            print(name, push(argv[1], SKILLS / name))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
