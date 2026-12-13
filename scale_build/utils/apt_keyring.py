# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

import hashlib
import os

from scale_build.exceptions import CallError


def keyring_filename(key, apt_repos):
    """Give each distinct repository key a stable, collision-free filename."""
    if not key:
        raise CallError('APT repository key path is empty')

    key_id = os.path.normpath(key)
    basename = os.path.basename(key_id)
    if not basename:
        raise CallError(f'APT repository key path has no filename: {key!r}')

    archive_key = apt_repos['key']
    keys = {os.path.normpath(archive_key)}
    keys.update(os.path.normpath(repo.get('key') or archive_key) for repo in apt_repos['additional'])
    if sum(os.path.basename(other) == basename for other in keys) == 1:
        return basename

    stem, extension = os.path.splitext(basename)
    digest = hashlib.sha256(key_id.encode()).hexdigest()[:12]
    return f'{stem}-{digest}{extension}'
