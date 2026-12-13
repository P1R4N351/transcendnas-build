# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

import os
import tempfile
import unittest

from unittest.mock import patch

from scale_build import extensions
from scale_build.exceptions import CallError
from scale_build.image import update
from scale_build.utils.apt_keyring import keyring_filename


class TestAptKeyrings(unittest.TestCase):
    def test_distinct_keys_with_same_basename_get_distinct_sources(self):
        repos = {
            'key': '/usr/share/keyrings/archive.gpg',
            'url': 'https://example.invalid/debian',
            'distribution': 'trixie',
            'components': 'main',
            'additional': [
                {'key': 'keys/archive.gpg', 'url': 'https://example.invalid/vendor',
                 'distribution': 'stable', 'component': 'main'},
                {'key': '', 'url': 'https://example.invalid/fallback',
                 'distribution': 'stable', 'component': 'main'},
            ],
        }
        archive = keyring_filename(repos['key'], repos)
        vendor = keyring_filename(repos['additional'][0]['key'], repos)
        self.assertNotEqual(archive, vendor)
        with patch.object(update, 'get_apt_repos', return_value=repos):
            sources = update.get_apt_sources()
        self.assertIn(f'/etc/apt/keyrings/{archive}', sources[0])
        self.assertIn(f'/etc/apt/keyrings/{vendor}', sources[1])
        self.assertIn(f'/etc/apt/keyrings/{archive}', sources[2])


class TestExtensionCleanup(unittest.TestCase):
    def test_sys_mount_failure_unmounts_proc(self):
        with tempfile.TemporaryDirectory() as root:
            chroot = os.path.join(root, 'chroot')
            calls = []

            def run(command, **kwargs):
                calls.append(command)
                if command[:2] == ['mount', 'sysfs']:
                    raise CallError('sysfs mount failed')

            extension = extensions.Extension('base.squashfs', root, chroot)
            with patch.object(extensions, 'run', side_effect=run):
                with self.assertRaisesRegex(CallError, 'sysfs mount failed'):
                    extension.build('test', os.path.join(root, 'test.raw'))
            self.assertIn(['umount', os.path.join(chroot, 'proc')], calls)


if __name__ == '__main__':
    unittest.main()
