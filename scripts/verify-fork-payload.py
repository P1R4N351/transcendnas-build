# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""Check the pinned source and required configuration surfaces before package builds."""

import sqlite3
import subprocess
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCK = tomllib.loads((ROOT / 'conf/fork-source-lock.toml').read_text())
MANIFEST = (ROOT / 'conf/build.manifest').read_text()
SOURCES = MANIFEST.split('\nsources:\n', 1)[1]


def check_manifest(name: str) -> None:
    block = SOURCES.split(f'- name: {name}\n', 1)
    if len(block) != 2:
        raise SystemExit(f'{name}: missing build manifest source entry')
    entry = block[1].split('\n- name:', 1)[0]
    for key in ('repo', 'branch'):
        if f'  {key}: {LOCK[name][key]}\n' not in entry + '\n':
            raise SystemExit(f'{name}: {key} differs from source lock')


def check_commit(name: str) -> Path:
    check_manifest(name)
    source = ROOT / 'sources' / name
    if not source.is_dir():
        raise SystemExit(f'Missing {source}; run make checkout first')
    actual = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    expected = LOCK[name]['commit']
    if actual != expected:
        raise SystemExit(f'{name}: expected {expected}, found {actual}')
    origin = subprocess.check_output(['git', '-C', str(source), 'remote', 'get-url', 'origin'], text=True).strip()
    if origin.removesuffix('.git') != LOCK[name]['repo']:
        raise SystemExit(f'{name}: unexpected source origin {origin}')
    return source


middleware = check_commit('truenas')
webui = check_commit('truenas_webui')

seed = middleware / 'src/middlewared/middlewared/alembic/initial.sql'
db = sqlite3.connect(':memory:')
db.executescript(seed.read_text())
ssh = db.execute('SELECT ssh_options FROM services_ssh').fetchone()[0]
nfs = db.execute('''
    SELECT nfs_srv_allow_nonroot, nfs_srv_v4, nfs_srv_mountd_port,
           nfs_srv_rpcstatd_port, nfs_srv_rpclockd_port, nfs_srv_mountd_log
    FROM services_nfs
''').fetchone()
if ssh != 'StrictModes no' or nfs != (1, 1, 892, 662, 4045, 'False'):
    raise SystemExit(f'Unexpected factory SSH/NFS defaults: {ssh!r}, {nfs!r}')

renderer = middleware / 'src/middlewared/middlewared/etc_files/local/ssh/sshd_config.mako'
if 'StrictModes no' not in renderer.read_text():
    raise SystemExit('Persistent SSH renderer default missing')

ui = webui / 'src/app/pages'
required = [
    ui / 'credentials/certificates-dash/certificate-authority-list/certificate-authority-list.component.ts',
    ui / 'credentials/certificates-dash/certificate-authority-add/certificate-authority-add.component.ts',
    ui / 'system/advanced/self-encrypting-drive/self-encrypting-drive-form/self-encrypting-drive-form.component.ts',
    ui / 'services/components/service-ssh/service-ssh.component.html',
    ui / 'services/components/service-smb/service-smb.component.html',
    ui / 'sharing/nfs/nfs-form/nfs-form.component.html',
    ui / 'sharing/smb/smb-form/smb-form.component.html',
    ui / 'apps/components/catalog-settings/apps-settings.component.html',
    ui / 'vm/vm-list/vm-list.component.html',
    ui / 'data-protection/cloudsync/cloudsync-list/cloudsync-list.component.html',
]
for path in required:
    if not path.is_file():
        raise SystemExit(f'Missing UI feature: {path.relative_to(webui)}')
dashboard = (ui / 'credentials/certificates-dash/certificates-dash.component.html').read_text()
if '<ix-certificate-authority-list' not in dashboard:
    raise SystemExit('Certificate Authority list is not wired into credentials UI')
ca_ui = ''.join(path.read_text() for path in (
    ui / 'credentials/certificates-dash/certificate-authority-list/certificate-authority-list.component.ts',
    ui / 'credentials/certificates-dash/certificate-authority-add/certificate-authority-add.component.ts',
    ui / 'credentials/certificates-dash/certificate-authority-edit/certificate-authority-edit.component.ts',
    ui / 'credentials/certificates-dash/sign-csr-dialog/sign-csr-dialog.component.ts',
))
for method in ('query', 'create', 'update', 'delete'):
    if f'certificateauthority.{method}' not in ca_ui:
        raise SystemExit(f'Certificate Authority {method} UI operation missing')
if 'certificateauthority.ca_sign_csr' not in ca_ui:
    raise SystemExit('Certificate Authority sign-CSR UI operation missing')
advanced = (ui / 'system/advanced/advanced-settings.component.html').read_text()
if '<ix-self-encrypting-drive-card' not in advanced:
    raise SystemExit('SED card is not wired into advanced settings UI')
ssh_ui = (ui / 'services/components/service-ssh/service-ssh.component.html').read_text()
if 'formControlName="options"' not in ssh_ui:
    raise SystemExit('SSH auxiliary parameter UI missing')
nfs_ui = ui / 'services/components/service-nfs/service-nfs.component.html'
html = nfs_ui.read_text()
for field in ('servers_auto', 'protocols', 'allow_nonroot', 'mountd_port',
              'rpcstatd_port', 'rpclockd_port', 'mountd_log', 'statd_lockd_log'):
    if f'formControlName="{field}"' not in html:
        raise SystemExit(f'NFS {field} control missing from UI')

print('Fork source and factory payload checks passed')
