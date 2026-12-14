# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""Applying a source lock must retain unpublished detached commits."""

import runpy
import subprocess
from pathlib import Path

import pytest


def git(source, *args):
    return subprocess.check_output(['git', '-C', str(source), *args], text=True).strip()


def test_apply_guard_keeps_unpublished_detached_commit(tmp_path):
    source = tmp_path / 'source'
    source.mkdir()
    subprocess.run(['git', '-C', str(source), 'init', '-q', '-b', 'main'], check=True)
    (source / 'source.txt').write_text('old')
    git(source, 'add', 'source.txt')
    git(source, '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
        'commit', '-qm', 'initial')
    old = git(source, 'rev-parse', 'HEAD')
    git(source, 'checkout', '--detach', '-q')
    (source / 'source.txt').write_text('new')
    git(source, 'add', 'source.txt')
    git(source, '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
        'commit', '-qm', 'unpublished')
    unpublished = git(source, 'rev-parse', 'HEAD')

    checker = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                 'scripts/check-source-revisions.py'))
    with pytest.raises(SystemExit, match='detached HEAD is not retained'):
        checker['require_retained_detached_head'](source, old)
    assert git(source, 'rev-parse', 'HEAD') == unpublished
    assert (source / 'source.txt').read_text() == 'new'
