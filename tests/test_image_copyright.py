# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""An update image must retain the package copyright records it installs."""

from pathlib import Path

import pytest

from scale_build.image import iso, update


def test_rootfs_cleanup_retains_package_copyright(tmp_path, monkeypatch):
    root = tmp_path / 'rootfs'
    (root / 'etc/ssh').mkdir(parents=True)
    notice = root / 'usr/share/doc/example/copyright'
    notice.parent.mkdir(parents=True)
    notice.write_text('Copyright and license terms')
    for name in ('var/cache/apt', 'var/lib/apt/lists', 'var/trash'):
        path = root / name
        path.mkdir(parents=True)
        (path / 'stale').write_text('remove')
    monkeypatch.setattr(update, 'CHROOT_BASEDIR', str(root))
    monkeypatch.setattr(update, 'get_manifest', lambda: {'base-prune': []})
    monkeypatch.setattr(update, 'run_in_chroot', lambda command: None)

    update.clean_rootfs()

    assert notice.read_text() == 'Copyright and license terms'
    assert not (root / 'var/cache/apt/stale').exists()
    assert 'usr/share/doc' not in iso.pruning_cd_basedir_contents()


def test_rootfs_cleanup_rejects_missing_copyrights(tmp_path, monkeypatch):
    root = tmp_path / 'rootfs'
    (root / 'etc/ssh').mkdir(parents=True)
    monkeypatch.setattr(update, 'CHROOT_BASEDIR', str(root))
    monkeypatch.setattr(update, 'get_manifest', lambda: {'base-prune': []})
    monkeypatch.setattr(update, 'run_in_chroot', lambda command: None)

    with pytest.raises(RuntimeError, match='no installed package copyright'):
        update.clean_rootfs()
