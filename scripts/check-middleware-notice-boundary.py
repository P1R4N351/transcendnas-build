# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
"""Reject a public image while installed middleware files carry Enterprise notices."""

import argparse
from itertools import chain
from pathlib import Path


MARKERS = ('LICENSE.IX', 'Enterprise License Agreement')
EXCLUDED_PATHS = Path(__file__).resolve().parents[1] / 'conf' / 'excluded-middleware-paths.txt'


def excluded_paths(source):
    """Check the original separately licensed paths even if their notices disappear."""
    if not EXCLUDED_PATHS.is_file():
        raise SystemExit(f'Missing source exclusion list: {EXCLUDED_PATHS}')
    paths = [line.strip() for line in EXCLUDED_PATHS.read_text().splitlines()
             if line.strip() and not line.startswith('#')]
    invalid = [path for path in paths if not path.startswith(('src/middlewared/', 'src/freenas/'))
               or '..' in Path(path).parts]
    if invalid:
        raise SystemExit(f'Invalid source exclusion path: {invalid[0]}')
    return sorted(path for path in paths if (source / path).exists() or (source / path).is_symlink())


def packaged_python(root):
    for path in root.rglob('*.py'):
        parent = path.parent
        while parent != root:
            if not (parent / '__init__.py').is_file():
                break
            parent = parent.parent
        else:
            yield path


def packaged_data(root):
    # Match middlewared/setup.py's package_data directories and alembic.ini.
    for name in ('alembic', 'assets', 'etc_files', 'migration'):
        yield from (path for path in (root / name).rglob('*') if path.is_file())
    yield root / 'alembic.ini'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--source', type=Path,
        default=Path(__file__).resolve().parents[1] / 'sources' / 'truenas',
        help='checked-out middleware repository',
    )
    args = parser.parse_args()
    middleware_root = args.source / 'src' / 'middlewared' / 'middlewared'
    files_root = args.source / 'src' / 'freenas'
    if not (middleware_root / '__init__.py').is_file() or not files_root.is_dir():
        parser.error(f'middleware package or installed files are missing: {args.source}')

    retained = excluded_paths(args.source)
    if retained:
        print(f'{len(retained)} excluded middleware source paths remain:')
        for path in retained:
            print(f'  {path}')
        raise SystemExit('Remove or replace these paths before packaging.')

    marked = sorted(
        path.relative_to(args.source).as_posix()
        for path in chain(
            packaged_python(middleware_root),
            packaged_data(middleware_root),
            (entry for entry in files_root.rglob('*') if entry.is_file()),
        )
        if path.is_file() and any(marker in path.read_text(errors='replace') for marker in MARKERS)
    )
    if marked:
        print(f'{len(marked)} installed source files retain separate Enterprise notices:')
        for path in marked:
            print(f'  {path}')
        raise SystemExit('Public image requires a reviewed replacement or exclusion of these files.')
    print('No installed middleware file carries a separate Enterprise notice.')


if __name__ == '__main__':
    main()
