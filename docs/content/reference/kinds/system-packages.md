---
title: System packages
summary: The package, debconf, upgrade, aptRepository and rpmRepository resource kinds.
weight: 30
---

## package

- **Title:** name
- **Fields:** `present`, `version` (exact or `latest`), `refresh` (index age, `1h`), [`hold`](#a-held-package), and those of a [package from a file](package-files.md)
- **Providers:** apt (Debian, Ubuntu), dnf (RHEL family, Fedora), apk (Alpine), zypper (openSUSE, SLES), [pacman](#packages-on-arch-linux) (Arch Linux), [pkg](#packages-on-freebsd) (FreeBSD)

A host's packages are probed in one command, and those next to each other install in one
transaction; the package index is refreshed at most once a run. Packages come after every
`aptRepository` and `rpmRepository`, and a changed apt repository refreshes the index itself.

A package the host's repositories do not hold cannot be planned: `package "epel-release"` on a
Fedora host is `x`, with ``there is no package `epel-release` in the host's repositories``. So is
`version = "latest"` of such a package, an exact `version` they do not hold (``there is no version
`2.6.0` of package `caddy` ...``; dnf, zypper and pacman take a version without its release), and an apt virtual
package, which no version installs. The exception is a package something earlier in the order may
still add: an `aptRepository` or `rpmRepository`, another `package` (installing `epel-release`
adds EPEL), a `command`, or a `file`, `download`, `lineInFile` or `blockInFile` under `/etc/apt/`,
`/etc/yum.repos.d/`, `/etc/apk/repositories`, `/etc/zypp/repos.d/` or the other files a manager reads
its repositories from. While one of those is still to apply, the package
plans as `install (not in the repositories yet)`; the apply installs it in its own transaction
after them and probes it again first, and a package still missing then fails with the same
reason.

On apt, apk and zypper the probe reads the local index, so its answer holds only for a fresh one. When the
index is older than `refresh` and the install refreshes it first, a package it lacks plans as
`install (not in the index yet; it is refreshed first)`, and the package manager has the last
word. Once a resource that may add a repository has changed in the run, the index is refreshed
again before such a package installs.

On dnf, zypper and pacman a name another package provides is that package. `package "dnf-automatic"` on Fedora 41 or
later is installed once `dnf5-plugin-automatic`, which provides it, is, and is in sync from then on;
the plan shows the providing package's version. `present = false` on such a name removes the
package that provides it, and the plan says which: ``remove 5.2.1-1.fc41 (`dnf-automatic` is
provided by `dnf5-plugin-automatic`, which is removed)``. An exact `version` of a provided name is
compared with the providing package's version once it is installed; dnf installs `name-version`
only for a real package name.

When another process holds the package manager's lock, as unattended-upgrades does for minutes
on a freshly booted Ubuntu, each install, removal and index refresh waits for it for half the
resource's `timeout`: five minutes by default, 15 minutes with `timeout = 30m`. A lock still held
then fails the resource with the manager's own message. apt waits through
`-o DPkg::Lock::Timeout` (apt 1.9.11 and later: Debian 11, Ubuntu 20.04), apk through `--wait`,
zypper through `ZYPP_LOCK_TIMEOUT`, pkg through `LOCK_RETRIES`, and dnf waits for its own lock. pacman
has no such option, so fettle waits until `/var/lib/pacman/db.lck` is gone before it runs pacman; one
left behind by a pacman that was killed fails with pacman's message, which says how to remove it. An `upgrade` waits for half its own `timeout`, 30 minutes by
default. `--host-timeout` bounds the whole host, the wait included.

zypper installs no recommended package, as apt does not, and accepts the licences of the packages the
program declares. Of its informational exit statuses, 102 (a reboot is suggested) and 103 (zypper
itself was updated) are successes, and so is 106, which the apply reports: a repository that could not
be refreshed was left out. 107, a package installed whose own script failed, fails the resource.

### Packages on Arch Linux

Arch Linux supports a host upgraded as a whole. A package installed from an index newer than the rest
of the host may be built against libraries the host does not have, so on pacman the index is refreshed
only by an [`upgrade "full"`](#upgrade), in the one command that then upgrades everything (`pacman
-Syu`). A `package` installs from the index as it stands:

```fettle
upgrade "full"

package "nginx"
package "certbot"
```

| Written | On pacman |
|---|---|
| `package "nginx"` | installed from the host's index, however old |
| `version = "1.28.0-1"` | planned only while the index holds that version, as a repository holds one of each package |
| `version = "latest"` | the newest version in the index; the program must declare an `upgrade "full"`, which keeps the index |
| `refresh` on a `package` | refused: write it on the `upgrade` |
| the name of a group (`xfce4`) | refused: declare the packages of it you want |
| `present = false` | `pacman -R`, which refuses to remove a package another one needs |

A host whose index was never fetched, as a new image's, cannot plan a package until an `upgrade "full"`
comes before it. With one there, the package plans as `install (not in the repositories yet)` and
installs after it.

### Packages on FreeBSD

`package` and `upgrade "full"` run FreeBSD's `pkg`, which refreshes its own catalogue, so `refresh` has
nothing to do. A version is written whole, with the port's revision and epoch (`1.28.0_1,3`), and a
repository holds one version of a package. A host that has never used `pkg` gets it with its first
package.

**This has not been run on a FreeBSD host.** It follows pkg's manual pages and source and is tested
against programs that print what they document. An apply also needs the program `flock`, which FreeBSD's
base system lacks and the port `sysutils/flock` has, and there is no provider for FreeBSD's services.

### A held package

`hold = true` installs the package as declared and keeps it at that version: an
[`upgrade`](#upgrade) and the manager's own upgrade leave it alone. `hold = false` releases a
hold; without `hold`, a hold made by hand is left as it is.

```fettle
package "postgresql-16"
  version = "16.6-1.pgdg120+1"
  hold = true
```

| Manager | Held with | Released with |
|---|---|---|
| apt | `apt-mark hold` | `apt-mark unhold` |
| dnf | `dnf versionlock add` | `dnf versionlock delete` |
| apk | the name pinned to its version in `/etc/apk/world` (`nginx=1.26.2-r0`) | `apk add` of the bare name |
| zypper | `zypper addlock` | `zypper removelock` |
| pacman | an `IgnorePkg` line in `/etc/pacman.conf` | the name taken out of its `IgnorePkg` lines |
| pkg | `pkg lock` | `pkg unlock` |

The probe reads the hold with the package (dpkg's selection, apk's world, and on dnf `dnf
versionlock list`, which it runs only when a package of the host sets `hold`), and a hold to make
or release is a change of its own, or part of the install:

```
web1 (debian 12, arm64)
  ~ package nginx                                   hold
  + package redis-server                            install 5:7.0.15-1~deb12u10,
 hold
```

A hold is laid after the transaction that installs the package and released before the one that
changes it. When the program changes the version of a package held on the host, the change goes
through: apt with `--allow-change-held-packages`, dnf, zypper and pkg by lifting the lock for the
transaction and laying it again after it. An `upgrade` comes after the packages held from it, so the hold is in
place first.

On zypper and pacman a pattern may hold a package (`IgnorePkg = linux*`). It counts as held; `hold =
false` on it cannot be planned, as the pattern may hold other packages, and the message names it.

pacman and dnf keep the hold of a package they remove, so it holds again once the package is
reinstalled. `hold = false` beside `present = false` releases it first. zypper and pkg refuse to remove
a held package, so there the hold always goes with it.

dnf4 (the RHEL family) has `versionlock` only from the package `python3-dnf-plugin-versionlock`;
dnf5 (Fedora 41 and later) has it itself. Where the command is missing, a hold cannot be planned,
and the message names the package to declare. Declared in the program, it installs first:

```fettle
package "python3-dnf-plugin-versionlock"
package "nginx"
  hold = true
```

`hold = true` beside `present = false` is `E0400` (there is nothing to hold; `hold = false` is
allowed and releases the hold before the removal), and beside `version = "latest"` `E0406`.

## debconf

- **Title:** the question (`tzdata/Areas`)
- **Fields:** `type`, `value` (string or secret; both required), `package` (the question's part before `/`)
- **Providers:** `debconf-set-selections` (Debian, Ubuntu)

`debconf` answers a question a Debian or Ubuntu package asks, as an installer would, so the package
installs without asking it. Its title is the question:

```fettle
debconf "tzdata/Areas"
  type = "select"
  value = "Etc"

package "tzdata"
```

The question belongs to the package named by its part before `/`, here `tzdata`; `package` names
another when it differs (`shared/accepted-oracle-license-v1-1` is asked by `oracle-java8-installer`). An
answer comes before the `package` it belongs to, wherever it is declared.

`type` is one of `boolean`, `error`, `multiselect`, `note`, `password`, `select`, `string`, `text`
and `title` (`E0407`); a `boolean` answer is `"true"` or `"false"`, and no answer holds a line end
(`E0409`). A title that is not `<owner>/<name>` is `E0408`.

The probe reads debconf's database, `/var/cache/debconf/config.dat` (and `passwords.dat` for a
`password` question), and the apply gives the line `<package> <question> <type> <value>` to
`debconf-set-selections` on its standard input, so the answer is never on a command line:

```
web1 (debian 12, arm64)
  + debconf tzdata/Areas                            set select "Etc"
  + package tzdata                                  install 2026f-0+deb12u1
  ~ debconf mysql-server/root_password              value: (secret) -> (secret)
```

A `secret` value, and any answer to a `password` question, is shown as `(secret)` in the plan and
the report, and the step's output is withheld. On a host other than Debian or Ubuntu a `debconf`
cannot be planned, the message naming the host's distribution. It has no `present`: debconf drops a
package's answers when the package is purged.

## upgrade

- **Title:** mode: `safe` or `full`
- **Fields:** `refresh` (index age, `1h`); `timeout` is `1h`
- **Providers:** as for `package`

`upgrade` upgrades every installed package that has a newer version, in one transaction. Its title
is the mode:

```fettle
upgrade "safe"
```

| Manager | `safe`: nothing is removed | `full`: what the upgrade needs may be installed, replaced or removed |
|---|---|---|
| apt | `apt-get upgrade` | `apt-get dist-upgrade` |
| dnf | `dnf upgrade` without obsoletes | `dnf upgrade` with obsoletes and `--allowerasing` |
| apk | `apk upgrade` | `apk upgrade --available` |
| zypper | `zypper update --no-allow-name-change` | `zypper dist-upgrade` |
| pacman | cannot be planned | `pacman -Syu` |
| pkg | cannot be planned | `pkg upgrade` |

pacman and pkg have no upgrade that promises to remove nothing, so on Arch Linux and FreeBSD write
`full`. openSUSE Tumbleweed is upgraded with `full` too; a `dist-upgrade` may remove an installed
package that no repository holds, and the plan lists it. A `safe` upgrade whose simulation removes a
package cannot be planned.

apt's `safe` installs no new package either, and keeps back an upgrade that needs one; dnf, apk and
zypper may install a new dependency in either mode. apt runs with `DEBIAN_FRONTEND=noninteractive` and
keeps a configuration file the administrator changed (`--force-confdef --force-confold`). Like a
package, it waits for the manager's lock, here for half its `timeout`, which is an hour by default:
30 minutes. Any other title is `E0295` at `fettle check`.

The probe asks the manager to simulate the upgrade (`apt-get -s`, `dnf check-update`, `apk upgrade
--simulate`, `zypper --dry-run`, `pacman -Sup`, `pkg upgrade -n`), and the plan lists every package it would touch under the resource:

```
web1 (debian 12, amd64)
  ~ upgrade full                                    2 to upgrade, 1 to install
      ~ libssl3 3.0.14-1~deb12u2 -> 3.0.15-1~deb12u1
      ~ openssl 3.0.14-1~deb12u2 -> 3.0.15-1~deb12u1
      + linux-image-6.1.0-28-amd64 6.1.119-1
```

Nothing to upgrade is no change. The package index is shared with `package`: it is refreshed at
most once a run, by whichever of them comes first, when it is older than the resource's `refresh`
(one hour unless set); the plan says `the index (older than 1h) is refreshed first`, and with
nothing pending on a stale index it plans `refresh the index (older than 1h) for newer versions`.
dnf and pkg keep their own metadata and are never refreshed. zypper simulates a `full` upgrade for root
only, so it is planned with `become`. On a host whose index a daily job refreshes
(unattended-upgrades), `refresh = 1d` keeps the plan quiet.

An `upgrade` comes after every `aptRepository`; next to `package` resources it goes where the
program declares it (`after` orders it otherwise). Declared before them, the packages install the
newest versions on an upgraded host; after them, it upgrades what they installed too. It may take
an hour unless its `timeout` says otherwise, since a package manager cut off midway leaves its work
half done.

An `upgrade` never reboots the host; a [`reboot`](system.md#reboot) after it does, when the host needs one.
Without it, the apply's ending says that a reboot is needed, whether or not the upgrade had
anything to do:

```
note: web1 upgrade safe: a reboot is required (/var/run/reboot-required,
  for libc6, linux-image-6.1.0-28-amd64)
```

(printed as one line). Debian and Ubuntu say so in `/var/run/reboot-required`; the RHEL family
through `needs-restarting -r` when it is installed (dnf-utils); openSUSE and SLES through `zypper
needs-rebooting`. On Alpine and Arch Linux, a running kernel whose modules are gone from
`/lib/modules` has been upgraded; on FreeBSD, one that is not what `freebsd-version -k` prints.

## aptRepository and rpmRepository

`aptRepository`:

- **Title:** name
- **Fields:** `uris`, `suites`, `components`, `architectures`, `key` (URL), `keySha256`, `present`
- **Providers:** apt (a deb822 `.sources` file and its key)

`rpmRepository`:

- **Title:** id
- **Fields:** `description` (the id), `baseurl`, `metalink` or `mirrorlist` (one needed), `enabled` (`true`), `gpgcheck` (`true`), `repoGpgcheck` (`false`), `key` (URL), `keySha256`, `present`
- **Providers:** dnf (a `.repo` file in `/etc/yum.repos.d` and its key, imported with `rpm --import`)

A vendor's repository is an `aptRepository` on Debian and Ubuntu and an `rpmRepository` on the
RHEL family and Fedora. Each names its signing key by URL and pins it by SHA-256. fettle
fetches an `https://` or `http://` key itself, on the machine it runs on, refuses it unless it
matches the pin, and sends it to the host, so the host needs neither `curl` nor `wget`; nothing
is written when the key does not match. A repository of
the other family cannot be planned, and the error names the host's manager, so a program for
both declares each under a test of `host.distro`:

```fettle
if host.distro is Rhel(_)
  rpmRepository "docker-ce"
    description = "Docker CE Stable"
    baseurl =
      "https://download.docker.com/linux/rhel/$$releasever/$$basearch/stable"
    key = "https://download.docker.com/linux/rhel/gpg"
    keySha256 =
      "e6c650e0700b1bf4868b693b30761b926844befc8a0acb7ac0dd9b1faf1b7423"
  package "docker-ce"
```

On a Rocky host the plan shows `+ rpmRepository docker-ce` with its URL as dnf reads it,
`https://download.docker.com/linux/rhel/$releasever/$basearch/stable`, and `+ package docker-ce`
as `install (not in the repositories yet)`; on a Debian host neither is declared.

An `rpmRepository`'s title is the repository id: its file is `/etc/yum.repos.d/<id>.repo`, its
section `[<id>]`.

| Field | Default | In the `.repo` file |
|---|---|---|
| `description` | the id | `name=`, one line |
| `baseurl` | | `baseurl=`, one URL |
| `metalink` | | `metalink=` |
| `mirrorlist` | | `mirrorlist=` |
| `enabled` | `true` | `enabled=1` or `0` |
| `gpgcheck` | `true` | `gpgcheck=1` or `0`: packages are signed |
| `repoGpgcheck` | `false` | `repo_gpgcheck=1` or `0`: the metadata is signed |
| `key`, `keySha256` | | `gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-<id>` |
| `present` | `true` | `false` removes the file and the key file |

One of `baseurl`, `metalink` and `mirrorlist` is needed, and not both `metalink` and
`mirrorlist`; each is an `https://`, `http://`, `ftp://` or `file:///` URL. The file is written
whole, so a line edited by hand shows in the plan as a diff and is put back.

**dnf's variables are written with `$$`.** `$releasever`, `$basearch` and the others are dnf's,
expanded on each host; in a fettle string `$name` is fettle's, and `$$` is a literal `$`. So
`$$releasever` reaches the file as `$releasever`. Written alone, `$releasever` is `E0201` at
`fettle check`:

```
error[E0201]: there is no value `releasever`
 --> main.fettle:3:45
  |
3 |     baseurl = "https://repo.example.com/el/$releasever/$$basearch"
  |                                             ^^^^^^^^^^ unknown name
  |
help: dnf's variable is written `$$releasever`, leaving `$releasever` to dnf
```

**The key.** It is kept as `/etc/pki/rpm-gpg/RPM-GPG-KEY-<id>` and imported with `rpm --import`
whenever the repository is written, so dnf trusts it before it first reads the repository, and
the plan says when it changes, with the first 12 digits of each hash (`key <old> -> <new>`). It
must be ASCII-armored (`-----BEGIN PGP PUBLIC KEY BLOCK-----`), as rpm imports no other kind.

**Where the key comes from.** For both kinds, a key at an `https://` or `http://` URL is
fetched by fettle, following redirects, within 30 seconds to connect and 60 in all; the host is
never told the URL. A failed fetch, a key that is not the pin, and (for rpm) a key that is not
armored each fail the repository before anything is written. Each message names the URL: `the
key at <url> cannot be fetched:` and why (the server's status, a timeout, a refused
connection), or `the key at <url> has SHA-256 <actual>, not the pinned <expected>`.

A `file:///` URL names a file on the host, as a `file:///` repository does to apt and dnf; the
host copies it and checks the pin itself. That serves a host that reaches no vendor: put the key
there with a `file` first.

A repository that checks no signatures (`gpgcheck = false`, `repoGpgcheck` off) needs no key;
one that checks either needs one.

**No refresh.** dnf reads a new repository's metadata, and a changed one's, the next time it
runs, so nothing is refreshed: a package only the repository holds plans as `install (not in the
repositories yet)` and installs in the same apply.

**Removing.** `present = false` removes the `.repo` file and the key file. The key stays in rpm's
database, since another repository or an installed package may be checked against it; remove it
with a `command` running `rpm -e gpg-pubkey-<keyid>` when nothing needs it. Module streams
(`dnf module`) are not managed.
