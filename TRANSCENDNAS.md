<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=MPL-2.0
AI-NOTICE:Project=TranscendNAS
AI-NOTICE:Repository=https://github.com/P1R4N351/transcendnas-build
-->

# TranscendNAS build record

TranscendNAS builds on the geNASis Golden Gate 26.1.2 recipe (TrueNAS
Community Edition 25.04.2.6 source lineage) and adds TranscendRAID pools:
drives of any size, cut into zones, each zone a Linux md RAID array, one
Btrfs filesystem across them, managed by the middleware.

| Change | Where |
| --- | --- |
| Linux md RAID1 and RAID456 as modules. `truenas.config` sets `CONFIG_MD=n`; one more `merge_config.sh` step, after the production or debug fragment, turns md back on and keeps device-mapper, bcache, RAID0, RAID10 and md-cluster off. | `conf/build.manifest`, `kernel` and `kernel-dbg` |
| `btrfs-progs` and `transcend-raid` in the base system. `mdadm` was already a middleware dependency. | `conf/build.manifest`, `base-packages` |
| `transcend_raid` source: the TranscendRAID engine as a Debian package. | `conf/build.manifest`, `sources`; `scripts/check-source-revisions.py`, `ADDED_FOR_TRANSCENDNAS` |
| Middleware from the TranscendNAS fork, with its changed paths in the source lock. | `conf/build.manifest`, `conf/fork-source-lock.toml` |
| Web UI from the TranscendNAS fork: Storage > TranscendRAID (pools, creation with a zone plan preview, disk and maintenance jobs, alerts; TranscendRAID members marked in the disk lists) and TranscendNAS as the product name, logos and favicons. | `conf/build.manifest`, `conf/fork-source-lock.toml` |
| Installer from the TranscendNAS fork: its last hard-coded product strings (the boot pool warning and its title, the package description) name the build vendor. | `conf/build.manifest`, `conf/fork-source-lock.toml` |
| Version `26.1.2-TranscendNAS`, vendor `TranscendNAS`, ISO named `TranscendNAS-<version>.iso`. | `Makefile`, `scale_build/image/iso.py` |

TranscendRAID keeps pool state in `/data/subsystems/transcendraid`. The
installer copies `/data` into each new boot environment, so pools survive
upgrades without further changes to `truenas_install`.

## Verification done for this revision

- The kernel and kernel-dbg configuration commands, run as scale-build runs
  them (`/bin/bash -c "<entry>"` through a shell) on the pinned kernel source,
  produce `CONFIG_MD=y`, `CONFIG_BLK_DEV_MD=m`, `CONFIG_MD_RAID1=m`,
  `CONFIG_MD_RAID456=m` and `CONFIG_BTRFS_FS=m`, with device-mapper and the
  other md personalities unset. The same check run on the unmodified geNASis
  recipe reports `CONFIG_MD` unset, so it can fail. `drivers/md` (md-mod,
  raid1, raid456) and `crypto/async_tx` compile as modules from that
  configuration, vermagic `6.12.113-production+truenas`. modpost ran with
  `KBUILD_MODPOST_WARN=1`, because a configuration-only tree has no `vmlinux`
  symbol table.
- The middleware lock's `modified_paths` equals `git diff --name-only`
  between the locked baseline and the TranscendNAS middleware commit.
- `transcend-raid` builds with `dpkg-buildpackage -b` on Debian 13 and runs
  its test suite during the build.
- The web UI and installer locks' `modified_paths` equal `git diff --name-only`
  from their locked baselines (272 and 10 paths, no deletions, the same with
  rename detection off); with one path dropped the check fails and names it.
- Web UI fork: `yarn run build:prod:aot` passes; 870 tests in the 194 suites
  around the changed files pass; a mutation check of the TranscendRAID tests
  caught 7 of 7 arms.

## Appliance exercise

The geNASis 26.1.2 ISO (SHA-256 checked) was installed in a throwaway VM,
then given the TranscendNAS pieces: the `transcend-raid` 0.1.1 package, the
TranscendNAS middleware files, and md modules compiled from the pinned
kernel source against that appliance's own kernel headers. On the
unmodified appliance `modprobe md_mod` failed; Btrfs loaded.

Through the middleware API, on 2, 4, 4 and 8 GB disks: plan; create an SDR
pool (10,628,366,336 bytes protected, 4 GiB unprotected); add an 8 GB disk
(19,172,163,584 bytes protected, none unprotected); hot-unplug a member, after
which the monitor timer re-protected the pool on the survivors without any
call; replace a drive; remove a drive; a second hot-unplug with the timer
stopped raised the degraded alert, and the reprotect job restored protection;
re-add a released drive; convert SDR to DDR online (RAID6 and three-way RAID1
zones). A 64 MiB file kept its SHA-256 through every step. An NFS share on the
pool was exported and read back over NFSv4 with a matching SHA-256, before and
after a reboot.

The run found two defects, both fixed in the selected revisions. The
package's assemble unit was ordered before `middlewared.service` and after
`local-fs.target`; the middleware starts before `local-fs.target` here, so
systemd dropped its start job and the appliance booted without it. Pools are
now assembled from the middleware's `pool.post_import` hook: after the fix the
pool mounted inside `ix-zfs.service`'s pool import, before the sharing
services. Drives the engine had replaced or removed kept their labelled
partitions and stayed reserved; they are now released.

66 plugin unit tests, including the API models, passed on the appliance.

The web UI fork was exercised on a second throwaway VM: geNASis 26.1.2
installed from its ISO (SHA-256 checked), then given `transcend-raid`
0.1.1, the middleware files of the TranscendNAS commits, md modules built
out of tree against the appliance's own kernel headers (vermagic
`6.12.113-production+truenas`), and the web UI built from `3f49eccd`. In a
browser, on disks of 512 MiB, 768 MiB, 768 MiB, 1 GiB and 1 GiB, Storage >
TranscendRAID: the plan preview while picking disks (1.89 GiB protected,
256 MiB unprotected for the first four), create, add a disk (2.85 GiB
protected, none unprotected), SDR to DDR with its job dialog minimized
part-way, scrub, health check, re-protect, removal of a drive after
confirmation (shown as released), a replacement refused for a disk smaller
than the drive with the engine's message, and, after a reboot that brought
the pool back assembled and mounted, a replacement onto a sixth disk. The
Disks list showed the members as `tank (TranscendRAID)`; the pool creation
picker showed them marked and not selectable, and the add and replace
pickers did not offer them. The sign-in page, dashboard, top bar and tab
title named TranscendNAS. The run found four display defects, fixed in
`3f49eccd`. Assemble, offered only for an unmounted pool, was not tried in
the browser.

Not exercised: a kernel built by this recipe, a full
`make packages update iso`, and physical disks. The md modules matched the
geNASis kernel's ABI. That kernel leaves `CONFIG_BLOCK_HOLDER_DEPRECATED` off
(`BLK_DEV_MD` selects it), so there `bd_link_disk_holder()` is a stub and md
records no holder links in sysfs; a kernel built by this recipe has them.
