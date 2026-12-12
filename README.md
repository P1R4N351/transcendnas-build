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
The `26.0.0` source-only release is based on the shipped 25.04.2.6 Fangtooth
source, with its legacy NVIDIA extension removed. The `26.0.1` source branch
adds a pinned Linux 6.12.33 kernel and the 25.10 NVIDIA open-module build path.
Neither is a qualified installer. Read
[GOLDEN-GATE.md](GOLDEN-GATE.md) for its source lock, feature scope, pool
compatibility policy, and remaining release gates.

The long term project goal is an independently buildable and maintained storage
appliance. This candidate still uses TrueNAS-hosted package repositories and
other upstream source repositories. Its installer, update, recovery, and pool
import paths have not passed an isolated boot test.

## Nextcloud integration

[Bridgette](https://github.com/pi0n00r/bridgette-app) lets an AI assistant
work with your Nextcloud files, contacts, calendars, tasks, notes, and Deck
boards. It can preserve a contact's photo, complete one recurring task without
changing the series, and check a complete folder or board.

- **[Bridgette App](https://apps.nextcloud.com/apps/bridgette)** suits most
  people who already use Nextcloud Assistant. It runs inside Nextcloud, so a
  separate MCP server is usually more than they need.
- **[Bridgette 1.12.x](https://github.com/pi0n00r/nextcloud-mcp-server/releases/tag/v1.12.20)**
  is the stable standalone line for an assistant connecting from outside
  Nextcloud.
- **[Bridgette 2.x](https://github.com/pi0n00r/nextcloud-mcp-server/releases/tag/v2.13.0)**
  is the current standalone line with newer capabilities.

The standalone lines offer **Personal Edition (PE)** for one person's account
and **Multi-user Edition (MU)** for a household or team whose members use
separate accounts. MU in the current 2.x line is community supported. Golden
Gate does not install Nextcloud or Bridgette.

On a fresh Golden Gate installation, **Optimize for Nextcloud** is an optional
choice that defaults to **No**. If Nextcloud owns a user's home folder, SSH
can reject keys under its normal ownership checks. Choosing this option sets
`StrictModes no` so key sign-in can work in that arrangement; it relaxes SSH's
ownership checks and should be selected deliberately. Scripted installs can
use `--nextcloud`. Golden Gate's NFS defaults are independent of this choice
and apply to every installation.

## Build environment

The upstream framework specifies a Debian host with at least 20 GB RAM and
15 GB free disk, with these prerequisites:

```sh
sudo apt install build-essential debootstrap git python3-pip python3-venv \
  squashfs-tools unzip libjson-perl rsync libarchive-tools
```

Build on an isolated host with enough additional space for the source checkouts
and package cache. The candidate build version defaults to
`26.0.2-GoldenGate.1` on the 26.0.2 integration branch.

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
