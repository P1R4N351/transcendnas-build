<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Golden Gate build recipe

Golden Gate is an experimental, public fork of the TrueNAS SCALE build recipe.
Its first candidate is based on the shipped 25.04.2.6 Fangtooth source. The
candidate is a source checkpoint, **not a qualified installer**. Read
[GOLDEN-GATE.md](GOLDEN-GATE.md) for its source lock, feature scope, pool
compatibility policy, and remaining release gates.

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
make packages
make update
make iso
```

`make checkout` pins all 40 package sources to the release manifest and fork
lock. The verification targets are also prerequisites of the package build.
The source and build checks do not establish a bootable or safe-to-deploy ISO.
