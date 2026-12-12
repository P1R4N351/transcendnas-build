<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# geNASis — Golden Gate build recipe

This is the build-recipe component of [geNASis](https://github.com/pi0n00r/genasis).
The project entry point pins this recipe at an exact commit.

geNASis is an independent project. It is not affiliated with, endorsed by,
or supported by iXsystems or the official TrueNAS project. References to them
identify the upstream source. Any inherited TrueNAS or iXsystems branding in
the source, installer, or interface is temporary and pending removal; it does
not indicate an association with either organization.

Golden Gate is geNASis's first experimental build line. Its candidate is based
on the shipped 25.04.2.6 Fangtooth source and is a source checkpoint,
**not a qualified installer**. Read
[GOLDEN-GATE.md](GOLDEN-GATE.md) for its source lock, feature scope, pool
compatibility policy, and remaining release gates.

The long term project goal is an independently buildable and maintained storage
appliance. This candidate still uses TrueNAS-hosted package repositories and
other upstream source repositories. Its installer, update, recovery, and pool
import paths have not passed an isolated boot test.

## Nextcloud integration

Want your AI assistant to do more with Nextcloud? [Bridgette](https://github.com/pi0n00r/bridgette-app)
helps it work with your files, contacts, calendars, tasks, shared notes, and
Deck boards. Pick the version that fits how you use Nextcloud:

- **[Bridgette App](https://apps.nextcloud.com/apps/bridgette)** is for most
  people who already use Nextcloud Assistant. It runs inside Nextcloud, so a
  separate, full-blown Bridgette server would be overkill.
- **[Bridgette 1.12.x](https://github.com/pi0n00r/nextcloud-mcp-server/releases/tag/v1.12.20)**
  is the stable standalone line for people who want to connect an AI assistant
  outside Nextcloud and prefer an established version.
- **[Bridgette 2.x](https://github.com/pi0n00r/nextcloud-mcp-server/releases/tag/v2.13.0)**
  is the current standalone line for people who want the latest Bridgette
  features.

Both standalone lines offer **Personal Edition (PE)** for one person's
Nextcloud account and **Multi-user Edition (MU)** for a household or team where
each person uses their own account. MU in the current 2.x line is
community-supported.

Golden Gate also offers **Optimize for Nextcloud** during a fresh install. If
Nextcloud owns the folder above a user's SSH keys, normal ownership checks can
prevent key sign-in. Choosing this option relaxes those checks so the keys can
work. The choice defaults to **No** and is also available as `--nextcloud` for
scripted installs. It does not install Bridgette or Nextcloud. Golden Gate's
NFS defaults apply to every install, regardless of this choice.

## Build environment

The upstream framework specifies a Debian host with at least 20 GB RAM and
15 GB free disk, with these prerequisites:

```sh
sudo apt install build-essential debootstrap git python3-pip python3-venv \
  squashfs-tools unzip libjson-perl rsync libarchive-tools
```

Build on an isolated host with enough additional space for the source checkouts
and package cache. The candidate build version defaults to
`25.04.2.6-GoldenGate.1`.

```sh
make checkout
make verify_fork_payload
make verify_source_revisions
sudo env PARALLEL_BUILDS=1 make packages
sudo make update
sudo make iso
```

`make checkout` pins all 40 package sources to the release manifest and fork
lock. The verification targets are also prerequisites of the package build.
Package, update, and ISO targets require root; the pinned fork URLs are accepted
only when they match `conf/fork-source-lock.toml`. The single-package setting
limits memory use on a 20 GB builder.
The source and build checks do not establish a bootable or safe-to-deploy ISO.

## License scope

The inherited build recipe remains under its existing GPLv3 terms in
[LICENSE](LICENSE). The fleet-authored source locks, verification scripts,
tests, and Golden Gate records carry AGPL-3.0-or-later notices; the license
text is in [LICENSES/AGPL-3.0.txt](LICENSES/AGPL-3.0.txt). Files adapted from
upstream retain their existing terms. Sources fetched by this recipe have
their own licenses.
