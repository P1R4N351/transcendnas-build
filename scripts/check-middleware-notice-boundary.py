# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
"""Reject a public image while middleware packages separately marked Python."""

import argparse
from pathlib import Path


MARKERS = ('LICENSE.IX', 'Enterprise License Agreement')


def packaged_python(root):
    for path in root.rglob('*.py'):
        parent = path.parent
        while parent != root:
            if not (parent / '__init__.py').is_file():
                break
            parent = parent.parent
        else:
            yield path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--source', type=Path,
        default=Path(__file__).resolve().parents[1] / 'sources' / 'truenas',
        help='checked-out middleware repository',
    )
    args = parser.parse_args()
    root = args.source / 'src' / 'middlewared' / 'middlewared'
    if not (root / '__init__.py').is_file():
        parser.error(f'middleware source checkout is missing: {root}')

    marked = sorted(
        path.relative_to(root).as_posix()
        for path in packaged_python(root)
        if any(marker in path.read_text(errors='replace') for marker in MARKERS)
    )
    if marked:
        print(f'{len(marked)} package Python files retain separate Enterprise notices:')
        for path in marked:
            print(f'  {path}')
        raise SystemExit('Public image requires a reviewed replacement or exclusion of these files.')
    print('No package Python file carries a separate Enterprise notice.')


if __name__ == '__main__':
    main()
