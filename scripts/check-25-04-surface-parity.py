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
import ast
import re
import subprocess
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_VERSIONS = ('v25_04_0', 'v25_04_1', 'v25_04_2')
RETIRED_SCHEMA_MODULES = {'k8s_to_docker'}
RETIRED_PLUGIN_PREFIX = 'src/middlewared/middlewared/plugins/kubernetes_to_docker/'
RETIRED_API_METHODS = {
    ('K8stoDockerMigrationService', 'list_backups'),
    ('K8stoDockerMigrationService', 'migrate'),
}
RETIRED_DATABASE_TABLES = {'services_kubernetes', 'system_failover', 'system_kmip'}


def enterprise_notice_paths(repo: Path, revision: str) -> set[str]:
    """Find upstream paths whose own notice disallows public redistribution."""
    result = git(
        repo, 'grep', '-l', '-e', 'LICENSE.IX', '-e', 'Enterprise License Agreement',
        revision, '--', 'src/middlewared/middlewared', 'src/freenas',
    )
    return {line.split(':', 1)[1] for line in result.splitlines()}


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


def api_symbols(repo: Path, revision: str, version: str) -> set[tuple[str, str]]:
    prefix = f'src/middlewared/middlewared/api/{version}/'
    paths = git(repo, 'ls-tree', '-r', '--name-only', revision, prefix).splitlines()
    symbols = set()
    for path in paths:
        if not path.endswith('.py') or Path(path).stem in RETIRED_SCHEMA_MODULES:
            continue
        module = ast.parse(git(repo, 'show', f'{revision}:{path}'), filename=path)
        for entry in module.body:
            if isinstance(entry, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.add((path.removeprefix(prefix), entry.name))
    return symbols


def plugin_api_methods(repo: Path, revision: str, excluded: set[str] | None = None) -> set[tuple[str, str]]:
    paths = git(
        repo, 'ls-tree', '-r', '--name-only', revision,
        'src/middlewared/middlewared/plugins',
    ).splitlines()
    methods = set()
    for path in paths:
        if not path.endswith('.py') or path in (excluded or set()):
            continue
        source = git(repo, 'show', f'{revision}:{path}')
        module = ast.parse(source, filename=path)
        for cls in module.body:
            if not isinstance(cls, ast.ClassDef):
                continue
            for method in cls.body:
                if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if any(
                    (isinstance(decorator, ast.Name) and decorator.id == 'api_method') or
                    (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name) and
                     decorator.func.id == 'api_method')
                    for decorator in method.decorator_list
                ):
                    methods.add((cls.name, method.name))
    return methods


def plugin_database_models(repo: Path, revision: str) -> dict[str, set[str]]:
    paths = git(
        repo, 'ls-tree', '-r', '--name-only', revision,
        'src/middlewared/middlewared/plugins',
    ).splitlines()
    tables = {}
    for path in paths:
        if not path.endswith('.py'):
            continue
        module = ast.parse(git(repo, 'show', f'{revision}:{path}'), filename=path)
        for cls in module.body:
            if not isinstance(cls, ast.ClassDef):
                continue
            fields = {}
            for entry in cls.body:
                if (isinstance(entry, ast.Assign) and len(entry.targets) == 1 and
                        isinstance(entry.targets[0], ast.Name)):
                    fields[entry.targets[0].id] = entry.value
            name = fields.get('__tablename__')
            if not isinstance(name, ast.Constant) or not isinstance(name.value, str):
                continue
            tables[name.value] = {
                field for field, value in fields.items()
                if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and
                    value.func.attr == 'Column')
            }
    return tables


def check(middleware: Path, webui: Path, lock_path: Path) -> None:
    lock = tomllib.loads(lock_path.read_text())
    ui_lock = lock['truenas_webui']
    middleware_lock = lock['truenas']
    enterprise_paths = enterprise_notice_paths(middleware, middleware_lock['baseline_commit'])
    selected_paths = set(git(middleware, 'ls-tree', '-r', '--name-only', middleware_lock['commit']).splitlines())
    retained_enterprise = enterprise_paths & selected_paths
    if retained_enterprise:
        raise SystemExit(f'Upstream Enterprise-noticed paths remain: {sorted(retained_enterprise)}')

    # KMIP backend and database are excluded; its orphaned page must not be exposed.
    retired_routes = {('src/app/pages/credentials/credentials.routes.ts', 'kmip')}
    selected_routes = ui_routes(webui, ui_lock['commit'])
    if retired_routes & selected_routes:
        raise SystemExit('Orphaned KMIP UI route remains without its backend')
    missing_routes = ui_routes(webui, ui_lock['baseline_commit']) - selected_routes - retired_routes
    if missing_routes:
        raise SystemExit(f'25.04 UI route entries disappeared: {sorted(missing_routes)}')

    for version in API_VERSIONS:
        baseline = api_modules(middleware, middleware_lock['baseline_commit'], version)
        selected = api_modules(middleware, middleware_lock['commit'], version)
        retired_modules = {
            Path(path).stem for path in enterprise_paths
            if path.startswith(f'src/middlewared/middlewared/api/{version}/')
        }
        missing = baseline - selected - RETIRED_SCHEMA_MODULES - retired_modules
        if missing:
            raise SystemExit(f'25.04 {version} API schema modules disappeared: {sorted(missing)}')
        missing_symbols = (
            api_symbols(middleware, middleware_lock['baseline_commit'], version) -
            api_symbols(middleware, middleware_lock['commit'], version)
        )
        missing_symbols = {
            item for item in missing_symbols
            if f'src/middlewared/middlewared/api/{version}/{item[0]}' not in enterprise_paths
        }
        if missing_symbols:
            raise SystemExit(f'25.04 {version} API schema symbols disappeared: {sorted(missing_symbols)}')

    baseline_methods = plugin_api_methods(middleware, middleware_lock['baseline_commit'], enterprise_paths)
    selected_methods = plugin_api_methods(middleware, middleware_lock['commit'])
    missing_methods = baseline_methods - selected_methods - RETIRED_API_METHODS
    if missing_methods:
        raise SystemExit(f'25.04 middleware API methods disappeared: {sorted(missing_methods)}')

    baseline_tables = plugin_database_models(middleware, middleware_lock['baseline_commit'])
    selected_tables = plugin_database_models(middleware, middleware_lock['commit'])
    missing_tables = baseline_tables.keys() - selected_tables.keys() - RETIRED_DATABASE_TABLES
    if missing_tables:
        raise SystemExit(f'25.04 database models disappeared: {sorted(missing_tables)}')
    missing_columns = {
        table: sorted(columns - selected_tables[table])
        for table, columns in baseline_tables.items()
        if table in selected_tables and columns - selected_tables[table]
    }
    if missing_columns:
        raise SystemExit(f'25.04 database columns disappeared: {missing_columns}')

    changed = git(
        middleware, 'diff', '--name-status', middleware_lock['baseline_commit'],
        middleware_lock['commit'], '--', 'src/middlewared/middlewared/plugins',
    ).splitlines()
    deleted = [line.split('\t', 1)[1] for line in changed if line.startswith('D\t')]
    retired_support = {
        'src/middlewared/middlewared/plugins/enclosure_/ses_enclosures2.py',
        'src/middlewared/middlewared/plugins/enclosure_/jbof_enclosures.py',
    }
    unexpected = [
        path for path in deleted
        if path not in enterprise_paths and path not in retired_support
        and not path.startswith('src/middlewared/middlewared/plugins/enclosure_/jbof/')
        and not path.startswith(RETIRED_PLUGIN_PREFIX)
    ]
    if unexpected:
        raise SystemExit(f'25.04 middleware plugins disappeared: {unexpected}')

    print(
        f'25.04 source surfaces retained: {len(ui_routes(webui, ui_lock["baseline_commit"]))} '
        f'UI routes, {len(API_VERSIONS)} API schema versions, '
        f'{len(baseline_methods) - len(RETIRED_API_METHODS)} middleware API methods, '
        f'{len(baseline_tables) - len(RETIRED_DATABASE_TABLES)} database tables; '
        f'{len(enterprise_paths)} Enterprise-noticed source paths excluded.'
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--middleware', type=Path, default=ROOT / 'sources/truenas')
    parser.add_argument('--webui', type=Path, default=ROOT / 'sources/truenas_webui')
    parser.add_argument('--lock', type=Path, default=ROOT / 'conf/fork-source-lock.toml')
    args = parser.parse_args()
    check(args.middleware, args.webui, args.lock)
