<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Golden Gate build recipe

Golden Gate is an independent project. It is not affiliated with, endorsed by,
or supported by iXsystems or the official TrueNAS project. References to them
identify the upstream source. Any inherited TrueNAS or iXsystems branding in
the source, installer, or interface is temporary and pending removal; it does
not indicate an association with either organization.

Golden Gate is an experimental, public fork of the TrueNAS SCALE build recipe.
Its first candidate is based on the shipped 25.04.2.6 Fangtooth source. The
candidate is a source checkpoint, **not a qualified installer**. Read
[GOLDEN-GATE.md](GOLDEN-GATE.md) for its source lock, feature scope, pool
compatibility policy, and remaining release gates.

The separate [OpenZFS 2.3.9 candidate](OPENZFS-2.3.9.md) advances only the ZFS
source and modules. It has not been qualified or selected for a release.

The long term project goal is an independently buildable and maintained storage
appliance. This candidate still uses TrueNAS-hosted package repositories and
other upstream source repositories. Its installer, update, recovery, and pool
import paths have not passed an isolated boot test.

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
