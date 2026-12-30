---
title: Packages from a file
summary: A package installed from a .deb or .rpm file in the project, on the host or at a URL, how the file is checked, and which version wins.
weight: 31
---

A [`package`](system-packages.md#package) comes from the host's repositories by its name. With
`source`, `path` or `url` it comes from one file instead, as a vendor or your own build publishes
it:

```fettle
package "acme-worker"
  source = "files/acme-worker_1.0-1_all.deb"
```

```
web1 (debian 12, arm64)
  + package acme-worker                             install 1.0-1 from files/acm
e-worker_1.0-1_all.deb

Plan: 1 host; 1 to create, 0 to change, 0 to remove, 0 actions.
```

## Fields

These come beside the [fields of every package](system-packages.md#package). A package names one of
the first three ([E0415](../errors.md#e0415)):

| Field | Type | Default | Meaning |
|---|---|---|---|
| `source` | local file | | A file on the machine fettle runs on. A relative path is the project's, or in a package of roles that package's |
| `path` | path | | A file on the host |
| `url` | string | | A file the host fetches, with `curl` or `wget` |
| `sha256` | string | | The SHA-256 the file must have |
| `sha256From` | string | | For a `url`: the `https` URL of a published checksum file to read the SHA-256 from |
| `gpgcheck` | bool | `true` | For an .rpm: `false` installs it without checking its signature |
| `version` | string | the file's | The exact version; `"latest"` is [E0419](../errors.md#e0419) |

- **The title is the package's own name**, not the file's. A file that holds another package cannot
  be planned, and the message gives the name it holds.
- **Dependencies** come from the host's repositories, installed by the package manager in the same
  transaction. Each file is a transaction of its own, so declare a package that another file needs
  before that one.
- **Removal** is by name, with no file: `present = false` beside a `source`, `path` or `url` is
  [E0418](../errors.md#e0418).
- **[`hold`](system-packages.md#a-held-package)** works as with any package. A hold already on the
  host is kept when a file changes the package.

## Package managers

| Manager | Hosts | File |
|---|---|---|
| apt | Debian, Ubuntu | `.deb` |
| dnf | RHEL family, Fedora | `.rpm` |
| zypper | openSUSE, SLES | `.rpm` |
| apk, pacman, pkg | Alpine, Arch Linux, FreeBSD | none: install by name from a repository |

A file of the last three is refused by `fettle check` ([E0416](../errors.md#e0416)). A program for
several distributions chooses the file by `host.distro`. A .deb on a dnf host, an .rpm on an apt
host, and a file for another architecture cannot be planned.

## From a URL {#url}

```fettle
package "acme-worker"
  url = "https://app.example.com/acme-worker_1.2-1_all.deb"
  sha256 = "4d591950f6ce336df140d3e8b2fb193abe6d154213f010f7006432ff0f2077cd"
```

A `url` needs `sha256` or `sha256From` ([E0417](../errors.md#e0417)). Only an .rpm may do without,
as its [signature](#signatures) is checked. `sha256From` reads the checksum file as it does for a
[`download`](downloads.md#download). A `url` that is not `https`, `http`, `ftp` or `file` is
[E0433](../errors.md#e0433).

Where the package is not installed, the plan does not fetch the file, so it does not know the
version:

```
web1 (debian 12, arm64)
  + package acme-worker                             install from https://app.exa
mple.com/acme-worker_1.2-1_all.deb (its version is known once it is fetched)

Plan: 1 host; 1 to create, 0 to change, 0 to remove, 0 actions.
```

Where it is installed, the plan has to know which version the file holds. The host fetches the file
into a scratch directory, reads it and removes it:

```
web1 (debian 12, arm64)
  ~ package acme-worker                             1.0-1 -> 1.2-1 from https://
app.example.com/acme-worker_1.2-1_all.deb

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions.
```

It is not fetched for the plan when `version` says what it holds, or when it is the pinned file that
fettle last installed there. fettle keeps the SHA-256, name, version and architecture of that file
in `/var/lib/fettle/packages/<name>` on the host. An .rpm with no SHA-256 is fetched at every plan,
since what the URL holds may change.

A file with another SHA-256 is not installed:

```
web1  failed  package acme-worker
web1  [1/1]  changed 0, failed 1
web1: done in 0 s. 0 changed, 1 failed, 0 unreachable.

failed: web1 package acme-worker (site.fettle:2:3): a command failed
  command: fetch https://app.example.com/acme-worker_1.1-1_all.deb and run DEBIA
N_FRONTEND=noninteractive apt-get install -y -o DPkg::Lock::Timeout=300 --no-ins
tall-recommends -o Dpkg::Options::=--force-confold acme-worker.deb
  exited with status 1
  | fettle: https://app.example.com/acme-worker_1.1-1_all.deb gave a file whose 
SHA-256 is ee4f6861d3c83b1a2cefb1afe7c9248cc93f5843633cca1814a147f36adebe72, not
 4d591950f6ce336df140d3e8b2fb193abe6d154213f010f7006432ff0f2077cd
```

## From a file on the host {#path}

`path` is for a file that something else puts on the host. Where that is an earlier resource of the
program (a `file`, `download` or `symlink` at the path, or a `directory` with a `source` above it),
the package comes after it, with no `after`:

```fettle
role worker()
  file "/var/cache/acme-worker.deb"
    source = "files/acme-worker_1.1-1_all.deb"
  package "acme-worker"
    path = "/var/cache/acme-worker.deb"
```

```
web1 (debian 12, arm64)
  + file /var/cache/acme-worker.deb                 776 B
  ~ package acme-worker                             1.2-1 -> the file's version 
from /var/cache/acme-worker.deb (not on the host yet)

Plan: 1 host; 1 to create, 1 to change, 0 to remove, 0 actions.
```

The file is read when the package's turn comes, so the plan shows a change without knowing the
version. If the host then turns out to have that version or a [newer one](#versions), nothing is
installed. A path where there is no file, and nothing in the program to put one, cannot be planned.

## Which version wins {#versions}

The version is read from the file by the host's own `dpkg-deb` or `rpm`, never from its name.

| On the host | Without `version` | With `version` |
|---|---|---|
| not installed | installed | installed |
| an older version | upgraded to the file's | upgraded to the file's |
| the file's version | no change | no change |
| a newer version | **kept, no change** | replaced by the file's, a downgrade |

A newer version is kept because many vendors' packages add a repository that updates them from then
on, and the program is not to undo that. To go back to an older version, or stay on one, write it
out:

```fettle
package "acme-worker"
  source = "files/acme-worker_1.0-1_all.deb"
  version = "1.0-1"
```

```
web1 (debian 12, arm64)
  ~ package acme-worker                             1.1-1 -> 1.0-1 from files/ac
me-worker_1.0-1_all.deb

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions.
```

`version` must be the version the file holds; the plan says so where it is not. Add `hold = true` to
keep the host's own upgrades from it.

A file rebuilt with the same version changes nothing on a host that has that version. Give each
build a version of its own.

## Signatures of .rpm files {#signatures}

An .rpm, wherever it comes from, must be signed with a key the host's rpm trusts. One that is not
cannot be planned, or, where the plan did not fetch it, fails when it is to be installed:

```
web1 (fedora 44, arm64)
  x package acme-worker                             cannot be planned: `files/ac
me-worker-1.0-1.noarch.rpm` is signed with a key the host's rpm does not trust: 
import the key first (`rpm --import`, or the `rpmRepository` it belongs to), or 
declare `gpgcheck = false` to install it unchecked

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions. 1 resource canno
t be planned.
```

An [`rpmRepository`](system-packages.md#aptrepository-and-rpmrepository) declared for the vendor
brings its key. For a file with no repository, import the key first:

```fettle
role worker()
  val key = file "/etc/pki/rpm-gpg/acme.asc"
    source = "files/acme.asc"
  val trusted = command "trust the key of Acme"
    run = cmd"rpm --import /etc/pki/rpm-gpg/acme.asc"
    unless = sh"rpm -qa --qf '%{summary}\n' 'gpg-pubkey*' | grep -q Acme"
    after key
  package "acme-worker"
    source = "files/acme-worker-1.0-1.noarch.rpm"
    after trusted
```

```
web1 (fedora 44, arm64)
  + file /etc/pki/rpm-gpg/acme.asc                  23 lines
  > command trust the key of Acme                   `unless` failed with status 
1
  + package acme-worker                             install 1.0-1 from files/acm
e-worker-1.0-1.noarch.rpm (its signing key is not trusted yet)

Plan: 1 host; 2 to create, 0 to change, 0 to remove, 1 action.
```

`gpgcheck = false` installs the file without the check, and the plan says `signature not checked`.
It is for this file only: dependencies are checked as their repositories say. With a `url` it needs
a SHA-256.

[= warning =]
A .deb carries no signature that apt checks, so nothing but its SHA-256 says that a fetched one is
the file you meant. Prefer a `sha256` written in the program to `sha256From`, which trusts whoever
can publish at the checksum's URL.
[= /warning =]

## When it fails

| Message | What to do |
|---|---|
| ``there is no file `…` on the host`` | Correct `path`, or declare what puts the file there before the package |
| ``holds the package `…`, not `…` `` | Title the package by the name in the message |
| `is for the architecture …` | Choose the file by `host.arch` |
| ``holds version `…` of `…`, not the declared `…` `` | Change `version`, or the file |
| ``the host has neither `curl` nor `wget` to fetch with`` | Declare `package "curl"` before it |
| `is not signed`, `is signed with a key the host's rpm does not trust` | See [signatures](#signatures) |
| `the signature or a digest of … is wrong` | The file is damaged or was changed: get it again from its source |

The network, server and lock failures of a fetch or an install are [tried
again](../plan-and-apply.md#what-fettle-tries-again-by-itself) as with any package.
