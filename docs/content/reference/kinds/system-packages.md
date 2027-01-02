---
title: System packages
summary: The package, debconf, upgrade, aptRepository and rpmRepository resource kinds.
weight: 30
---

## package

- **Title:** name
- **Providers:** apt (Debian, Ubuntu), dnf (RHEL family, Fedora), apk (Alpine), zypper (openSUSE, SLES), [pacman](#packages-on-arch-linux) (Arch Linux), [pkg](#packages-on-freebsd) (FreeBSD)

A `package` is one package of the system's package manager, by the name the manager gives it. It is
installed from the host's repositories, or [from a file](package-files.md), a `.deb` or an `.rpm`:

```fettle
package "nginx"

package "curl"
  version = "latest"

package "redis-server"
  version = "5:7.0.15-1~deb12u7"

package "nano"
  present = false
```

```
web1 (debian 12, arm64)
  + package nginx                                   install 1.22.1-9+deb12u12
  + package curl                                    install 7.88.1-10+deb12u15
  + package redis-server                            install 5:7.0.15-1~deb12u7
  - package nano                                    remove 7.2-1+deb12u1
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `present` | `bool` | `true` | no | `false` removes the package |
| `version` | `string` | none | no | One exact version, or `"latest"` for the newest the repositories hold |
| `refresh` | `duration` | `1h` | no | How old the [package index](#the-package-index) may be before it is refreshed |
| `hold` | `bool` | none | no | `true` [keeps the package](#a-held-package) at its version, `false` releases it |
| `source` | path | none | no | The package's file, a [file of the project](files.md#files-of-the-project): a `.deb` or an `.rpm` |
| `path` | `path` | none | no | The package's file on the host |
| `url` | `string` | none | no | The package's file at a URL, which the host fetches |
| `sha256` | `string` | none | for a `url` | The SHA-256 the file must have. A signed `.rpm` may do without |
| `sha256From` | `string` | none | no | In place of `sha256`: the `https://` URL of a checksum file that lists the file of `url` |
| `gpgcheck` | `bool` | `true` | no | `false` installs an `.rpm` file without checking its signature |

Without `version`, any version installed is as declared: a `package` never upgrades one that is there.
`version = "latest"` upgrades it whenever the index holds a newer one. An exact version that is not
the one installed replaces it, by an older one too. A title is one package's name, and a `version` one
version: anything else is `E0439`.

A package names one of `source`, `path` and `url` at most (`E0415`). The last three fields check that
file, and are an error on a package that names none (`E0418`). [Packages from a file](package-files.md)
says how a file is checked, and which version stays when the host has another: an older one is upgraded.

A host's packages are probed in one command, and those next to each other install in one
transaction. Packages come after every `aptRepository` and `rpmRepository`.

### The package index

The index is refreshed when something is to be installed or upgraded and it is older than `refresh`,
at most once a run. A changed apt repository refreshes it too.

The index is as old as the last refresh that is known to have succeeded. On apt that is the time of
`/var/lib/apt/periodic/update-success-stamp`, which fettle's refresh and Ubuntu's own touch; zypper
and pacman have a stamp of fettle's own, and apk's index tells its age itself. An index whose age is
not known is refreshed, so a host refreshed by hand may be refreshed once more. dnf and pkg keep
their own metadata fresh, and `refresh` has nothing to do there.

A fresh index can still list a file that a newer version has replaced in the archive. An install or
upgrade that fails for this is made once more after a refresh, and the apply says `the host's package
index lists a file the archive no longer has; refreshing the index`. Where the version installed is
then not the one planned, a note names both. An exact `version` that is gone fails. On pacman a
`package` fails instead, as only an `upgrade "full"` refreshes there.

### Packages the host's repositories do not hold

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

### The package manager's lock

When another process holds the package manager's lock, as unattended-upgrades does for minutes
on a freshly booted Ubuntu, each install, removal and index refresh waits for it for half the
resource's `timeout`: five minutes by default, 15 minutes with `timeout = 30m`. A lock still held
then fails the resource with the manager's own message. While it waits, the apply says which program
has the lock:

```
web1  locked  upgrade safe: unattended-upgrade (process 2311) holds the package
manager's lock; waiting up to 30m for it
```

pacman's lock and that of FreeBSD's pkg do not tell who has them, so there fettle waits without that line.

apt waits through
`-o DPkg::Lock::Timeout` (apt 1.9.11 and later: Debian 11, Ubuntu 20.04), apk through `--wait`,
zypper through `ZYPP_LOCK_TIMEOUT`, pkg through `LOCK_RETRIES`, and dnf waits for its own lock. pacman
has no such option, so fettle waits until `/var/lib/pacman/db.lck` is gone before it runs pacman; one
left behind by a pacman that was killed fails with pacman's message, which says how to remove it. An `upgrade` waits for half its own `timeout`, 30 minutes by
default. `--host-timeout` bounds the whole host, the wait included.

### Packages on openSUSE and SLES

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

Where the base system is installed as packages, as on FreeBSD 15, an `upgrade "full"` upgrades it too,
the kernel included. On FreeBSD 14 it upgrades the ports only: patches of the base system come with
`freebsd-update`, which fettle has no kind for.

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
- **Providers:** `debconf-set-selections` (Debian, Ubuntu)

`debconf` answers a question a Debian or Ubuntu package asks, as an installer would, so the package
installs without asking it. Its title is the question:

```fettle
debconf "tzdata/Areas"
  type = "select"
  value = "Etc"

package "tzdata"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `type` | `string` | none | yes | The question's type: `boolean`, `error`, `multiselect`, `note`, `password`, `select`, `string`, `text` or `title` (`E0407`) |
| `value` | `string` or `secret` | none | yes | The answer, on one line; for a `boolean`, `"true"` or `"false"` (`E0409`) |
| `package` | `string` | the title before its `/` | no | The package that asks the question |

The question belongs to the package named by its part before `/`, here `tzdata`; `package` names
another when it differs (`shared/accepted-oracle-license-v1-1` is asked by `oracle-java8-installer`). An
answer comes before the `package` it belongs to, wherever it is declared. A title that is not
`<owner>/<name>` is `E0408`, and a `package` that is no package's name `E0439`.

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
- **Providers:** as for `package`

`upgrade` upgrades every installed package that has a newer version, in one transaction. Its title
is the mode:

```fettle
upgrade "safe"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `refresh` | `duration` | `1h` | no | How old the [package index](#the-package-index) may be before it is refreshed |

Its `timeout`, a field every kind takes, is `1h` unless set.

| Manager | `safe`: no package is removed unless an upgraded one replaces it | `full`: what the upgrade needs may be installed, replaced or removed |
|---|---|---|
| apt | `apt-get upgrade` | `apt-get dist-upgrade` |
| dnf | `dnf upgrade` without obsoletes | `dnf upgrade` with obsoletes and `--allowerasing` |
| apk | `apk upgrade` | `apk upgrade --available` |
| zypper | `zypper update --no-allow-name-change` | `zypper dist-upgrade` |
| pacman | cannot be planned | `pacman -Syu` |
| pkg | cannot be planned | `pkg upgrade` |

pacman and pkg have no upgrade that keeps to what `safe` promises, so on Arch Linux and FreeBSD write
`full`. openSUSE Tumbleweed is upgraded with `full` too; a `dist-upgrade` may remove an installed
package that no repository holds, and the plan lists it.

On dnf hosts, the newer version of an installed package may replace another installed one. Both modes
then remove the replaced package, and the plan says what replaces it. Here on Rocky Linux 9, a newer
`rsyslog` replaces `rsyslog-logrotate`:

```
web1 (rhel 9, arm64)
  ~ upgrade safe                                    1 to upgrade, 1 to remove
      ~ rsyslog 8.2510.0-2.el9 -> 8.2604.0-4.el9_9.1
      - rsyslog-logrotate 8.2510.0-2.el9 (replaced by rsyslog)

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions.
```

A new host installed from the Rocky Linux 9 or the Rocky Linux 10 image also has
`fwupd-plugin-flashrom`, which `fwupd` replaces. Where another installed package still needs the one that
is replaced, dnf refuses the `safe` upgrade: the resource fails with dnf's words, and nothing is upgraded
or removed.

A `safe` upgrade that would remove any other package cannot be planned: ``the upgrade would remove `…`,
which `safe` does not``. `upgrade "full"` lists such a package in the plan, and removes it. apt and apk do
not say what replaces a package, so `safe` refuses every removal there, and `full` lists it without
`(replaced by …)`.

Three more cases on dnf hosts:

- **A package that was split.** Its own newer version replaces it by several parts. Both modes upgrade it
  and install the parts beside it.
- **A package that only one not yet installed would replace.** `safe` leaves it as it is, and `full`
  replaces it.
- **A replacement that only a new dependency brings.** The plan does not see it, so dnf may still
  remove that package.

apt's `safe` installs no new package either, and keeps back an upgrade that needs one; dnf, apk and
zypper may install a new dependency in either mode, which the plan for a dnf host does not list. apt runs with `DEBIAN_FRONTEND=noninteractive` and
keeps a configuration file the administrator changed (`--force-confdef --force-confold`). Like a
package, it waits for the manager's lock, here for half its `timeout`, which is an hour by default:
30 minutes. Any other title is `E0295` at `fettle check`.

The probe asks the manager what the upgrade would do (`apt-get -s`, `dnf check-update` with `dnf list
--obsoletes`, `apk upgrade --simulate`, `zypper --dry-run`, `pacman -Sup`, `pkg upgrade -n`), and the
plan lists every package it would touch under the resource:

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
Without it, the [apply's ending](../plan-and-apply.md#notes) says that a reboot is needed, whether or
not the upgrade had anything to do:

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
- **Providers:** apt (a deb822 `.sources` file and its key)

`rpmRepository`:

- **Title:** id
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

### Fields of an aptRepository

```fettle
aptRepository "docker"
  uris = ["https://download.docker.com/linux/debian"]
  suites = ["bookworm"]
  components = ["stable"]
  key = "https://download.docker.com/linux/debian/gpg"
  keySha256 =
    "1500c1f56fa9e26b9b8f42452a553675796ade0807cdce11975eb98170b3a570"

package "docker-ce"
```

```
web1 (debian 12, arm64)
  + aptRepository docker
 https://download.docker.com/linux/debian bookworm stable
  + package docker-ce                               install (not in the
 repositories yet)
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `uris` | `[string]` | none | unless absent | The addresses of the archive |
| `suites` | `[string]` | none | unless absent | The suites, such as `bookworm`; or exact paths, each ending in `/` |
| `components` | `[string]` | none | unless each suite is a path | The components, such as `main` |
| `architectures` | `[string]` | all of the host's | no | The architectures to read, such as `amd64` |
| `key` | `string` | none | unless absent | The URL of the [signing key](#the-signing-key) |
| `keySha256` | `string` | none | unless absent | The SHA-256 the key must have, 64 lower-case hexadecimal digits |
| `present` | `bool` | `true` | no | `false` removes the repository's file and its key |

The title is the name of its file, `/etc/apt/sources.list.d/<name>.sources`: letters, digits, `_`, `-`
and `.`. The key is kept in `/etc/apt/keyrings`, and the file names it, so it vouches for this
repository alone. The index is refreshed once the repositories declared next to each other are written.

### Fields of an rpmRepository

The title is the repository id: its file is `/etc/yum.repos.d/<id>.repo`, its section `[<id>]`.

| Field | Type | Default | Required | Meaning, and its line in the `.repo` file |
|---|---|---|---|---|
| `description` | `string` | the id | no | The repository's name, on one line: `name=` |
| `baseurl` | `string` | none | one of three | The repository's URL: `baseurl=` |
| `metalink` | `string` | none | one of three | The URL of a metalink file: `metalink=` |
| `mirrorlist` | `string` | none | one of three | The URL of a list of mirrors: `mirrorlist=` |
| `enabled` | `bool` | `true` | no | Whether dnf uses it: `enabled=1` or `0` |
| `gpgcheck` | `bool` | `true` | no | Whether packages must be signed: `gpgcheck=1` or `0` |
| `repoGpgcheck` | `bool` | `false` | no | Whether the metadata must be signed: `repo_gpgcheck=1` or `0` |
| `key` | `string` | none | to check signatures | The URL of the [signing key](#the-signing-key): `gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-<id>` |
| `keySha256` | `string` | none | with a `key` | The SHA-256 the key must have, 64 lower-case hexadecimal digits |
| `present` | `bool` | `true` | no | `false` removes the file and the key file |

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

### What `fettle check` refuses

It finds these where a value is written out, and the plan where one is computed:

- a present repository without a field it needs: `uris`, `suites`, `key` or `keySha256` of an
  `aptRepository`; an address, or a `key` with its `keySha256` where signatures are checked, of an
  `rpmRepository` (`E0245`);
- `metalink` beside `mirrorlist` (`E0430`);
- an address of an `rpmRepository`, or a `key`, that is no URL of the schemes named here (`E0433`);
- a `keySha256` that is not 64 lower-case hexadecimal digits (`E0275`);
- a title, or a word of `uris`, `suites`, `components` or `architectures`, that cannot stand in the
  file, and an `aptRepository` with no `components` whose suites are not paths (`E0435`).

### The signing key

An `rpmRepository`'s key is kept as `/etc/pki/rpm-gpg/RPM-GPG-KEY-<id>` and imported with `rpm --import`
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

An `rpmRepository` that checks no signatures (`gpgcheck = false`, `repoGpgcheck` off) needs no key;
one that checks either needs one. An `aptRepository` always needs one.

### After a repository changes, and when it is removed

**No refresh with dnf.** dnf reads a new repository's metadata, and a changed one's, the next time it
runs, so nothing is refreshed: a package only the repository holds plans as `install (not in the
repositories yet)` and installs in the same apply.

**Removing an rpmRepository.** `present = false` removes the `.repo` file and the key file. The key stays in rpm's
database, since another repository or an installed package may be checked against it; remove it
with a `command` running `rpm -e gpg-pubkey-<keyid>` when nothing needs it. Module streams
(`dnf module`) are not managed.
