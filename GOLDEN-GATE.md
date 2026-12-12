<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Golden Gate source checkpoint

Golden Gate is a proposed independent TrueNAS SCALE build line. Its first
candidate uses the **shipped 25.04.2.6 Fangtooth source** as the feature-parity
floor. The shipped 24.10.2.4 Electric Eel source and installer are retained on
separate immutable reference refs; they are not the build base for this
candidate. The upstream `code_name: Fangtooth` remains in the manifest because
the base source and package set remain 25.04.2.6. The 26.0.2 candidate build
version is `26.0.2-GoldenGate.3`. The `.1` installer remains a test artifact;
the `.2` candidate adds the global SED WebUI parity fix, and `.3` adds the
per-disk SED controls.
The earlier Electric Eel source checkpoint is documented in
[FORK-BASELINE-24.10.2.4.md](FORK-BASELINE-24.10.2.4.md).

| Source | Official 25.04.2.6 commit | Golden Gate locked commit |
| --- | --- | --- |
| Middleware | `244b717370fe35fb9eefc3096acfbc25f12b57b6` | `a57a0819d76e2d0636e309d87061a8575050d74c` |
| WebUI | `c3992c3c3ea5339ce1caf10862a15735f9d03502` | `53ed1018350ffccd65e67a12f6918245dbd2e4ae` |
| Installer | `390ee5aa69096cd35cbb11420dbc7b448595ca03` | `502616cfe9273f0d7c0832c0992fb5a6895345c6` |
| Build recipe | `a39b92aa6c4e9be69345d941eaa80726458df53e` | This branch |

The middleware fork keeps separate branches for the independent NFS defaults
and SSH StrictModes option rendering. The installer fork keeps the optional
Nextcloud SSH profile on its own branch; the WebUI fork keeps the NFS logging
controls, directory service authentication, NFS snapshot export, and SED card
visibility and per-disk controls on a separate branch. The build manifest selects the composite release
branches and the separate Kubernetes cleanup branch; `conf/fork-source-lock.toml`
pins their exact commits.
`make verify_fork_payload` checks the upstream ancestry,
the exact changed-file set, factory seed, and essential UI and API wiring.
The shipped `GITMANIFEST` is preserved in
`conf/upstream-source-revisions-25.04.2.6.txt`; `make checkout` checks out its
37 unmodified package sources at the shipped revisions, while using the three
locked fork commits. `make verify_source_revisions` rejects drift across all
40 package sources. It does not rely on the current tips of upstream release
branches once checkout is complete.

The middleware diff includes SSH/NFS defaults and Kubernetes migration cleanup.
The WebUI diff also makes the existing SED settings available in Community
Edition and exposes directory service authentication and NFS snapshot export.
The installer fork adds a default-No **Optimize for Nextcloud**
console choice, a `--nextcloud` command-line switch, and an explicit remote
install boolean. All three apply the same `StrictModes no` SQL to an empty
fresh-install SSH setting. The ordinary install keeps `StrictModes yes`.
The choice does not modify NFS; the NFS settings are Golden Gate defaults
for every install. They include non-root client mount access, NFSv3 and NFSv4,
fixed mountd/statd/lockd ports, and disabled mountd logging. Fixed service
ports make firewall configuration predictable; no performance claim has been
established.

The 25.04.2.6 Certificate Authority and SED management screens, their backend
APIs, and the other existing administration screens remain in the source.
This establishes source-level continuity, not tested runtime parity. A booted
installation must still prove configuration import, the relevant UI actions,
application and VM operation, and pool import on a disposable replica.

The `26.0.0` source release omits the legacy 25.04 NVIDIA 550.142 extension.
This `26.0.1` source branch pins the 25.10.0 Linux 6.12.33 kernel source at
`9d42ce647ccf2b27baa8c76f7f9465814a8cd7d4` and ports the 25.10.8
NVIDIA 580.173.02 open kernel module build path. The driver is for supported
Turing and later GPUs. Source pinning does not establish that the driver,
kernel, container runtime, or hardware work together; those checks remain
release gates. No installer is qualified for a GPU-dependent deployment.

The `26.0.2` integration candidate selects the shipped 25.10.8 Linux
6.12.113 source at `d586e6d98d58c9f27f01b1cdf73c3bdb1d2c2e25`, paired
with that release's OpenZFS 2.3.9 source at
`592ca800dfcbd40b1f8e401fe1e76766110a4cb2`. This advances the kernel
within the 25.10 line used by `26.0.1` and avoids mixing OpenZFS 2.3.9 with
the earlier 6.12.33 kernel. The build must still prove production and debug
module compatibility, boot, and pool behavior.

## Pool feature policy

Golden Gate retains the normal **Upgrade Pool** UI and `pool.upgrade` API.
They are manual operations. Building, installing, or testing this candidate
must not call that operation or enable feature flags beyond the shipped
25.04.2.6 ceiling on a pool that may need to roll back. Later ZFS code may
be adopted without exercising the pool upgrade. Once a fork build is stable
and the rollback requirement is retired, the operator may choose to upgrade
each pool on demand. Source preflight checks that the manual option remains.

## Build and qualification

On an isolated Debian build host with at least the upstream documented 20 GB
RAM and 15 GB free disk, install the build prerequisites in `README.md`, then:

```sh
make checkout
make verify_fork_payload
make verify_source_revisions
sudo env PARALLEL_BUILDS=1 make packages
sudo make update
sudo make iso
```

`make packages` also runs both source checks. It fails if a source checkout
has moved from its lock. The build tool accepts the three exact fork URLs
recorded in `conf/fork-source-lock.toml` without disabling source validation.
The build still depends on TrueNAS-hosted APT
repositories and other upstream source repositories. Preserving the official
installer and update artifacts plus this source checkpoint is useful, but an
independent, reproducible build requires a qualified package mirror and
installer test. No Golden Gate ISO has been produced or qualified yet. Do not
present the official iX signature as authenticating a modified artifact.

## Source and installer release sequence

`26.0.0` is an experimental, source-only release of this pinned 25.04.2.6
candidate with the legacy NVIDIA extension removed. It carries no ISO or
installable package. The obsolete Kubernetes-to-Docker migration remains in
this tag; the separately committed cleanup is reserved for a later release.

`26.0.1` is the second experimental, source-only release. It carries the
25.10 NVIDIA implementation and the pinned 6.12.33 kernel source. Its isolated
package and update-image build passed, but it carries no ISO.

`26.0.2` integrates the separate `custom/25.04-remove-k8s-migration`
middleware branch and `custom/25.04-openzfs-2.3.9` source branch into one
locked build. It is the first planned ISO release. It will not be marked
experimental only after installation, pool, management, and appliance parity
checks pass. Installable package releases follow separately after validation.
Source availability or a successful package build alone does not establish
installed feature parity.
