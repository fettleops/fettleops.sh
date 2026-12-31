---
title: Supported systems
summary: The systems fettle is tested on and how, what a host needs, and what happens on a system that is not listed.
weight: 15
---

A system is supported when fettle's own tests run on it. What each resource kind does on a system,
and which it is not for, is under Providers in [resource kinds](kinds/_index.md).

## Tested systems {#tested}

| System | Container | Server |
|---|---|---|
| Debian 12, 13 | yes | yes |
| Ubuntu 22.04, 24.04, 26.04 | yes | yes |
| Rocky Linux 8, 9, 10 | yes | yes |
| AlmaLinux 8, 9, 10 | yes | yes |
| Fedora 43, 44 | yes | yes |
| openSUSE Leap 16.0 | yes | no |
| Alpine Linux 3.20 | yes | no |
| Arch Linux | yes | no |
| FreeBSD 14.5 | no | yes, on UFS and on ZFS |
| FreeBSD 15.0 | no | yes, on UFS and on ZFS |

Container
: The integration tests reach the system over SSH in a container that runs its own init system, on arm64. They plan, apply and plan again, and look at what is on the host. AlmaLinux has a smaller set, as it is rebuilt from the same sources as Rocky Linux. Arch Linux is tested as Arch Linux ARM. [The coverage table](https://github.com/fettleops/fettle/blob/dev/tests/integration/COVERAGE.md) says which kinds are tested on which system, and where the gaps are.

Server
: fettle runs against a virtual server on amd64, installed from the provider's image of the system. This is where a restart, a new kernel, kernel modules and SELinux in enforcing mode are tested, which a container cannot show. On Linux a [whole server](../examples/_index.md) is set up and planned again; on FreeBSD each test applies one resource or a few.

Red Hat Enterprise Linux, CentOS Stream, SLES and openSUSE Tumbleweed have the tools of a system in
the table, and fettle knows them by name, but they are not tested.

fettle itself runs on macOS with Apple silicon. With `--local` it also applies a program to the Mac it
runs on.

## What a host needs {#host}

Nothing is installed on a host for fettle. It uses what the systems above have:

| For | The host needs |
|---|---|
| every run | `sshd`, a POSIX `/bin/sh`, and [the usual utilities](#utilities) |
| changes that need root | [`sudo`, `doas` or `su`](reaching-a-host.md#running-as-root-become), or a login as `root` |
| `apply` | `flock` (util-linux, or BusyBox's), or a `lockf` that locks an open file, in FreeBSD's base system since 13.3 and 14.1 |
| running something [as another user](kinds/commands.md#command) | `su` |
| [`recurse`](kinds/files.md#directory-with-recurse) on a directory | `find` |

- The processor is amd64 or arm64. On another, the host cannot be planned: `fettle does not manage
  the architecture`.
- The login shell may be sh, bash, zsh, fish, csh or tcsh. fettle hands its scripts to `/bin/sh`.
- A host without the program `timeout` keeps [the apply lock](plan-and-apply.md#one-apply-at-a-time)
  of an apply that stopped answering for as long as its connection stands, and not for a minute.
- A kind that uses a program of its own, such as `git` or `curl`, names it on its page.

### The utilities {#utilities}

fettle's scripts use `awk`, `cat`, `cksum`, `cut`, `date`, `dirname`, `grep`, `head`, `id`, `ls`,
`mktemp`, `od`, `readlink`, `sed`, `sort`, `stat`, `tail`, `tr`, `uname` and `wc`, and one of `sha256sum`,
`shasum` and `openssl`. Every Linux system in the table has them in its smallest installation. A host that
lacks one is not planned, and fettle names [what is missing](../troubleshooting/_index.md#missing-programs).

## Systems made from another {#derivatives}

A Linux system that fettle does not know by name is `Other("<id>")` in
[`host.distro`](facts.md#the-system), with the `ID` of its `/etc/os-release`. Its packages,
repositories, upgrades and locales are then managed with the tools of the first system fettle knows
in the file's `ID_LIKE`. `fettle facts` shows which that is:

```
distro           Other(cloudlinux), like Rhel
```

- **It is not tested**, unless it is in the table above.
- **The program sees only the name.** `host.distro is Rhel(_)` is false on CloudLinux. The names and
  versions of packages may differ from those of the system it is made from, so a role that is to work
  there says so with `host.distro is Other("cloudlinux")`.
- **One whose `/usr` is mounted read-only** (SLE Micro, SteamOS) gets no packages: its system is
  replaced as a whole, and a `package` there cannot be planned.
- **One without a known name in `ID_LIKE`** gets everything that does not depend on the
  distribution: files, commands, users, services.

A host of the Red Hat family without `dnf`, such as release 7, cannot have its packages managed, and
the plan says that `dnf` is not on it.
