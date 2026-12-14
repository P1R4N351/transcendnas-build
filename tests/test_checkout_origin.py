# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""Changing a source origin must preserve edits in an existing checkout."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from scale_build.exceptions import CallError
from scale_build.packages.git import GitPackageMixin


class TestCheckoutOrigin(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name, 'source')
        self.root.mkdir()
        self.git('init', '-q', '-b', 'main')
        self.git('remote', 'add', 'origin', 'https://example.com/old.git')
        self.file = self.root / 'file.txt'
        self.file.write_text('original')
        self.git('add', 'file.txt')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                 'commit', '-qm', 'initial')

        replacement = Path(self.temporary.name, 'replacement')
        replacement.mkdir()
        subprocess.run(['git', '-C', str(replacement), 'init', '-q', '-b', 'main'], check=True)
        (replacement / 'new.txt').write_text('new source')
        subprocess.run(['git', '-C', str(replacement), 'add', 'new.txt'], check=True)
        subprocess.run(['git', '-C', str(replacement), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.com', 'commit', '-qm', 'replacement'], check=True)

        self.source = GitPackageMixin()
        self.source.name = 'truenas_binaries'
        self.source.source_path = str(self.root)
        self.source.origin = str(replacement)
        self.source.branch = 'main'
        self.source.exists = True
        self.source.update_git_manifest = lambda: None

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), *args], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def test_tracked_edit_survives_origin_change(self):
        self.file.write_text('my edit')
        with self.assertRaises(CallError):
            self.source.checkout()
        self.assertEqual(self.file.read_text(), 'my edit')

    def test_untracked_file_survives_origin_change(self):
        extra = self.root / 'local-note.txt'
        extra.write_text('keep me')
        self.source.checkout()
        self.assertEqual((self.preserved() / 'local-note.txt').read_text(), 'keep me')
        self.assertEqual((self.root / 'new.txt').read_text(), 'new source')

    def preserved(self):
        retained = Path(self.temporary.name, 'source.preserved')
        self.assertTrue(retained.exists())
        return retained

    def test_second_origin_change_preserves_both_checkouts(self):
        self.source.checkout()
        old = self.preserved()
        self.source.origin = 'https://example.com/third.git'
        with self.assertRaisesRegex(CallError, 'already retained'):
            self.source.checkout()
        self.assertEqual((old / 'file.txt').read_text(), 'original')
        self.assertEqual((self.root / 'new.txt').read_text(), 'new source')

    def test_unpushed_branch_survives_origin_change(self):
        self.git('branch', 'unpublished')
        old_head = subprocess.check_output(['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip()
        self.source.checkout()
        retained = self.preserved()
        self.assertEqual(subprocess.check_output(
            ['git', '-C', str(retained), 'rev-parse', 'unpublished'], text=True).strip(), old_head)

    def test_unpushed_commit_survives_same_origin_update(self):
        upstream = Path(self.temporary.name, 'upstream.git')
        subprocess.run(['git', 'clone', '--bare', '-q', str(self.root), str(upstream)], check=True)
        self.git('remote', 'set-url', 'origin', str(upstream))
        self.source.origin = str(upstream)
        local = self.root / 'local-change.txt'
        local.write_text('unpublished')
        self.git('add', 'local-change.txt')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                 'commit', '-qm', 'unpublished local commit')
        old_head = subprocess.check_output(['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip()
        with self.assertRaises(CallError):
            self.source.checkout()
        self.assertEqual(subprocess.check_output(
            ['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip(), old_head)
        self.assertEqual(local.read_text(), 'unpublished')

    def test_exact_revision_refuses_to_strand_detached_commit(self):
        original = subprocess.check_output(
            ['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip()
        self.git('checkout', '--detach', '-q')
        detached = self.root / 'detached.txt'
        detached.write_text('unpublished')
        self.git('add', 'detached.txt')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                 'commit', '-qm', 'detached local commit')
        current = subprocess.check_output(
            ['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip()
        self.source.origin = 'https://example.com/old.git'
        self.source.branch = original
        with self.assertRaisesRegex(CallError, 'detached HEAD is not retained'):
            self.source.checkout()
        self.assertEqual(subprocess.check_output(
            ['git', '-C', str(self.root), 'rev-parse', 'HEAD'], text=True).strip(), current)
        self.assertEqual(detached.read_text(), 'unpublished')

    def test_ignored_file_survives_origin_change(self):
        self.git('config', 'core.excludesfile', '/dev/null')
        (self.root / '.gitignore').write_text('build-output/\n')
        self.git('add', '.gitignore')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                 'commit', '-qm', 'ignore build output')
        output = self.root / 'build-output' / 'artifact.deb'
        output.parent.mkdir()
        output.write_text('keep me')
        self.source.checkout()
        self.assertEqual((self.preserved() / 'build-output' / 'artifact.deb').read_text(), 'keep me')

    def test_ignored_submodule_file_survives_origin_change(self):
        seed = Path(self.temporary.name, 'seed')
        seed.mkdir()
        subprocess.run(['git', '-C', str(seed), 'init', '-q', '-b', 'main'], check=True)
        (seed / '.gitignore').write_text('build-output/\n')
        subprocess.run(['git', '-C', str(seed), 'add', '.gitignore'], check=True)
        subprocess.run([
            'git', '-C', str(seed), '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
            'commit', '-qm', 'ignore build output',
        ], check=True)
        self.git('-c', 'protocol.file.allow=always', 'submodule', 'add', '-q', str(seed), 'module')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                 'commit', '-qam', 'add module')
        output = self.root / 'module' / 'build-output' / 'artifact.deb'
        output.parent.mkdir()
        output.write_text('keep me')
        self.source.checkout()
        self.assertEqual((self.preserved() / 'module' / 'build-output' / 'artifact.deb').read_text(), 'keep me')


if __name__ == '__main__':
    unittest.main()
