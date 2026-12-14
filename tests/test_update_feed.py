# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scale_build.exceptions import CallError
from scale_build.image import manifest


class UpdateFeedTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.release = root / 'release'
        self.update = root / 'update'
        self.release.mkdir()
        self.update.mkdir()
        (self.update / 'manifest.json').write_text(json.dumps({
            'version': '26.2.0', 'date': '2026-12-14T00:00:00Z',
        }))
        self.image = self.release / 'genasis-26.2.0.update'
        self.image.write_bytes(b'update-image')
        self.patches = [
            patch.object(manifest, 'RELEASE_DIR', str(self.release)),
            patch.object(manifest, 'UPDATE_DIR', str(self.update)),
            patch.object(manifest, 'RELEASE_MANIFEST', str(self.release / 'manifest.json')),
            patch.object(manifest, 'GENASIS_UPDATE_PROFILE', 'GENERAL'),
            patch.object(manifest, 'get_truenas_train', return_value='genasis-26.2-STABLE'),
        ]
        for setting in self.patches:
            setting.start()
            self.addCleanup(setting.stop)

    def generate(self):
        manifest.build_release_manifest(str(self.image), 'a' * 64)

    def test_feed_has_updater_layout_without_image_copy(self):
        self.generate()
        feed = self.release / 'feed'
        train = feed / 'genasis-26.2-STABLE'
        trains = json.loads((feed / 'trains.json').read_text())
        release = json.loads((train / 'manifest.json').read_text())
        self.assertEqual(trains['trains']['genasis-26.2-STABLE']['profile'], 'GENERAL')
        self.assertEqual(trains['trains']['genasis-26.2-STABLE']['description'], 'geNASis [release] [general]')
        self.assertEqual(release['profile'], 'GENERAL')
        self.assertEqual(release['filename'], self.image.name)
        self.assertEqual((train / self.image.name).read_bytes(), b'update-image')
        self.assertEqual(os.stat(train / self.image.name).st_ino, os.stat(self.image).st_ino)
        self.generate()
        self.assertFalse((self.release / '.genasis-feed-previous').exists())

    def test_unmanaged_feed_is_preserved(self):
        feed = self.release / 'feed'
        feed.mkdir()
        (feed / 'operator.txt').write_text('keep')
        with self.assertRaisesRegex(CallError, 'unmanaged feed'):
            self.generate()
        self.assertEqual((feed / 'operator.txt').read_text(), 'keep')

    def test_new_train_preserves_prior_generated_train_without_copying_image(self):
        self.generate()
        first = self.release / 'feed/genasis-26.2-STABLE'
        first_manifest = (first / 'manifest.json').read_bytes()
        first_inode = os.stat(first / self.image.name).st_ino
        second_image = self.release / 'genasis-26.3.0.update'
        second_image.write_bytes(b'next-update-image')
        (self.update / 'manifest.json').write_text(json.dumps({
            'version': '26.3.0', 'date': '2026-12-15T00:00:00Z',
        }))
        with patch.object(manifest, 'get_truenas_train', return_value='genasis-26.3-STABLE'):
            manifest.build_release_manifest(str(second_image), 'b' * 64)

        feed = self.release / 'feed'
        index = json.loads((feed / 'trains.json').read_text())
        self.assertEqual(set(index['trains']), {'genasis-26.2-STABLE', 'genasis-26.3-STABLE'})
        self.assertEqual((feed / 'genasis-26.2-STABLE/manifest.json').read_bytes(), first_manifest)
        self.assertEqual(os.stat(feed / 'genasis-26.2-STABLE' / self.image.name).st_ino, first_inode)
        self.assertEqual(os.stat(feed / 'genasis-26.3-STABLE' / second_image.name).st_ino,
                         os.stat(second_image).st_ino)

    def test_same_train_retains_release_history_and_eligible_profile(self):
        self.generate()
        old_image_inode = os.stat(self.image).st_ino
        next_image = self.release / 'genasis-26.2.1.update'
        next_image.write_bytes(b'next-update-image')
        (self.update / 'manifest.json').write_text(json.dumps({
            'version': '26.2.1', 'date': '2026-12-15T00:00:00Z',
        }))
        with patch.object(manifest, 'GENASIS_UPDATE_PROFILE', 'DEVELOPER'):
            manifest.build_release_manifest(str(next_image), 'b' * 64)

        feed = self.release / 'feed'
        train = feed / 'genasis-26.2-STABLE'
        releases = json.loads((train / 'releases.json').read_text())
        index = json.loads((feed / 'trains.json').read_text())
        self.assertEqual(set(releases), {'26.2.0', '26.2.1'})
        self.assertEqual(releases['26.2.0']['profile'], 'GENERAL')
        self.assertEqual(releases['26.2.1']['profile'], 'DEVELOPER')
        self.assertEqual(index['trains']['genasis-26.2-STABLE']['profile'], 'GENERAL')
        self.assertEqual(os.stat(train / self.image.name).st_ino, old_image_inode)
        self.assertEqual(json.loads((train / 'manifest.json').read_text())['version'], '26.2.1')

        # Rebuilding the same version replaces its image and release record.
        next_image.write_bytes(b'rebuilt-update-image')
        with patch.object(manifest, 'GENASIS_UPDATE_PROFILE', 'EARLY_ADOPTER'):
            manifest.build_release_manifest(str(next_image), 'c' * 64)
        releases = json.loads((train / 'releases.json').read_text())
        self.assertEqual(set(releases), {'26.2.0', '26.2.1'})
        self.assertEqual(releases['26.2.1']['profile'], 'EARLY_ADOPTER')
        self.assertEqual((train / next_image.name).read_bytes(), b'rebuilt-update-image')

    def test_old_single_manifest_feed_is_migrated_to_release_index(self):
        self.generate()
        train = self.release / 'feed/genasis-26.2-STABLE'
        (train / 'releases.json').unlink()
        next_image = self.release / 'genasis-26.2.1.update'
        next_image.write_bytes(b'next-update-image')
        (self.update / 'manifest.json').write_text(json.dumps({
            'version': '26.2.1', 'date': '2026-12-15T00:00:00Z',
        }))
        manifest.build_release_manifest(str(next_image), 'b' * 64)
        releases = json.loads((train / 'releases.json').read_text())
        self.assertEqual(set(releases), {'26.2.0', '26.2.1'})

    def test_symlink_inside_old_generated_feed_is_rejected_without_replacement(self):
        self.generate()
        feed = self.release / 'feed'
        image = feed / 'genasis-26.2-STABLE' / self.image.name
        image.unlink()
        image.symlink_to(self.image)
        original_index = (feed / 'trains.json').read_bytes()
        with self.assertRaisesRegex(CallError, 'unsafe generated update file'):
            self.generate()
        self.assertEqual((feed / 'trains.json').read_bytes(), original_index)
        self.assertTrue(image.is_symlink())

    def test_existing_feed_is_restored_if_install_fails(self):
        self.generate()
        original = (self.release / 'feed/trains.json').read_bytes()
        real_rename = os.rename

        def fail_install(source, target):
            if (str(source).startswith(str(self.release / '.genasis-feed-'))
                    and source != str(self.release / '.genasis-feed-previous')
                    and target == str(self.release / 'feed')):
                raise OSError('injected install failure')
            return real_rename(source, target)

        with patch.object(manifest.os, 'rename', side_effect=fail_install):
            with self.assertRaisesRegex(OSError, 'injected install failure'):
                self.generate()
        self.assertEqual((self.release / 'feed/trains.json').read_bytes(), original)
        self.assertFalse((self.release / '.genasis-feed-previous').exists())

    def test_unsafe_train_is_rejected_before_feed_change(self):
        with patch.object(manifest, 'get_truenas_train', return_value='../other'):
            with self.assertRaisesRegex(CallError, 'Invalid geNASis update train'):
                self.generate()
        self.assertFalse((self.release / 'feed').exists())


if __name__ == '__main__':
    unittest.main()
