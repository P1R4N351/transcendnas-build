<!--
AI-NOTICE:Schema-Version=0.1
AI-NOTICE:License=GPL-3.0-only
AI-NOTICE:Project=truenas-scale-build
AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
-->

# Golden Gate build source

Golden Gate is an independent public fork. It is not affiliated with, endorsed
by, or supported by iXsystems or the official TrueNAS project. Upstream names
below identify source provenance. Any inherited TrueNAS or iXsystems branding
in source or generated artifacts is temporary and pending removal; it does not
indicate an association with either organization.

This default branch retains the historical 24.10.2.4 build base. The active
Golden Gate candidate and its build instructions are on
[release/golden-gate-25.04.2.6-1](https://github.com/pi0n00r/truenas-scale-build/tree/release/golden-gate-25.04.2.6-1).

## Historical upstream build notes

### truenas-build

A build framework for TrueNAS SCALE.

## Requirements

 - Debian 10 or later (VM or Bare-Metal)
 - 20GB of RAM
 - At least 15GB of free disk space

In addition to the host, you will want to pre-install the following packages:

* build-essential
* debootstrap
* libjson-perl
* git
* python3-pip
* python3-venv
* squashfs-tools
* rsync
* unzip

``` % sudo apt install build-essential debootstrap git python3-pip python3-venv squashfs-tools unzip libjson-perl rsync```

## Usage

After the pre-requistes are installed, simply run "make" (as root or sudo) to perform a complete build which performs the following steps:

``` make checkout ```

Pulls in the latest target source repos from online. Re-run to update to latest sources at any time.

``` make packages ```

Builds all the *.deb packages from the checked out source repos and stages them for further stages. Re-running it will perform an incremental build, only re-building packages which have changed sources in source/<packagename>.

``` make update ```

Builds the stand-alone update file, used for online/offline updating or building ISO images.

``` make iso ```

Builds the ISO image for fresh installation.


``` make clean ```

Cleans up all the temporary files and returns to original state.


## Overrides

It is possible using make and environment variables to override which source repos get checked out during "make checkout" phase.

TRUENAS_BRANCH_OVERRIDE - Can be used to override all source repos at once

<NAME>_OVERRIDE - Can override specific repos, I.E. debootstrap_OVERRIDE="master"
