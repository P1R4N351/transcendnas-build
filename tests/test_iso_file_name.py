# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""The ISO and its checksum carry the image version once, under the TranscendNAS name."""

import json

from scale_build.image import manifest


def test_iso_file_path_uses_the_release_version_once(tmp_path, monkeypatch):
    release = tmp_path / 'release'
    release.mkdir()
    (release / 'manifest.json').write_text(json.dumps({'version': '26.1.2-TranscendNAS'}))
    monkeypatch.setattr(manifest, 'RELEASE_DIR', str(release))
    monkeypatch.setattr(manifest, 'RELEASE_MANIFEST', str(release / 'manifest.json'))

    assert manifest.iso_file_path() == str(release / 'TranscendNAS-26.1.2-TranscendNAS.iso')
    assert manifest.iso_file_path('1.0') == str(release / 'TranscendNAS-1.0.iso')
    assert manifest.update_file_path() == str(release / 'TrueNAS-SCALE-26.1.2-TranscendNAS.update')
