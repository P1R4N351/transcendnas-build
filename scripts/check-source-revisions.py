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

import yaml


ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / 'conf/upstream-source-revisions-25.04.2.6.txt'
OFFICIAL_SHA256 = '68465a48702b2af2cdfc69d8a49faff326535bda4efdb0aa8568c89d4359ef8a'
LOCK = tomllib.loads((ROOT / 'conf/fork-source-lock.toml').read_text())
FORK_UPSTREAM = {
    'zettarepl': 'https://github.com/truenas/zettarepl',
    'midcli': 'https://github.com/truenas/midcli',
    'truenas': 'https://github.com/truenas/middleware',
    'truenas_webui': 'https://github.com/truenas/webui',
    'truenas_installer': 'https://github.com/truenas/truenas-installer',
    'truenas_ipaclient': 'https://github.com/truenas/freeipa',
    'grub2': 'https://github.com/truenas/grub2',
    'truenas_spdk': 'https://github.com/truenas/truenas_spdk',
    'truenas_pyos': 'https://github.com/truenas/truenas_pyos',
    'truenas_binaries': 'https://github.com/truenas/binaries',
}
# Debian 13 supplies these components. Building the 25.04 Debian 12 forks
# would replace Trixie's Python, OpenSSL, and util-linux with older binaries.
RETIRED_FOR_TRIXIE = {
    'https://github.com/truenas/openssl',
    'https://github.com/truenas/python',
    'https://github.com/truenas/util-linux',
}
ADDED_FOR_TRIXIE = {
    'truenas-openssl-provider-fips': 'https://github.com/truenas/openssl-fips',
    'truenas_pylibvirt': 'https://github.com/truenas/truenas_pylibvirt',
    'truenas_pynetif': 'https://github.com/truenas/truenas_pynetif',
    'truenas_pylibzfs': 'https://github.com/truenas/truenas_pylibzfs',
    'truenas_pykeyring': 'https://github.com/truenas/truenas_pykeyring',
    'truenas_pyos': 'https://github.com/truenas/truenas_pyos',
    'truenas_pwenc': 'https://github.com/truenas/truenas_pwenc',
    'truenas_scram': 'https://github.com/truenas/truenas_scram',
    'truenas_pypam': 'https://github.com/truenas/truenas_pypam',
    'pam_truenas': 'https://github.com/truenas/pam_truenas',
    'truenas_pyscstadmin': 'https://github.com/truenas/truenas_pyscstadmin',
    'truenas_spdk': 'https://github.com/truenas/truenas_spdk',
    'truenas_crypto_utils': 'https://github.com/truenas/truenas_crypto_utils',
    'truenas_connect_utils': 'https://github.com/truenas/truenas_connect_utils',
    'ipmctl': 'https://github.com/kilobyte/ipmctl',
}
# Sources TranscendNAS adds beyond the geNASis set.
ADDED_FOR_TRANSCENDNAS = {
    'transcend_raid': 'https://github.com/P1R4N351/transcend-raid',
}
ADDED_SOURCES = {**ADDED_FOR_TRIXIE, **ADDED_FOR_TRANSCENDNAS}


def git(source: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(source), *args], text=True).strip()


def require_retained_detached_head(source: Path, revision: str) -> None:
    """Avoid leaving an unpublished detached commit reachable only by reflog."""
    prefix = ['git', '-C', str(source)]
    if subprocess.run(prefix + ['symbolic-ref', '-q', 'HEAD'], capture_output=True).returncode == 0:
        return
    if subprocess.run(prefix + ['merge-base', '--is-ancestor', 'HEAD', revision],
                      capture_output=True).returncode == 0:
        return
    if git(source, 'for-each-ref', '--contains', 'HEAD', '--format=%(refname)', 'refs/heads'):
        return
    raise SystemExit(f'{source}: detached HEAD is not retained by a local branch or {revision}')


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


def read_build_sources() -> dict[str, tuple[str, str]]:
    entries = yaml.safe_load((ROOT / 'conf/build.manifest').read_text())['sources']
    if len(entries) != len({entry['name'] for entry in entries}):
        raise SystemExit('Duplicate build source name')
    return {entry['name']: (entry['repo'], entry['branch']) for entry in entries}


def source_revisions() -> list[tuple[str, Path, str, str]]:
    official = read_official()
    sources = read_build_sources()
    if not RETIRED_FOR_TRIXIE <= set(official):
        raise SystemExit('A retired Debian 12 source is absent from the shipped manifest')
    if any(url(repo) in RETIRED_FOR_TRIXIE for repo, _ in sources.values()):
        raise SystemExit('A retired Debian 12 source remains in the build manifest')
    used = {'https://github.com/truenas/truenas-build'}
    added = set()
    revisions = []
    for name, (repo, branch) in sources.items():
        if not re.fullmatch(r'[0-9a-f]{40}', branch):
            raise SystemExit(f'{name}: build manifest must select an exact commit')
        upstream = FORK_UPSTREAM.get(name, repo)
        prefix = official.get(url(upstream))
        if prefix is None:
            if url(ADDED_SOURCES.get(name, '')) != url(upstream):
                raise SystemExit(f'{name}: unapproved source beyond shipped 25.04.2.6')
            if not re.fullmatch(r'[0-9a-f]{40}', branch):
                raise SystemExit(f'{name}: added source must use an exact commit')
            revision = branch
            added.add(name)
        else:
            used.add(url(upstream))
        if name in LOCK:
            if url(repo) != url(LOCK[name]['repo']):
                raise SystemExit(f'{name}: manifest does not select locked fork')
            revision = LOCK[name]['commit']
            # Fork ancestry is checked separately by verify-fork-payload.py.
        elif prefix is not None:
            if url(repo) != url(upstream):
                raise SystemExit(f'{name}: source URL differs from shipped release')
            # The shipped manifest establishes source lineage, while this
            # build manifest selects the exact revision to compile.
            revision = branch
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
    if added != ADDED_SOURCES.keys():
        raise SystemExit(f'Source additions differ: {sorted(added ^ ADDED_SOURCES.keys())}')
    return revisions


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='check out the locked revisions')
    args = parser.parse_args()
    revisions = source_revisions()
    if args.apply:
        for name, source, _, resolved in revisions:
            if git(source, 'rev-parse', 'HEAD') != resolved:
                require_retained_detached_head(source, resolved)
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
