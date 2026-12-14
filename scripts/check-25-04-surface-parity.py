#!/usr/bin/env python3
# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""Check source-level 25.04 UI and API surfaces before a build.

This catches deleted routes and API modules. It does not establish runtime
behavior, physical hardware support, or legal clearance for image contents.
"""

import argparse
import re
import subprocess
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_VERSIONS = ('v25_04_0', 'v25_04_1', 'v25_04_2')
RETIRED_SCHEMA_MODULES = {'k8s_to_docker'}
RETIRED_PLUGIN_PREFIX = 'src/middlewared/middlewared/plugins/kubernetes_to_docker/'


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True)


def ui_routes(repo: Path, revision: str) -> set[tuple[str, str]]:
    paths = git(repo, 'ls-tree', '-r', '--name-only', revision, 'src/app').splitlines()
    routes = set()
    for path in paths:
        if path.endswith('.routes.ts'):
            source = git(repo, 'show', f'{revision}:{path}')
            routes.update(
                (path, value) for value in re.findall(r"\bpath\s*:\s*['\"]([^'\"]*)['\"]", source)
            )
    return routes


def api_modules(repo: Path, revision: str, version: str) -> set[str]:
    path = f'src/middlewared/middlewared/api/{version}/__init__.py'
    source = git(repo, 'show', f'{revision}:{path}')
    return set(re.findall(r'^from \.([A-Za-z0-9_]+) import \*', source, re.MULTILINE))


def check(middleware: Path, webui: Path, lock_path: Path) -> None:
    lock = tomllib.loads(lock_path.read_text())
    ui_lock = lock['truenas_webui']
    middleware_lock = lock['truenas']

    missing_routes = ui_routes(webui, ui_lock['baseline_commit']) - ui_routes(webui, ui_lock['commit'])
    if missing_routes:
        raise SystemExit(f'25.04 UI route entries disappeared: {sorted(missing_routes)}')

    for version in API_VERSIONS:
        baseline = api_modules(middleware, middleware_lock['baseline_commit'], version)
        selected = api_modules(middleware, middleware_lock['commit'], version)
        missing = baseline - selected - RETIRED_SCHEMA_MODULES
        if missing:
            raise SystemExit(f'25.04 {version} API schema modules disappeared: {sorted(missing)}')

    changed = git(
        middleware, 'diff', '--name-status', middleware_lock['baseline_commit'],
        middleware_lock['commit'], '--', 'src/middlewared/middlewared/plugins',
    ).splitlines()
    deleted = [line.split('\t', 1)[1] for line in changed if line.startswith('D\t')]
    unexpected = [path for path in deleted if not path.startswith(RETIRED_PLUGIN_PREFIX)]
    if unexpected:
        raise SystemExit(f'25.04 middleware plugins disappeared: {unexpected}')

    print(
        f'25.04 source surfaces retained: {len(ui_routes(webui, ui_lock["baseline_commit"]))} '
        f'UI routes, {len(API_VERSIONS)} API schema versions; '
        f'{len(deleted)} approved Kubernetes migration plugin files retired.'
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--middleware', type=Path, default=ROOT / 'sources/truenas')
    parser.add_argument('--webui', type=Path, default=ROOT / 'sources/truenas_webui')
    parser.add_argument('--lock', type=Path, default=ROOT / 'conf/fork-source-lock.toml')
    args = parser.parse_args()
    check(args.middleware, args.webui, args.lock)
