---
title: Versions
summary: What is new in each fettle version, and what to change in a program when you upgrade.
weight: 80
---

`fettle --version` prints the version you have, and `brew upgrade fettle` installs the newest. The
other pages describe the newest version. The notes of earlier versions are with their
[releases](https://github.com/fettleops/fettle/releases).

## 0.0.9 {#v0-0-9}

fettle 0.0.9 makes `upgrade "safe"` work on dnf hosts where a newer package replaces another one, and
says which program holds the package manager's lock while an apply waits for it.

### What may break {#v0-0-9-breaks}

**Packages:**

- `upgrade "safe"` on a dnf host now removes a package that the newer version of another installed one
  [replaces](kinds/system-packages.md#upgrade). fettle 0.0.8 refused to plan such a host. Look for
  `(replaced by …)` in the plan before you apply. Any other removal is still refused.

### New {#v0-0-9-new}

- A plan of an `upgrade` says [what replaces a package](kinds/system-packages.md#upgrade) that goes, with
  `safe` and with `full`, on dnf hosts and on Arch Linux.
- An apply that waits for the [package manager's lock](kinds/system-packages.md#the-package-managers-lock)
  says which program has it, such as `unattended-upgrade` on a new Ubuntu host, and how long it may wait.
  Before, it waited without a word. Not on Arch Linux and FreeBSD.

## 0.0.8 {#v0-0-8}

fettle 0.0.8 manages openSUSE, Arch Linux and FreeBSD hosts, groups resources in recovery blocks, runs
steps on another host in the middle of an apply, and goes on after a lost connection. It also fixes a
leak of the sudo password. Upgrade, then run `fettle check` and read
[what may break](#v0-0-8-breaks).

### Security: the sudo password in managed files {#v0-0-8-security}

**You are affected** if a host uses `become = SudoPassword(…)` and sudo there does not ask for the
password, for example because the account has `NOPASSWD` or logs in as root. fettle 0.0.7 and every
version before it then wrote the sudo password as the first line of files it managed, and passed it to
commands that read standard input. Such an apply typically reported those files as failed, with `it did
not converge: content`.

**To tell**, look for the password as the first line of managed files on those hosts, and in anything
your commands stored from their input. Look in sudo's own input logs too, if you keep them.

**What to do:**

1. Upgrade fettle.
2. Change that password.
3. Apply again, which rewrites the files.
4. Remove any copies that are left, such as backups and logs.

Until you upgrade, use `become = Sudo` on hosts where sudo needs no password.

### What may break {#v0-0-8-breaks}

`fettle check` and `fettle plan` change nothing on a host, so run both before the first `apply`.

**`fettle check` refuses more.** These mistakes were found only when a host was planned, or not at all.
They are now errors wherever they are written out, also under a condition that is never true:

| Mistake | Code |
|---|---|
| Two sources for one thing, such as `content` and `source` of a `file` | [E0430](errors.md#e0430) |
| A missing field, such as the `target` of a `symlink` or the `key` of an `aptRepository` | [E0245](errors.md#e0245) |
| A `validate` that does not name the file it checks | [E0431](errors.md#e0431) |
| `.stdin(…)` on a `validate`, a guard or the command of a `cron` | [E0432](errors.md#e0432) |
| A URL, an archive's name, a repository's field, a line, an account's or a package's name that cannot be used | [E0433](errors.md#e0433) to [E0439](errors.md#e0439) |
| A `command` with `always = false` and no guard or trigger, which would never run | [E0222](errors.md#e0222) |
| A pattern of a `lineInFile` or `blockInFile` that the hosts' `awk`s read differently, such as one with `\b` | [E0256](errors.md#e0256) |
| A resource, a `for` or an `if` inside a resource's block, which was dropped without a word | [E0234](errors.md#e0234) |
| `secret.command`, `secret.file` or `secret.env` in a package | [E0283](errors.md#e0283) |

**Programs that declare kinds:**

- Every kind's resource now has `present`, `unless`, `onlyIf` and `mayFail`. A kind that declares a
  parameter `present` is [E0370](errors.md#e0370), and one of the other names is
  [E0280](errors.md#e0280). Use [`exists` and `remove`](custom-kinds.md#the-parts) in place of a
  `present` of your own. A `val` in a kind cannot have one of those two names
  ([E0303](errors.md#e0303)).
- `debconf`, `groupMember`, `kernelModule`, `knownHost`, `seboolean`, `sefcontext` and `selinux` are
  built-in kinds, so a kind of your own needs another name ([E0276](errors.md#e0276)).

**Packages:** `postgresql` 0.1.0 and `ufw` 0.1.0 do not work with fettle 0.0.8. Set their versions to
0.2.0 and 0.1.1, and run `fettle get`. Programs that use them need no other change.

**Programs that read facts:** `host.distro` can be `Suse(…)` and `host.init` can be `BsdRc`, so a `match`
that lists every case and has no `_` lacks one ([E0204](errors.md#e0204)). An openSUSE or SLES host was
`Other(…)` before.

**Hosts and applies:**

- An apply needs `flock` or `lockf` on the host, for
  [the apply lock](plan-and-apply.md#one-apply-at-a-time), and a second apply to the same host waits.
- A new file whose `content` is a secret is made 0600 where the program gives no `mode`. It was 0644.
- A `service` that does not [stay up](kinds/services.md#a-service-that-does-not-stay-up) after a start,
  a restart or a reload fails the resource.
- A `purge` runs after everything else, and only when nothing on the host failed.
- `upgrade "safe"` on a dnf host cannot be planned where the upgrade
  [would remove a package](kinds/system-packages.md#upgrade). It used to remove it without saying so.
- A step that runs past its `timeout` is [ended on the host](plan-and-apply.md#timeouts). It used to run
  on.
- A file the login cannot read is [not replaced](kinds/files.md#what-a-replaced-file-keeps).

### Fixed: an old package index taken for a fresh one {#v0-0-8-index}

fettle 0.0.7 reads the age of apt's index from a directory that other programs touch as well. On a new
cloud image the index can be months old and look fresh. fettle then does not refresh it, and installs
fail with `404 Not Found`. Version 0.0.8 counts [from the last refresh that is known to have
succeeded](kinds/system-packages.md#the-package-index). An install that still meets a file the archive no
longer has is made once more after a refresh.

If you stay on 0.0.7, run `apt-get update` on such a host before the first apply.

### New {#v0-0-8-new}

**Systems**

- openSUSE and SLES, Arch Linux and FreeBSD: their packages, services, accounts and settings.
  [Supported systems](supported-systems.md) says which versions are tested, and how.
- A system made from one fettle knows, such as CloudLinux or Linux Mint, is managed
  [with that one's tools](supported-systems.md#derivatives).
- [`Su` and `SuPassword`](reaching-a-host.md#su) make fettle root on a host with neither sudo nor doas.

**Order and recovery**

- [`before`, `try`, `rescue` and `always`](plan-and-apply.md#recovery) say what to do before a group of
  resources, when it fails, and in any case. `mayFail = true` lets
  [one resource fail](plan-and-apply.md#failures-that-are-allowed).
- [`at "lb1"`](at-blocks.md) applies resources on another host at that point, such as taking a server out
  of a load balancer.
- [`once`](plan-and-apply.md#once-for-the-whole-run) runs a block on one host of the run while the others
  wait, for a database migration.
- `val name =` before a `for`, an `if` or a `match` [names all its resources](language.md#naming-a-blocks-resources)
  for `on` and `after`.
- `unless` and `onlyIf` work [on every resource](kinds/_index.md#guards-on-every-resource).

**Kinds**

- [`groupMember`](kinds/users.md#groupmember): one user in one group.
- [`knownHost`](kinds/users.md#knownhost): the pinned keys of an SSH server.
- [`debconf`](kinds/system-packages.md#debconf): the answer to a question a Debian package asks.
- [`kernelModule`](kinds/system.md#kernelmodule): a kernel module, now and at every boot.
- [`selinux`, `seboolean` and `sefcontext`](kinds/system.md#selinux-selinux-seboolean-and-sefcontext):
  SELinux's mode, booleans and file contexts.

**Fields**

- A `package` installs [from a `.deb` or `.rpm` file](kinds/package-files.md) of the project, on the host
  or at a URL, and `hold` [keeps it](kinds/system-packages.md#a-held-package) at its version.
- A `command` takes [`dir`, `environment` and `user`](kinds/commands.md#where-with-what-and-as-whom-a-command-runs).
- A `download` takes [`sha256From`](kinds/downloads.md#download), the release's published checksum file.
- A `waitFor` on a URL takes a list of statuses and [`insecure`](kinds/commands.md#waitfor).
- A `source` may be [relative to the project](kinds/files.md#files-of-the-project).

**Language and facts**

- [`host.file(path)`](facts.md#files) reads a file on the host at plan time, and
  [`host.hasPackage(name)`](facts.md#packages) says whether a package is installed. `host.codename` is
  the [release's codename](facts.md#codenames).
- Templates [render fragments](command-line.md#fragments), and `${managed.comment()}` writes a
  [header](command-line.md#the-managed-file-header) that says who manages the file.
- [JSON values](language.md#json-values), [references to resources](language.md#references-to-resources-ref),
  and the [types of a `val` or an expression](language.md#writing-a-values-type), tuples among them.
- A kind says which parameters [identify its resource](custom-kinds.md#parameters-that-identify-a-resource).
- `fettle graph` takes the facts of an `at` block's target with
  [`--facts lb1=lb1.json`](command-line.md#graph).

**When something goes wrong**

- One apply at a time works on a host. A [second one waits](plan-and-apply.md#one-apply-at-a-time) and
  names the first.
- After a [lost connection](plan-and-apply.md#a-lost-connection) or a [restart of the
  host](plan-and-apply.md#restarted), the apply waits up to ten minutes for the host and goes on.
- A failure that passes, such as a server that answers 503 or a lock another program holds, is
  [tried again](plan-and-apply.md#what-fettle-tries-again-by-itself).
- An account that was cut off [while it was being made](kinds/users.md#user) is finished by the next
  apply.
- An apply [ends with notes](plan-and-apply.md#notes) of what it left out, and of a reboot that is
  required.

**On the host**

- A replaced file [keeps its access control list, attributes and SELinux
  label](kinds/files.md#what-a-replaced-file-keeps), and a new one gets the label the policy has for its
  path.
- A repository's signing key is [fetched by fettle](kinds/system-packages.md#the-signing-key), so a new
  host needs no `curl` for it.
- Control characters in text from a host or a file are [shown, never sent to the
  terminal](../security-model/_index.md).
