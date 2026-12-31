---
title: System settings
summary: Kernel settings and modules, host name, time zone, locale, mounts, reboot and SELinux.
weight: 90
---

## sysctl

- **Title:** the setting's key, written with dots (`net.ipv4.ip_forward`)
- **Providers:** `/proc/sys` and a drop-in in `/etc/sysctl.d`; on FreeBSD `sysctl` and a line of
  `/etc/sysctl.conf`

A `sysctl` is a kernel setting, set now and at every boot, as Ansible's `sysctl` with
`sysctl_set=yes` sets it:

```fettle
sysctl "net.ipv4.ip_forward"
  value = "1"

sysctl "net.ipv4.tcp_rmem"
  value = "4096 87380 6291456"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `value` | `string` | none | unless `present = false` | The setting's value, one line |
| `present` | `bool` | `true` | no | `false` takes the setting out of what is set at boot |

A dot inside a name is written as a slash, as `sysctl` takes it: `net.ipv4.conf.eth0/100.rp_filter`
is the interface `eth0.100`'s. The running value is the setting's file
under `/proc/sys`, written as `sysctl -w` writes it, so the host needs no `sysctl` program. The
value at boot is the drop-in `/etc/sysctl.d/99-fettle-<key>.conf`, one file a key, holding a
comment and `key = value`; systemd-sysctl and OpenRC's `sysctl` service read it at boot. The
running value is set first, so a value the kernel refuses fails the resource and is never kept for
the next boot. A setting of several values compares with single spaces between them, as the
kernel separates them with tabs.

```
  + sysctl net.ipv4.ip_forward                      0 -> 1
  ~ sysctl vm.swappiness                            10 at boot
```

`10 at boot` says the running value is right and only the drop-in differs. `present = false`
removes the drop-in; the running value stays until the next boot. A key the running kernel does
not have cannot be planned, unless a `kernelModule`, `package`, `command` or `archive` before it may
still load what makes it (`kernelModule "br_netfilter"`): it then plans `(not in the running
kernel yet)` and is judged again at apply. A key or a `value` the checker can see is wrong is
`E0299`.

### Kernel settings on FreeBSD

The running value is read and set with `sysctl`, and the value at boot is a line of
`/etc/sysctl.conf`. The last line that sets a key decides, and `/etc/sysctl.conf.local` is read after
`/etc/sysctl.conf`, so fettle changes that line where it stands, or adds one at the end of
`/etc/sysctl.conf`. Other lines and comments stay. `present = false` removes the key's lines from
both files.

A setting that is read only cannot be planned. Nor can one that only the loader sets, such as
`kern.maxproc`: declare its line in `/boot/loader.conf` with a `lineInFile`, and restart the host.
Numbers may be written as `sysctl` takes them, so `0x10` is 16. Where the kernel keeps another value
than the one declared, as when it rounds a size, the resource fails, names the value the kernel made
of it, sets the old one back and writes nothing for the next boot. Declare the value as the kernel
keeps it.

## kernelModule

- **Title:** the module's name (`br_netfilter`)
- **Providers:** `modprobe`, `/etc/modules-load.d` and `/etc/modprobe.d`; on FreeBSD `kldload` and
  `kld_list`

A `kernelModule` is a kernel module loaded now and at every boot, as Ansible's
`community.general.modprobe` with `persistent: present` loads it:

```fettle
kernelModule "br_netfilter"

kernelModule "loop"
  params = {"max_loop": "64"}

sysctl "net.bridge.bridge-nf-call-iptables"
  value = "1"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `params` | `{string: string}` | none | no | The module's options and their values, each one word |
| `persistent` | `bool` | `true` | no | `false` loads it now and leaves what is loaded at boot alone |
| `present` | `bool` | `true` | no | `false` unloads the module and no longer loads it at boot |

The module is loaded with `modprobe` and its `params`, then kept for the next boot by
`/etc/modules-load.d/<name>.conf`, which systemd-modules-load and OpenRC's `modules` service read.
Where `params` are given, `/etc/modprobe.d/<name>.conf` holds them as `options <name> key=value`,
so they hold whoever loads the module; with none, that file is left as it is. Both files start with
fettle's comment. The module is loaded first, so one that does not load fails the resource and is
never kept for the next boot. `persistent = false` loads it now only, and leaves the boot files as
they are.

```
  + kernelModule br_netfilter                       load
  + kernelModule loop                               load max_loop=64
  ~ kernelModule overlay                            at boot
```

`at boot` says the module is loaded and only its files differ. The probe reads `/proc/modules`
and the running kernel's `modules.builtin`, so it needs no program. A module built into the kernel
counts as loaded; it takes no `params` (its options go on the kernel's command line, as
`ext4.x=1`), and cannot be unloaded. A module already loaded is not loaded again for new
`params`, since unloading a module in use breaks what uses it: the apply's report notes
`` `loop` is loaded with max_loop=8; max_loop=64 takes effect when it is loaded again ``.

`present = false` unloads the module with `modprobe -r` and removes both files; one in use fails
with `modprobe`'s own words.

A host that cannot load the module cannot plan it, and says why. A container shares its host's
kernel and has no `/lib/modules` of its own: `` `br_netfilter` is not loaded, and this host has no
modules for its running kernel 6.8.0-117-generic (no /lib/modules/6.8.0-117-generic): a container
shares its host's kernel, so load the module on the host ``. A module the host's kernel has
already loaded needs neither, so a container's boot files are still written. A kernel with
`kernel.modules_disabled` set loads nothing until it restarts. A host with no `modprobe` waits for
a `package` before it (`(modprobe is not installed yet)`); with none, the plan says to declare
`package "kmod"`.

A `sysctl` of the module's, such as `br_netfilter`'s `net.bridge.*`, after the `kernelModule`
plans `(not in the running kernel yet)` and is set once the module is loaded. A name that is not a
module's, or an option's name or value `modprobe` would not take, is `E0411`.

### Kernel modules on FreeBSD

The module is loaded with `kldload` and kept for the next boot by its name in `kld_list`, the list
rc's `kld` reads from `/etc/rc.conf`, which it shares with others: only the module's own entry is
added or taken out. The title is any name `kldload` takes, the file's (`if_re`) or the interface's
(`re`). `present = false` unloads it with `kldunload`.

A module built into the kernel, or loaded by the boot loader (`zfs_load="YES"` in
`/boot/loader.conf`), is there at every start and gets no entry. One the boot loader loads cannot be
declared absent while that line is there: take the line out first. FreeBSD's modules take no options
when they are loaded, so `params` cannot be planned; their settings are `sysctl`s, or tunables in
`/boot/loader.conf`.

A module the host does not have cannot be planned, unless a `package`, `command`, `archive` or `file`
before it may bring it (`(not on the host yet)`). Nor can one that another loaded module needs be
unloaded: declare both absent, the one that needs it last, as removals run in reverse. A jail loads
and unloads no modules: declare the module on the jail's host, and in the jail with
`persistent = false`, which asks only that it is loaded. With `kern.securelevel` above 0 nothing is
loaded or unloaded until a restart.

## hostname and timezone

`hostname`:

- **Title:** the host name
- **Fields:** none of its own
- **Providers:** `hostnamectl` (systemd), else `/etc/hostname` and `hostname`; on FreeBSD rc's
  configuration and `hostname`

`timezone`:

- **Title:** the zone (`UTC`, `Europe/Paris`)
- **Fields:** none of its own
- **Providers:** `timedatectl` (systemd), else the link `/etc/localtime`; zone data from the package
  `tzdata`, on openSUSE and SLES `timezone`

```fettle
hostname "web1"

timezone "Europe/Paris"
```

`hostname` sets the running name and `/etc/hostname`, with `hostnamectl set-hostname` on systemd.
Elsewhere, and where `/etc/hostname` is a mount point, as in a container, it writes the file where
it stands and runs `hostname`. Like Ansible's `hostname`, it leaves `/etc/hosts` alone; declare the
line the name needs there with a `lineInFile`. `host.hostname` is a fact gathered when the run
connects, so it keeps the old name for the rest of that run. A name that is not dot-joined labels
of letters, digits and `-`, at most 64 characters, is `E0300`.

On FreeBSD the name at boot comes from rc's configuration: `/etc/rc.conf`, then
`/etc/rc.conf.local`, then `rc.conf.d/hostname` under `/etc` and `/usr/local/etc`, the last one
winning. Cloud images have an `/etc/rc.conf.d/hostname`, written at their first boot, so a name in
`/etc/rc.conf` has no effect there. fettle writes the name in the file that decides, and in
`/etc/rc.conf` when none names the host. A jail that may not set its own name must be named on its
host.

`timezone` makes `/etc/localtime` a link to the zone's file under `/usr/share/zoneinfo`, with
`timedatectl set-timezone` on systemd (Debian, Ubuntu, the RHEL family) and `ln -sf` elsewhere
(Alpine, FreeBSD), and writes Debian's `/etc/timezone` where the host has one. A copy of the zone's file at
`/etc/localtime` is in sync. A zone the host's zone data does not hold cannot be planned. A minimal
image, such as Alpine's, may have no zone data at all: declare its package before the zone, which then
plans `(tzdata is not installed yet)` and is set in the same run. The package is `tzdata`, and on
openSUSE and SLES `timezone`. FreeBSD has the data in its base system. A zone's name that is not one is
`E0301`.

## locale

- **Title:** the locale (`en_CA.UTF-8`)
- **Providers:** `/etc/locale.gen` and `locale-gen` (Debian, Ubuntu), a langpack (RHEL family), nothing (Alpine)

A `locale` makes a locale available on the host; with `default = true` it is also the host's
`LANG`:

```fettle
package "locales"

locale "en_CA.UTF-8"
  default = true

locale "fr_CA.UTF-8"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `default` | `bool` | `false` | no | `true` makes the locale the host's `LANG` as well |
| `present` | `bool` | `true` | no | `false` removes the locale |

A locale is there when `locale -a` lists it, which writes the character set in lower case without
punctuation (`en_CA.utf8`); a `LANG` written either way is in sync. How it is made depends on the
family:

| Family | The locale | Its data |
|---|---|---|
| Debian, Ubuntu | a line of `/etc/locale.gen`, then `locale-gen` | the package `locales` |
| RHEL, Fedora, Rocky, Alma | checked only: it comes with its language's package | `glibc-langpack-en` for every `en_*` |
| Alpine | nothing to make: musl takes every name | none |

A `locale` cannot be planned on other systems (openSUSE, Arch Linux, FreeBSD).

On Debian and Ubuntu the locale's line in `/etc/locale.gen` is uncommented, or added with the
character set `/usr/share/i18n/SUPPORTED` gives the name, and `locale-gen` runs; the change fails
if the locale is still not listed after it. A name SUPPORTED does not hold cannot be planned, and
where it holds the name in another case or without the dash (`en_CA.utf8`), the error says how it
is written there. The images of both lack the package `locales`: declare it before the locale,
which then plans `(locales is not installed yet)` and is made in the same run. On the RHEL family
the kind installs nothing; `package "glibc-langpack-fr"` before `locale "fr_CA.UTF-8"` brings it,
and the locale plans `(glibc-langpack-fr is not installed yet)`. The C library's own `C`, `POSIX`
and `C.UTF-8` are there on every family.

The default is the `LANG=` line of `/etc/default/locale` on Debian and Ubuntu (on Ubuntu a link to
`/etc/locale.conf`, which stays a link), of `/etc/locale.conf` on the RHEL family, and of
`/etc/profile.d/10-fettle-locale.sh` on Alpine, read by a login shell before Alpine's own
`20locale.sh`. The file's other lines, such as `LC_TIME=`, stay as they are. The file is written
directly: `localectl set-locale` would clear every variable it is not given, and needs
`systemd-localed` running. A new default takes effect at the next login. A host has one default:
two locales declared `default = true` cannot be planned. On an Ubuntu host that already has
`locales`, the example plans:

```text
  + locale en_CA.UTF-8                              LANG C.UTF-8 -> en_CA.UTF-8
  + locale fr_CA.UTF-8
```

A locale already made whose only change is the default is a `~` line.

`present = false` comments the locale's line out of `/etc/locale.gen` and runs `locale-gen`, which
makes the others again. On the RHEL family a locale that is there cannot be removed alone, as its
langpack holds every locale of its language: declare the package `present = false` instead. On
Alpine there is nothing to remove.

A name that is not a locale's is `E0350`; `default = true` with `present = false` is `E0351`; and
`present = false` on `C`, `POSIX` or `C.UTF-8` is `E0352`.

## mount

- **Title:** the mount point, an absolute path
- **Providers:** `/etc/fstab`, `mount`, `umount`

A `mount` is a mount point's line in `/etc/fstab`, and the file system mounted there:

```fettle
mount "/data"
  src = "/dev/vdb"
  fstype = "ext4"
  options = "noatime,nofail"
  passno = 2
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `src` | `string` | none | unless `present = false` | What is mounted: a device, `UUID=…`, a share |
| `fstype` | `string` | none | unless `present = false` | The type of the file system |
| `options` | `string` | `defaults` | no | The mount options, a comma between them |
| `dump` | `int` | `0` | no | Whether `dump` backs it up |
| `passno` | `int` | `0` | no | Its turn in the check at boot; `0` is none |
| `mounted` | `bool` | `true` | no | `false` keeps the line and unmounts the file system |
| `present` | `bool` | `true` | no | `false` removes the line and unmounts the file system |

The line is `src path fstype options dump passno`. Every uncommented line mounting at the path is replaced by it and the
other lines are kept in their order. Mounting makes the mount point; nothing is ever formatted, so
the file system is made by hand or by a `command` before it. A mounted file system whose `options`
change is remounted (`mount -o remount`); one whose `src` or `fstype` changes is unmounted and
mounted again.

| Ansible's `state` | fettle |
|---|---|
| `mounted` | the default |
| `unmounted` | `mounted = false`: the line stays, the file system is unmounted |
| `absent` | `present = false`: the line goes, the file system is unmounted |
| `present` | none: every field declares a state, so the line is declared with `mounted` |

What is on the mounted file system comes after the mount in the order: a path below the mount
point, a `directory` at it (the file system's top), and a mount below it. A file declared at
`/data/www/index.html` is written on the mounted disk, never under it. Swap has no mount point; its
line is a `lineInFile "/etc/fstab"`. A mount point or a word of the line holding white space, `#`
or `\`, a negative `dump` or `passno`, and `mounted = true` with `present = false` are `E0302`.

### Mounts on FreeBSD

The types and options are FreeBSD's own: `ufs`, `ext2fs`, `msdosfs`, `nullfs`; `failok` for Linux's
`nofail`, `late` for `_netdev`. A Linux name cannot be planned, and the plan gives FreeBSD's name for
it. The line gets `rw` where `options` says neither `rw` nor `ro`, as FreeBSD skips a line without
one.

The file system is mounted first and its line written after, because a line that cannot be mounted
stops a FreeBSD host in single-user mode at its next start. Changed options are given to the mounted
file system (`mount -u`) where its type takes them. Otherwise it is unmounted and mounted again,
which the plan says; a `tmpfs` loses its files then.

- A mount on a ZFS dataset other than the root's needs `late` among its `options`, as `/etc/fstab` is
  mounted before ZFS's datasets.
- A dataset that ZFS mounts by itself cannot be planned as a `mount`: set its `mountpoint` to
  `legacy` first.
- `passno` other than `0` needs an `fsck` for the type.
- The root file system cannot be unmounted.
- A jail mounts nothing from its `/etc/fstab`: declare the mount on the jail's host.

## reboot

- **Title:** `if needed` or `on change`
- **Fields:** none of its own
- **Actions:** `restart`
- **Providers:** `systemctl reboot`, `openrc-shutdown`, FreeBSD's `shutdown -r now`, else `reboot`

`reboot` restarts the host, waits for it to come back, connects again and goes on with the rest of
the program. Its title says when:

| Title | The host is restarted |
|---|---|
| `if needed` | when the system asks for it, by the signs an [upgrade](system-packages.md#upgrade) reports |
| `on change` | when an `on … -> restart` in its block fires |

After an upgrade, one line restarts the hosts that need it and leaves the others running:

```fettle
upgrade "safe"

reboot "if needed"
```

A setting that takes effect at boot triggers the restart when it changes, and only then:

```fettle
val modules = file "/etc/modules-load.d/wireguard.conf"
  content = "wireguard\n"

reboot "on change"
  on modules -> restart
```

`if needed` takes `on … -> restart` too, and then restarts for either reason. Several roles may each
declare `reboot "on change"` with a trigger of their own: it is one resource, restarted once, after
the last of its sources.

**The plan** says that the host will reboot, or that it may, where a package, an upgrade, a command
or a kind of your own is still to apply before an `if needed`. The summary counts those hosts:

```
web1 (debian 12, amd64)
  ~ upgrade safe                                    1 to upgrade
      ~ libssl3 3.0.14-1~deb12u2 -> 3.0.15-1~deb12u1
  > reboot if needed                                the host may reboot, if
    `upgrade safe` makes it necessary

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions.
  1 host may reboot.
```

(the long lines broken here). Whether the host needs the restart is asked again when the apply gets
there. A second apply does not restart it again.

**The wait** lasts at most `timeout`, ten minutes unless set. Every `delay`, five seconds unless
set, fettle makes the connection again: host key, login and `become`, with the passwords and
passphrases it already has. The host is back once it runs another boot than before (Linux's boot id;
on FreeBSD the boot time its kernel gave `/dev`, which setting the clock does not change), since a
host that answers may be one still going down. Where systemd or FreeBSD's rc starts the host's
services, they have until the same `timeout` to finish starting. The host's facts are then gathered again
for the resources that follow; the program itself is not evaluated again.

```
web1  changed upgrade safe
web1  reboot  reboot if needed: waiting up to 10m for the host to come back
web1  changed reboot if needed
```

A host that is not back in time is `timed out`, and the rest of its program is skipped:

```
timed out: web1 reboot if needed (site.fettle:4:3): web1 did not come back from
  its reboot within 10m: ssh deploy@web1:22: connection refused
```

To wait for what the host serves as well, put a [`waitFor`](commands.md#waitfor) after the
`reboot`.

**When the apply is interrupted** during the wait, or `--host-timeout` ends it, the next apply does
not restart a host that has restarted since, by fettle or by hand. `--host-timeout` covers the whole
apply, the wait included, so leave room for it.

**A host on which something has failed is not restarted** in that run, as what failed may be what it
needs to boot. The reboot is skipped, and one that a change asked for stays pending for the next
apply. A host that still asks for a reboot after one is reported with a `note:` and is not restarted
for the same reason again.

**On several hosts**, a host keeps its place in its batch until it is back. Without a `rollout`, up
to `--parallel` hosts restart at the same time, so give a group that serves something a
[rollout](../plan-and-apply.md#rollouts-failure-limits-and-timeouts):

```fettle
group web
  rollout = Batches(size = 1, maxFailures = 0)
  host web1 at "203.0.113.10"
  host web2 at "203.0.113.11"
```

**A host that cannot be restarted from here** cannot be planned, and the plan says why:

- the machine fettle runs on, with `--local` or over SSH. Leave the resource out with
  `--skip 'reboot if needed'` and restart it yourself;
- a login that does not become root;
- a container whose first process is not an init, a FreeBSD jail among them, which only its manager
  can restart. One with an init comes back if its manager is set to start it again;
- for `if needed`, a RHEL family host without `needs-restarting`. Declare `package "dnf-utils"`
  before the `reboot` (`dnf5-plugins` on Fedora 41 and later). An openSUSE or SLES host needs
  zypper 1.14 or later.

`fettle check` refuses any other title (E0540), `retries` (E0541), since the wait already tries
until its `timeout`, and an `on change` with no `on` (E0542).

## SELinux: selinux, seboolean and sefcontext

On the RHEL family and Fedora, SELinux's mode, the booleans of its policy and its file context
rules are three kinds, Ansible's `selinux`, `seboolean` and `sefcontext`:

```fettle
package "policycoreutils-python-utils"

selinux "enforcing"

seboolean "httpd_can_network_connect"

sefcontext "/srv/web(/.*)?"
  type = "httpd_sys_content_t"
```

### selinux

- **Title:** the mode: `enforcing`, `permissive` or `disabled`
- **Providers:** `/etc/selinux/config` and `setenforce` (RHEL family, Fedora)

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `policy` | `string` | none | no | The policy, `SELINUXTYPE`; left as the host has it unless given |

`selinux` writes the mode to `/etc/selinux/config`, keeping its comments, and sets the running
mode with `setenforce`; `policy = "targeted"` sets `SELINUXTYPE` as well. A change to or from
`disabled` takes effect at the next boot, which the plan says (`enforcing -> disabled (from the
next boot; permissive until then)`); a host being disabled runs permissive until then.

```
  ~ selinux enforcing                               permissive -> enforcing
```

Until the host restarts, the [ending of an apply](../plan-and-apply.md#notes) notes `a reboot is
required (SELinux is disabled from the next boot, and permissive until then)`, and a
[`reboot "if needed"`](#reboot) after it restarts the host for it.

### seboolean

- **Title:** the boolean (`httpd_can_network_connect`)
- **Providers:** `getsebool` and `setsebool`

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `value` | `bool` | `true` | no | `false` turns the boolean off |
| `persistent` | `bool` | `true` | no | `false` sets it until the next boot only |

`seboolean` sets a boolean with `setsebool`: on unless `value = false`, and kept for every
boot (`setsebool -P`) unless `persistent = false`. A boolean the policy does not have cannot be
planned. With SELinux disabled, a boolean waits for a `selinux` that enables it and a
`reboot "if needed"` before it.

### sefcontext

- **Title:** the expression of the paths (`/srv/web(/.*)?`)
- **Providers:** `semanage fcontext` and `restorecon`

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `type` | `string` | none | unless `present = false` | The SELinux type of the paths |
| `restore` | `path` | the expression's root | no | The path labelled again after a change of the rule |
| `present` | `bool` | `true` | no | `false` removes the rule |

`sefcontext` adds the rule with `semanage fcontext`, or changes or deletes it, then labels the
files it covers again with `restorecon -R`. The path labelled is `restore` where given, else the
root of the paths the expression covers: what it spells before its first part that matches more
than itself, so `/srv/web(/.*)?` and `/srv/web/.*` label `/srv/web`, and `/srv/a.*` labels `/srv`.
An expression covering paths from `/` needs `restore`, as fettle never relabels the whole file
system unasked.

The rule also decides the [labels of what fettle makes](files.md#labels-under-selinux) after it, so
declare it before the resources that fill the tree. A new file, directory or link gets the rule's type
from the start, and so does what an `archive`, a `venv` or a new `gitCheckout` puts there. A file that
fettle replaces keeps the label it had.

A `sefcontext` is also how a tree labelled by hand is declared. `chcon` makes no rule, so a new file in
such a tree gets the type the policy has for its path, not its neighbours'. The plan compares the rule
and not the labels: a file relabelled by hand under a rule that is already there stays so until you run
`restorecon`.

```
  + sefcontext /srv/web(/.*)?                       httpd_sys_content_t
```

### Hosts without SELinux, and wrong values

A host without SELinux (Debian, Ubuntu, Alpine, or a container whose image has no
`/etc/selinux/config`) cannot plan any of them: `this host has no SELinux (no /etc/selinux/config):
SELinux is the RHEL family's and Fedora's, and Debian, Ubuntu and Alpine have AppArmor or nothing
in its place`. Their programs come from `libselinux-utils` (`getenforce`, `getsebool`) and, for
`semanage`, `policycoreutils-python-utils`, which minimal images lack: declared before them, the
resources plan `(semanage is not installed yet)` and apply in the same run; with no such package,
the plan says which to declare.

A mode or a policy's name that is wrong is `E0412`, a boolean's name `E0413`, and a file context's
expression, its type, or an expression covering `/` without `restore` `E0414`; a `sefcontext`
without `type` is `E0245`.

For `sysctl`, `hostname`, `timezone`, `mount`, `locale`, `kernelModule` and SELinux's kinds alike,
a value the program computes, rather than writes out, is checked when the host is planned, in the
same words as `fettle check` uses.
