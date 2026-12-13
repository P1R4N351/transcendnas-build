# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""Pin or verify every package source against the shipped release manifest."""

import argparse
import hashlib
import re
import subprocess
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / 'conf/upstream-source-revisions-25.04.2.6.txt'
OFFICIAL_SHA256 = '68465a48702b2af2cdfc69d8a49faff326535bda4efdb0aa8568c89d4359ef8a'
LOCK = tomllib.loads((ROOT / 'conf/fork-source-lock.toml').read_text())
FORK_UPSTREAM = {
    'truenas': 'https://github.com/truenas/middleware',
    'truenas_webui': 'https://github.com/truenas/webui',
    'truenas_installer': 'https://github.com/truenas/truenas-installer',
    'truenas_ipaclient': 'https://github.com/truenas/freeipa',
    'grub2': 'https://github.com/truenas/grub2',
}
# Debian 13 supplies these components. Building the 25.04 Debian 12 forks
# would replace Trixie's Python, OpenSSL, and util-linux with older binaries.
RETIRED_FOR_TRIXIE = {
    'https://github.com/truenas/openssl',
    'https://github.com/truenas/python',
    'https://github.com/truenas/util-linux',
}


def git(source: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(source), *args], text=True).strip()


def url(value: str) -> str:
    return value.removesuffix('.git')


def read_official() -> dict[str, str]:
    lines = [line for line in OFFICIAL.read_text().splitlines() if line and not line.startswith('#')]
    body = ''.join(f'{line}\n' for line in lines).encode()
    if hashlib.sha256(body).hexdigest() != OFFICIAL_SHA256:
        raise SystemExit('The shipped 25.04.2.6 source manifest has changed')
    refs = {}
    for line in lines:
        repo, revision = line.split()
        if url(repo) in refs:
            raise SystemExit(f'Duplicate official source: {repo}')
        refs[url(repo)] = revision
    return refs


def read_build_sources() -> dict[str, str]:
    manifest = (ROOT / 'conf/build.manifest').read_text()
    entries = re.findall(r'^- name: ([^\n]+)\n  repo: ([^\n]+)', manifest, re.M)
    if len(entries) != len(set(name for name, _ in entries)):
        raise SystemExit('Duplicate build source name')
    return dict(entries)


def source_revisions() -> list[tuple[str, Path, str, str]]:
    official = read_official()
    sources = read_build_sources()
    if not RETIRED_FOR_TRIXIE <= set(official):
        raise SystemExit('A retired Debian 12 source is absent from the shipped manifest')
    if any(url(repo) in RETIRED_FOR_TRIXIE for repo in sources.values()):
        raise SystemExit('A retired Debian 12 source remains in the build manifest')
    used = {'https://github.com/truenas/truenas-build'}
    revisions = []
    for name, repo in sources.items():
        upstream = FORK_UPSTREAM.get(name, repo)
        prefix = official.get(url(upstream))
        if prefix is None:
            raise SystemExit(f'{name}: no shipped 25.04.2.6 revision')
        used.add(url(upstream))
        if name in LOCK:
            if url(repo) != url(LOCK[name]['repo']):
                raise SystemExit(f'{name}: manifest does not select locked fork')
            revision = LOCK[name]['commit']
            # Fork ancestry is checked separately by verify-fork-payload.py.
        else:
            if url(repo) != url(upstream):
                raise SystemExit(f'{name}: source URL differs from shipped release')
            revision = prefix
        source = ROOT / 'sources' / name
        if not source.is_dir():
            raise SystemExit(f'{name}: missing source checkout; run make checkout')
        if url(git(source, 'remote', 'get-url', 'origin')) != url(repo):
            raise SystemExit(f'{name}: source origin differs from build manifest')
        if git(source, 'status', '--porcelain', '--untracked-files=no'):
            raise SystemExit(f'{name}: source checkout has local changes')
        resolved = git(source, 'rev-parse', '--verify', f'{revision}^{{commit}}')
        if not resolved.startswith(revision):
            raise SystemExit(f'{name}: ambiguous or incorrect revision {revision}')
        revisions.append((name, source, repo, resolved))
    expected = set(official) - RETIRED_FOR_TRIXIE
    if used != expected:
        raise SystemExit(f'Trixie source set differs: {sorted(expected ^ used)}')
    return revisions


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='check out the locked revisions')
    args = parser.parse_args()
    revisions = source_revisions()
    if args.apply:
        for name, source, _, resolved in revisions:
            if git(source, 'rev-parse', 'HEAD') != resolved:
                git(source, 'checkout', '--detach', resolved)
        logs = ROOT / 'logs'
        logs.mkdir(exist_ok=True)
        manifest = [f"{git(ROOT, 'remote', 'get-url', 'origin')} {git(ROOT, 'rev-parse', 'HEAD')}"]
        manifest.extend(f'{repo} {resolved}' for _, _, repo, resolved in revisions)
        (logs / 'GITMANIFEST').write_text('\n'.join(manifest) + '\n')
    else:
        for name, source, _, resolved in revisions:
            if git(source, 'rev-parse', 'HEAD') != resolved:
                raise SystemExit(f'{name}: checkout has drifted from locked revision')
    print(f'{len(revisions)} package source revisions {"pinned" if args.apply else "verified"}')


if __name__ == '__main__':
    main()
