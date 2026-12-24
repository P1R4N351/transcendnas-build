<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=MPL-2.0
AI-NOTICE:Project=TranscendNAS
AI-NOTICE:Repository=https://github.com/P1R4N351/transcendnas-build
-->

# TranscendNAS build record

TranscendNAS builds on the geNASis Golden Gate 26.1.7.1 recipe (TrueNAS
Community Edition 25.04.2.6 source lineage) and adds TranscendRAID pools:
drives of any size, cut into zones, each zone a Linux md RAID array, one
Btrfs filesystem across them, managed by the middleware.

| Change | Where |
| --- | --- |
| Linux md RAID1 and RAID456 as modules. `truenas.config` sets `CONFIG_MD=n`; one more `merge_config.sh` step, after the production or debug fragment, turns md back on and keeps device-mapper, bcache, RAID0, RAID10 and md-cluster off. | `conf/build.manifest`, `kernel` and `kernel-dbg` |
| `btrfs-progs` and `transcend-raid` in the base system. `mdadm` was already a middleware dependency. | `conf/build.manifest`, `base-packages` |
| `transcend_raid` source: the TranscendRAID engine as a Debian package. | `conf/build.manifest`, `sources`; `conf/fork-source-lock.toml`; `scripts/check-source-revisions.py`, `ADDED_FOR_TRANSCENDNAS` |
| Middleware from the TranscendNAS fork, with its changed paths in the source lock. | `conf/build.manifest`, `conf/fork-source-lock.toml` |
| Web UI from the TranscendNAS fork: Storage > TranscendRAID (pools, creation with a zone plan preview, disk and maintenance jobs, alerts; TranscendRAID members marked in the disk lists) and TranscendNAS as the product name, logos and favicons. | `conf/build.manifest`, `conf/fork-source-lock.toml` |
| Installer from the TranscendNAS fork: its last hard-coded product strings (the boot pool warning and its title, the package description) name the build vendor. | `conf/build.manifest`, `conf/fork-source-lock.toml` |
| Version `26.1.7.1-TranscendNAS`, vendor `TranscendNAS`, ISO named `TranscendNAS-<version>.iso`. | `Makefile`, `scale_build/image/iso.py`, `scale_build/image/manifest.py` |
| geNASis's branding preflight and ISO branding audit are not build prerequisites: their rules match geNASis's exact source and image bytes, so every file TranscendNAS changes is unresolved. Both remain as `make` targets. | `Makefile` |
| Incus is Debian's package. geNASis pins its own `+genasis1` build, which reports the host as geNASis and comes from no configured repository. | `conf/build.manifest` |

TranscendRAID keeps pool state in `/data/subsystems/transcendraid`. The
installer copies `/data` into each new boot environment, so pools survive
upgrades without further changes to `truenas_install`.

## Verification done for alpha 1

This section and the ones after it record the 26.1.2 revision that alpha 1 was built from. No image has been built from the 26.1.7.1 merge.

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

The runs above used md modules built out of tree for the geNASis kernel.
That kernel leaves `CONFIG_BLOCK_HOLDER_DEPRECATED` off (`BLK_DEV_MD`
selects it), so there `bd_link_disk_holder()` is a stub and md records no
holder links in sysfs. The run below uses this recipe's own kernel.

## Full image build

Built on 2026-12-18 and 19 on a Debian 13.8 VM with 16 vCPUs and 16 GB of
RAM. TranscendNAS `ed65d681` (this recipe at `9fbb91ed`, with TranscendRAID
0.2.0 beta 1) passed `make checkout` and `make verify` (53 package source
revisions verified, manifest validated). Then, in this directory:
`sudo env PARALLEL_BUILDS=1 make packages PACKAGES="kernel kernel-dbg"`;
`sudo env PARALLEL_BUILDS=4 make packages`;
`sudo env GENASIS_NVIDIA_INPUT_DIR=<dir> make update`, with the five NVIDIA
inputs pinned in `scale_build/extensions.py`, each checked against those
SHA-256 pins; `sudo make iso`. The build took 11 h 21 min, 5 h 35 min of it
for the two kernel flavours.

| Output | Bytes | SHA-256 |
| --- | --- | --- |
| `TranscendNAS-26.1.2-TranscendNAS.iso` | 2,308,296,704 | `814f03d8f5c142703bbc0886d9d7445619faa05b6a1c595059b3058440ee7cf7` |
| `TrueNAS-SCALE-26.1.2-TranscendNAS.update` | 1,967,251,456 | `7f61e81773895a2a9a39d49c90e8570f9d917f1f27a940d1eee8f787df11e7fc` |

All 59 source packages built (224 binary packages). The two kernel
flavours were built one at a time, as a memory precaution, before the
rest with four workers.

The first full build (2026-12-17 and 18, TranscendRAID 0.1.1, ISO
`be1e4e73…`) found these:

- `make packages` stopped in `validate_manifest` before building
  anything: "'transcend_raid' are using repos from unsupported git
  upstream". `conf/fork-source-lock.toml` had no `transcend_raid` entry.
  `make verify` passed regardless, because it did not run that check.
  Fixed in `257acbc6`; `make verify` in TranscendNAS now runs
  `validate_manifest` as well (rc=2 on the old lock, rc=0 with the entry).
- The ISO was named `TranscendNAS-26.1.2-TranscendNAS-TranscendNAS.iso`,
  because the vendor was appended to a version that already carries it.
  The closing log line also named a `TrueNAS-SCALE-` file that no longer
  exists. `iso_file_path()` now names both (`ee8c1ce5`, with a test that
  fails when the vendor is appended again).
- `truenas_sssd` (sssd 2.9.5) failed its own test suite once:
  `test_ipa_server_trust_init` allows one second for two trusts to be set
  up, which was not enough with four packages building at once and
  `make -j16 check`. Built alone, it passed; in the second build it passed
  with four packages building.
- scale-build runs `dch -b -M` on every package without
  `generate_version`, which increments the last character of the
  version. `transcend-raid` `0.1.1+230bc3c` installed as `0.1.1+230bc3d`,
  and `0.2.0~beta1+1be51a34` installs as `0.2.0~beta1+1be51a35`: suffixes
  that no longer name the TranscendRAID commit.

Most of the package stage went to two serial steps.
`dpkg-scanpackages` rehashes every built package after each build: by the
end 224 packages, 2,239,993,164 bytes in the first build, of which
debug-symbol packages are 1,866,462,964. Unpacking build dependencies is
single-threaded per package; `PARALLEL_BUILDS=4` overlaps those unpacks
across packages, not the rehash.

## Installed from the built ISO

The ISO's kernel and initrd were booted directly with its serial entry's
command line in a throwaway QEMU VM on user networking. The VM had a
16 GiB boot disk, data disks of 2, 3, 3 and 4 GiB, and a fifth of 4 GiB
added later. The live system ran the recipe's kernel
(`6.12.113-production+truenas`, compiled 2026-12-18 23:06 UTC) and was
installed with `truenas_installer.install.install()` (web UI
authentication), keeping the serial console. On the installed system:

- `/boot/config-6.12.113-production+truenas`: `CONFIG_MD=y`,
  `CONFIG_BLK_DEV_MD=m`, `CONFIG_MD_RAID1=m`, `CONFIG_MD_RAID456=m`,
  `CONFIG_BLOCK_HOLDER_DEPRECATED=y`, `CONFIG_BTRFS_FS=m`;
  device-mapper, RAID0, RAID10, bcache and md-cluster unset.
- `modprobe raid456` loads `kernel/drivers/md/raid456.ko` from the image
  (vermagic `6.12.113-production+truenas`). md's `start_ro` is 1.
- Installed: `transcend-raid 0.2.0~beta1+1be51a35`, `btrfs-progs 6.14-1`,
  `mdadm 4.4-11+deb13u1`.
- Create: `midclt call -j transcendraid.pool.create` with SDR over the four
  data disks gave `PROTECTED`, raw 12,884,901,888 bytes, 8,476,688,384
  bytes protected, 1,073,741,824 bytes unprotected (the 4 GiB drive's last
  GiB has no partner): eight RAID5 zones under one Btrfs filesystem at
  `/mnt/tpool`. All 29 member partitions list their array under
  `holders/` in sysfs.
- An NFS share on the pool was exported. A 64 MiB file read back over
  NFSv4 from the VM's host with a matching SHA-256 after the create,
  after the boot with a disk missing, and after the last reboot.
- Grow: a 4 GiB disk was hot-added and given to
  `transcendraid.pool.add_disk`. Protected capacity rose from
  8,476,688,384 to 12,696,158,208 bytes (raw 17,179,869,184), the pool
  stayed `PROTECTED`, and 53 of 53 member partitions carry holder links.
- Boot with a disk missing: after a shutdown the VM booted without one of
  the 3 GiB drives. `pool.post_import` began at 23:58:17, and the hook
  logged "TranscendRAID tpool: assembled and mounted at /mnt/tpool" at
  23:59:05, after TranscendRAID's wait for the missing drive.
  `transcendraid status` reported `DEGRADED`, mounted, with that drive
  `missing`. The file was intact.
- Re-protect: `transcendraid.pool.reprotect` took the pool from `DEGRADED`
  to `PROTECTED` on the four remaining drives: 9,516,875,776 bytes
  protected of 13,958,643,712 raw, 16 zones, the lost drive recorded as
  `removed`, 45 of 45 holder links. The file was intact.
- After `system.reboot`, `pool.post_import` assembled and mounted the pool
  31 s after it began. The package's `transcendraid-assemble.service` then
  found it already mounted, as after every boot. The holder links, the
  export and the file were intact.
- Web UI, signed in as the local administrator: Storage > TranscendRAID
  listed `tpool` as `PROTECTED`, SDR, 8.86 GiB protected, 13 GiB raw,
  4 drives, 16 zones (0 degraded, 0 missing), with the lost drive as
  removed. The page offers Add Disk, Set Redundancy, Re-protect, Scrub and
  Run Health Check; those actions were exercised earlier in a browser on a
  geNASis VM with this web UI, not on this image.

The first build's ISO (TranscendRAID 0.1.1) passed the same kernel,
package, create, NFS and reboot checks.

Not exercised: physical disks, upgrades from an earlier installation, and
power cuts.
