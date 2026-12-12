<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=AGPL-3.0-or-later
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Golden Gate source checkpoint

Golden Gate is the first proposed build line for geNASis. Its candidate uses
the **shipped 25.04.2.6 Fangtooth source** as the feature-parity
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
| Installer | `390ee5aa69096cd35cbb11420dbc7b448595ca03` | `502616cfe9273f0d7c0832c0992fb5a6895345c6` |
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

The first release branch limits the middleware and WebUI diff from 25.04.2.6
to those SSH and NFS files. This integration branch also pins the changes in
[COMMUNITY-FEATURES.md](COMMUNITY-FEATURES.md). The installer fork adds a default-No **Optimize for Nextcloud**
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

## Pool feature policy

Golden Gate retains the normal **Upgrade Pool** UI and `pool.upgrade` API.
They are manual operations. Building, installing, or testing this candidate
must not call that operation or enable feature flags beyond the shipped
25.04.2.6 ceiling on a pool that may need to roll back. Later ZFS code may
be adopted without exercising the pool upgrade. Once a fork build is stable
and the rollback requirement is retired, the operator may choose to upgrade
each pool on demand. Source preflight checks that the manual option remains.

The [latest shipped 25.10.x version notes](https://www.truenas.com/docs/scale/25.10/gettingstarted/versionnotes/)
pair kernel 6.12.113 with OpenZFS 2.3.9 in 25.10.8. Debian 13 stable also
[packages OpenZFS 2.3.9](https://packages.debian.org/trixie/zfs-dkms).
The separate `custom/25.04-openzfs-2.3.9` branch pins the shipped 25.10.8 ZFS
source for isolated module testing; it is not yet in this integration lock. A
Debian 13 rebase can retain that ZFS version. Any kernel update still requires
rebuilding and testing its matching production and debug ZFS modules before
the source lock advances.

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

## Experimental 26.0.0 release gate

Once an installed Golden Gate candidate demonstrates feature parity with the
currently deployed 25.04.2.6 system on a disposable VM and pool replica,
publish the verified source as the **exact tag `26.0.0`**. Mark the GitHub
release **Experimental** and as a prerelease. Align the build's visible version
and the tested ISO/update artifacts with that tag; include their checksums and
the qualification result in the release record. A source-only comparison does
not satisfy this gate. Certificate Authority and SED management, applications,
VMs, storage and sharing settings, management API operations, configuration
restore, and pool import must retain their deployed functionality. Do not
enable pool feature flags beyond 25.04.2.6 during qualification.

Upstream [replaced the Kubernetes Apps runtime with Docker in 24.10](https://www.truenas.com/docs/scale/24.10/),
while retaining code to migrate older Apps installations. The locked middleware
integration commit `a911ef305b28d989f68ece39413e85b3d70cb299` includes
Golden Gate's separate `custom/25.04-remove-k8s-migration` branch: it removes
the obsolete migration implementation and API, preserves historical database
migrations needed to import an existing configuration, and retains a no-op
private handler for the HA startup call. This source cleanup still needs a
booted Docker Apps and HA-startup check. Rebasing the build on Debian 13 is a
separate follow-up that may remain pending when `26.0.0` is tagged.
