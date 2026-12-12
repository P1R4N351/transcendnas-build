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
the source and package set are 25.04.2.6. The candidate build version is
`25.04.2.6-GoldenGate.1`.
The earlier Electric Eel source checkpoint is documented in
[FORK-BASELINE-24.10.2.4.md](FORK-BASELINE-24.10.2.4.md).

| Source | Official 25.04.2.6 commit | Golden Gate locked commit |
| --- | --- | --- |
| Middleware | `244b717370fe35fb9eefc3096acfbc25f12b57b6` | `4ef7e8e2d1569ae7af803830b982ba351828f962` |
| WebUI | `c3992c3c3ea5339ce1caf10862a15735f9d03502` | `2269343ea52ba923f5e7360d491c8104a6f8d54c` |
| Installer | `390ee5aa69096cd35cbb11420dbc7b448595ca03` | `aba6d58019a17251804c0d5e82b1693803b24604` |
| Build recipe | `a39b92aa6c4e9be69345d941eaa80726458df53e` | This branch |

The middleware fork keeps separate branches for the independent NFS defaults
and SSH StrictModes option rendering. The installer fork keeps the optional
Nextcloud SSH profile on its own branch; the WebUI fork keeps the NFS logging
controls on a separate branch. The build manifest selects the composite release
branches, and `conf/fork-source-lock.toml` pins their exact commits.
`make verify_fork_payload` checks the upstream ancestry,
the exact changed-file set, factory seed, and essential UI and API wiring.
The shipped `GITMANIFEST` is preserved in
`conf/upstream-source-revisions-25.04.2.6.txt`; `make checkout` checks out its
37 unmodified package sources at the shipped revisions, while using the three
locked fork commits. `make verify_source_revisions` rejects drift across all
40 package sources. It does not rely on the current tips of upstream release
branches once checkout is complete.

The middleware and WebUI source diff from 25.04.2.6 is limited to those SSH
and NFS files. The installer fork adds a default-No **Optimize for Nextcloud**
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

The legacy 25.04 NVIDIA 550.142 extension is omitted from this build candidate.
The 25.10 release changed to NVIDIA open GPU kernel modules and newer drivers;
porting and testing that path is separate work. GPU functionality is therefore
not part of this candidate's verified parity. Do not use this candidate for an
installation that depends on NVIDIA GPU support.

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

`26.0.1` will be a second experimental, source-only release after the NVIDIA
implementation is brought forward from 25.10 and checked against its matching
kernel and supported GPUs. `26.0.2` must incorporate the separate Kubernetes
migration cleanup and OpenZFS 2.3.9 before it becomes the first release to
carry an ISO. The OpenZFS update is staged on
`custom/25.04-openzfs-2.3.9`. Kernel work for `26.0.2` includes comparing the
25.04.2.6 baseline with a 25.10.x candidate, pinning the selected kernel and
headers, building production and debug kernels and dependent modules, and
checking initramfs, boot, and pool behavior. That release is
not marked experimental; its ISO and subsequent package releases require
their own installation and functionality validation. Source availability or
a successful package build alone does not establish installed feature parity.
