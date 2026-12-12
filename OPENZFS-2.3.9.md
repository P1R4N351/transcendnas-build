<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# OpenZFS 2.3.9 candidate

This branch tests an OpenZFS source and module upgrade in isolation. The
pinned 25.04.2.6 build uses OpenZFS 2.3.0. The latest shipped 25.10.x release
as checked on 2026-12-11, 25.10.8, pairs kernel 6.12.113 with OpenZFS 2.3.9.
Debian 13 stable also packages OpenZFS 2.3.9. This candidate pins the TrueNAS
25.10.8 ZFS source at `592ca800dfcbd40b1f8e401fe1e76766110a4cb2` for
compatibility with its module packaging. The remaining package sources and
build operating system stay at the 25.04.2.6 baseline for this isolated test.

Source inspection compared the 25.04.2.6 ZFS commit
`bf2b1f1423be991daeb32612ce8fea05c1cf451d` with the 25.10.8 commit:
both register the same 45 pool feature IDs, with none added or removed, and
their `cmd/zpool/compatibility.d/openzfs-2.3` profiles are identical. The
[25.10 version notes](https://www.truenas.com/docs/scale/25.10/gettingstarted/versionnotes/)
also list no new pool feature flags since OpenZFS 2.3.0. This source comparison
does not replace pool-creation and import testing.

The candidate is **not qualified**. Before integration, build both production
and debug ZFS modules against the selected kernel, produce and boot a disposable
installer, and exercise pool import and storage operations on a replica. Check
the new-pool feature list against the deployed 25.04.2.6 ceiling. Do not invoke
`pool.upgrade`; preserve the existing manual Upgrade Pool choice for a later
operator decision. If Golden Gate adopts the 25.10.x kernel, qualify that
kernel and the matching ZFS 2.3.9 modules together.
