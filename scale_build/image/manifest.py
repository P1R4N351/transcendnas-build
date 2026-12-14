# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

from datetime import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

from scale_build.exceptions import CallError
from scale_build.config import GENASIS_UPDATE_PROFILE, VALID_UPDATE_PROFILES
from scale_build.utils.manifest import get_truenas_train
from scale_build.utils.kernel import get_kernel_version
from scale_build.utils.paths import BUILDER_DIR, CHROOT_BASEDIR, RELEASE_DIR, UPDATE_DIR


RELEASE_MANIFEST = os.path.join(RELEASE_DIR, 'manifest.json')
FEED_TRAIN = re.compile(r'genasis-[0-9]+\.[0-9]+-[A-Za-z0-9_-]+\Z')


def stage_previous_feed(feed_dir, staged_feed, replacing_train):
    """Carry forward generated trains without duplicating their update images."""
    if os.path.islink(feed_dir) or not os.path.isfile(os.path.join(feed_dir, '.genasis-generated-feed')):
        raise CallError(f'Refusing to replace unmanaged feed directory: {feed_dir}')
    if any(os.path.islink(os.path.join(feed_dir, name)) for name in ('.genasis-generated-feed', 'trains.json')):
        raise CallError(f'Refusing unsafe generated update feed metadata: {feed_dir}')

    with open(os.path.join(feed_dir, 'trains.json')) as f:
        old_index = json.load(f)
    if not isinstance(old_index, dict):
        raise CallError('Refusing malformed generated update feed')
    old_trains = old_index.get('trains')
    if not isinstance(old_trains, dict) or not isinstance(old_index.get('trains_redirection'), dict):
        raise CallError('Refusing malformed generated update feed')

    expected = {'.genasis-generated-feed', 'trains.json', *old_trains}
    if set(os.listdir(feed_dir)) != expected:
        raise CallError('Refusing generated update feed with unexpected entries')
    for train, metadata in old_trains.items():
        if not FEED_TRAIN.fullmatch(train) or not isinstance(metadata, dict):
            raise CallError(f'Refusing malformed generated update train: {train!r}')
        source = os.path.join(feed_dir, train)
        if os.path.islink(source) or not os.path.isdir(source):
            raise CallError(f'Refusing unsafe generated update train: {train!r}')
        if os.path.islink(os.path.join(source, 'manifest.json')):
            raise CallError(f'Refusing unsafe generated update manifest: {train!r}')
        with open(os.path.join(source, 'manifest.json')) as f:
            release = json.load(f)
        if not isinstance(release, dict):
            raise CallError(f'Refusing malformed generated update manifest: {train!r}')
        filename = release.get('filename')
        if not isinstance(filename, str) or filename != os.path.basename(filename) or filename in ('', '.', '..'):
            raise CallError(f'Refusing unsafe generated update image name: {train!r}')
        if set(os.listdir(source)) != {'manifest.json', filename}:
            raise CallError(f'Refusing generated update train with unexpected entries: {train!r}')
        for name in ('manifest.json', filename):
            source_file = os.path.join(source, name)
            if os.path.islink(source_file) or not os.path.isfile(source_file):
                raise CallError(f'Refusing unsafe generated update file: {source_file!r}')
        if train == replacing_train:
            continue
        target = os.path.join(staged_feed, train)
        os.makedirs(target)
        for name in ('manifest.json', filename):
            source_file = os.path.join(source, name)
            os.link(source_file, os.path.join(target, name))

    return old_index


def get_version():
    with open(os.path.join(CHROOT_BASEDIR, 'etc/version')) as f:
        return f.read().strip()


def build_manifest():
    version = get_version()

    size = int(int(subprocess.run(
        ['du', '--block-size', '1', '-d', '0', '-x', CHROOT_BASEDIR],
        check=True, stdout=subprocess.PIPE, encoding='utf-8', errors='ignore',
    ).stdout.split()[0]) * 1.1)

    shutil.copytree(
        os.path.join(BUILDER_DIR, 'truenas_install'),
        os.path.join(UPDATE_DIR, 'truenas_install'),
    )

    checksums = {}
    for root, dirs, files in os.walk(UPDATE_DIR):
        for file in files:
            abspath = os.path.join(root, file)
            with open(abspath, 'rb') as f:
                # FIXME: before we release 25.04.0 proper, change this to sha256
                checksums[os.path.relpath(abspath, UPDATE_DIR)] = hashlib.file_digest(f, 'sha1').hexdigest()

    with open(os.path.join(UPDATE_DIR, 'manifest.json'), "w") as f:
        f.write(json.dumps({
            'date': datetime.utcnow().isoformat(),
            'version': version,
            'size': size,
            'checksums': checksums,
            'kernel_version': get_kernel_version(CHROOT_BASEDIR),
        }))

    return version


def build_release_manifest(update_file, update_file_checksum):
    if GENASIS_UPDATE_PROFILE not in VALID_UPDATE_PROFILES:
        raise CallError(f'Invalid geNASis update profile: {GENASIS_UPDATE_PROFILE!r}')
    train = get_truenas_train()
    if not FEED_TRAIN.fullmatch(train):
        raise CallError(f'Invalid geNASis update train: {train!r}')
    channel = train.rsplit('-', 1)[-1].upper()
    channel_label = 'release' if channel == 'STABLE' else 'nightly' if channel == 'NIGHTLIES' else 'prerelease'
    with open(os.path.join(UPDATE_DIR, 'manifest.json')) as f:
        manifest = json.load(f)

    with open(RELEASE_MANIFEST, 'w') as f:
        json.dump({
            'filename': os.path.basename(update_file),
            'version': manifest['version'],
            'profile': GENASIS_UPDATE_PROFILE,
            'date': manifest['date'],
            'changelog': '',
            'checksum': update_file_checksum,
            'filesize': os.path.getsize(update_file),
        }, f)

    feed_dir = os.path.join(RELEASE_DIR, 'feed')
    old_feed = os.path.join(RELEASE_DIR, '.genasis-feed-previous')
    if os.path.lexists(old_feed):
        raise CallError(f'Refusing to replace feed while previous feed remains: {old_feed}')
    staged_feed = tempfile.mkdtemp(prefix='.genasis-feed-', dir=RELEASE_DIR)
    try:
        had_feed = os.path.lexists(feed_dir)
        old_index = stage_previous_feed(feed_dir, staged_feed, train) if had_feed else {
            'trains': {}, 'trains_redirection': {},
        }
        train_dir = os.path.join(staged_feed, train)
        os.makedirs(train_dir)
        old_index['trains'][train] = {
            'description': f'geNASis [{channel_label}] [{GENASIS_UPDATE_PROFILE.lower().replace("_", " ")}]',
            'profile': GENASIS_UPDATE_PROFILE,
        }
        with open(os.path.join(staged_feed, 'trains.json'), 'w') as f:
            json.dump(old_index, f)
        shutil.copyfile(RELEASE_MANIFEST, os.path.join(train_dir, 'manifest.json'))
        # A hard link stages the complete feed without copying a multi-GB image.
        os.link(update_file, os.path.join(train_dir, os.path.basename(update_file)))
        with open(os.path.join(staged_feed, '.genasis-generated-feed'), 'w') as f:
            f.write('generated by scale-build\n')

        if had_feed:
            os.rename(feed_dir, old_feed)
        try:
            os.rename(staged_feed, feed_dir)
        except Exception:
            if had_feed:
                os.rename(old_feed, feed_dir)
            raise
        if had_feed:
            shutil.rmtree(old_feed)
    finally:
        if os.path.exists(staged_feed):
            shutil.rmtree(staged_feed)


def get_image_version(vendor=None):
    if not os.path.exists(RELEASE_MANIFEST):
        raise CallError(f'{RELEASE_MANIFEST!r} does not exist')

    with open(RELEASE_MANIFEST) as f:
        vendor = f'-{vendor}' if vendor else ''
        return f"{json.load(f)['version']}{vendor}"


def update_file_path(version=None):
    return os.path.join(RELEASE_DIR, f'genasis-{version or get_image_version()}.update')


def iso_file_path(version=None):
    return os.path.join(RELEASE_DIR, f'genasis-{version or get_image_version()}.iso')


def update_file_checksum_path(version=None):
    return f'{update_file_path(version)}.sha256'
