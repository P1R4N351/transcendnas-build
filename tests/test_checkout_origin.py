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

        self.source = GitPackageMixin()
        self.source.name = 'truenas_binaries'
        self.source.source_path = str(self.root)
        self.source.origin = 'https://example.com/new.git'
        self.source.branch = 'main'
        self.source.exists = True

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
        with self.assertRaises(CallError):
            self.source.checkout()
        self.assertEqual(extra.read_text(), 'keep me')

    def test_ignored_file_survives_origin_change(self):
        self.git('config', 'core.excludesfile', '/dev/null')
        (self.root / '.gitignore').write_text('build-output/\n')
        self.git('add', '.gitignore')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                 'commit', '-qm', 'ignore build output')
        output = self.root / 'build-output' / 'artifact.deb'
        output.parent.mkdir()
        output.write_text('keep me')
        with self.assertRaises(CallError):
            self.source.checkout()
        self.assertEqual(output.read_text(), 'keep me')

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
        with self.assertRaises(CallError):
            self.source.checkout()
        self.assertEqual(output.read_text(), 'keep me')


if __name__ == '__main__':
    unittest.main()
