<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Community feature candidate

This branch pins the middleware and WebUI integration branches in
`conf/fork-source-lock.toml`. It is separate from the pinned 25.04.2.6
feature-parity build. No candidate ISO or runtime qualification is claimed.

| Change | Source branch | Retained guard or next check |
| --- | --- | --- |
| Remove Kubernetes-to-Docker app migration | `custom/25.04-remove-k8s-migration` | Keep database upgrade history for existing 25.04 configuration import. A private no-op method covers the legacy HA startup call without editing Enterprise EULA source. |
| Directory service login in the WebUI and API | `custom/25.04-open-ds-auth` in middleware and WebUI | The setting remains off by default; verify login and authorization in a disposable install. |
| NFS snapshot directory exports and UI control | `custom/25.04-open-nfs-snapshots` in middleware and WebUI | Keep dataset-root validation; exercise NFSv3 and NFSv4 mounts in community mode. |
| SMB repository preset and ZFS clone extensions | `custom/25.04-open-smb-fast-clone` | Keep 128K record-size validation; verify generated Samba settings and a real clone-capable client operation. |

`custom/25.04-open-rdma` and `custom/25.04-open-fibre-channel` remain separate
hardware-dependent candidates. Their capability detection, kernel modules,
and service behavior need suitable NIC and HBA tests before inclusion. HA,
KMIP, and other files marked `LICENSE.IX` are not modified or represented as
liberated. FIPS certification and support services remain separate questions.

No new ZFS pool feature flags are enabled. The operator retains the existing
manual pool-upgrade control.
