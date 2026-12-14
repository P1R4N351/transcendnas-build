# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""The notice gate must cover installed non-Python middleware assets."""

import subprocess
import sys
from pathlib import Path


CHECK = Path(__file__).resolve().parents[1] / 'scripts/check-middleware-notice-boundary.py'


def test_rejects_enterprise_notice_in_installed_template(tmp_path):
    middleware = tmp_path / 'src/middlewared/middlewared'
    template = middleware / 'etc_files/local/ssh/sshd_config.mako'
    template.parent.mkdir(parents=True)
    (middleware / '__init__.py').write_text('')
    template.write_text('LICENSE.IX\n')
    (tmp_path / 'src/freenas').mkdir()

    result = subprocess.run(
        [sys.executable, str(CHECK), '--source', str(tmp_path)],
        text=True, capture_output=True, check=False,
    )
    assert result.returncode != 0
    assert 'etc_files/local/ssh/sshd_config.mako' in result.stdout


def test_rejects_excluded_path_without_notice(tmp_path):
    middleware = tmp_path / 'src/middlewared/middlewared'
    plugin = middleware / 'plugins/kmip'
    plugin.mkdir(parents=True)
    (middleware / '__init__.py').write_text('')
    (plugin / 'update.py').write_text('def update():\n    return None\n')
    (tmp_path / 'src/freenas').mkdir()

    result = subprocess.run(
        [sys.executable, str(CHECK), '--source', str(tmp_path)],
        text=True, capture_output=True, check=False,
    )
    assert result.returncode != 0
    assert 'plugins/kmip/update.py' in result.stdout
