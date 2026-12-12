<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Debian 13 port checkpoint

This branch is an isolated Debian 13 (Trixie) build-manifest prototype. It is
not an installer or release candidate. The first Golden Gate qualification
continues on the pinned 25.04.2.6 Bookworm build.

The manifest now selects Trixie and the upstream Halfmoon package archives.
Its schema and package order parse successfully, but the 25.04 source packages,
kernel, OpenZFS, middleware, installer, and runtime dependencies have not been
reconciled with Debian 13. A complete port requires package build, ISO build,
install, configuration-import, service, UI, and pool-import tests in disposable
VMs. The build still depends on vendor-hosted APT archives; replacing or
preserving those dependencies is separate sovereignty work.

Do not enable new ZFS pool feature flags during this port. Keep the manual
pool-upgrade control for an operator's later decision.
