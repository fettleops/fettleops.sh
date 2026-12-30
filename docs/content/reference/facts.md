---
title: Host facts
summary: What a program can read of the host it is evaluated for, from its distribution to its addresses and disks.
weight: 45
---

When a run reaches a host, it runs one read-only script there and hands what it finds to the
program as `host`. Every fact has a type, so a misspelt name or a missing case is an error of
`fettle check`. `fettle facts <host>` prints a host's facts
([facts](/reference/command-line/#facts)).

```fettle
role postgres()
  assert host.mount("/").free >= 10GiB
  if host.container is none
    sysctl "vm.swappiness"
      value = "10"

  val address = host.ipv4.orElse("127.0.0.1")
  file "/etc/postgresql/16/main/conf.d/listen.conf"
    content = "listen_addresses = 'localhost,$address'\n"
```

## The system

| Fact | Type | What it is |
|---|---|---|
| `host.name`, `host.address` | `string` | The host's name in the inventory, and the address after its `at` |
| `host.vars` | the group's type | Its variables, the group's defaults under its own |
| `host.os` | `Os` | `Linux`, `Darwin` or `FreeBsd` |
| `host.distro` | `Distro` | `Debian(12)`, `Ubuntu("24.04")`, `Fedora(42)`, `Rhel(9)` (Rocky Linux, AlmaLinux and CentOS too), `Alpine("3.20")`, `Suse("16.0")` (openSUSE Leap and Tumbleweed, and SLES), `Arch` (Arch Linux ARM too), `Macos("15.6")` or [`Other("<id>")`](#other-systems) for every other, FreeBSD among them: `Other("freebsd")` |
| `host.codename` | `string?` | The release's codename: `bookworm` on Debian 12, `noble` on Ubuntu 24.04; `none` on Fedora, RHEL, Alpine, openSUSE, Arch, FreeBSD and macOS, which have none |
| `host.kernel` | `string` | The kernel's release, as `uname -r` prints it |
| `host.arch` | `Cpu` | `Amd64` or `Arm64` |
| `host.init` | `Init` | `Systemd`, `OpenRc`, `Launchd`, `BsdRc` (FreeBSD's rc) or `NoInit` |
| `host.cpus` | `int` | Processors online |
| `host.memory`, `host.swap` | `size` | Memory, and swap space, 0 where there is none. On macOS, which makes swap as it needs it, `swap` is always 0 |
| `host.hostname` | `string` | The name the host gives itself |
| `host.user`, `host.root` | `string`, `bool` | The account resources are applied as, and whether it is root |
| `host.login` | `string` | The account fettle logs in as |
| `host.vm` | `string?` | The hypervisor the host is a guest of, or `none` on hardware |
| `host.container` | `string?` | The container the host is, a FreeBSD jail included, or `none` |

`vm` and `container` use the names `systemd-detect-virt` prints: `kvm`, `qemu`, `vmware`,
`microsoft`, `oracle` (VirtualBox), `xen`, `bhyve`, `amazon`, `google`, `apple`; `docker`, `podman`,
`lxc`, `systemd-nspawn`, `wsl`; and `jail`. A container on a virtual machine has both. Where that
program is not installed, as on Alpine, fettle reads the firmware's vendor and product and the files
container managers leave, and a guest it cannot name is `vm-other`. On FreeBSD both are what its
kernel says.

A FreeBSD jail made for one program, without the system's rc scripts (`/etc/rc.subr`), has `NoInit`
as its `init`.

### Systems fettle does not know by name {#other-systems}

A Linux system that is none of the named ones is `Other` with the `ID` of its `/etc/os-release`:
CloudLinux is `Other("cloudlinux")`, Linux Mint `Other("linuxmint")`. fettle manages its packages with
the tools of the system it is made from, but the program is not told which that is, since the names
and versions of packages may differ. A role that supports such a system names it:

```fettle
role webServer()
  assert host.distro is Rhel(9) || host.distro is Other("cloudlinux")
  package "nginx"
```

See [systems made from another](supported-systems.md#derivatives).

### Codenames

Debian's and Ubuntu's repositories, and those of vendors such as Docker, are laid out by
codename. `codename` is the one `/etc/os-release` gives, so a role that adds such a repository reads it
there rather than mapping versions to names itself. On a system made from Ubuntu or Debian it is the
codename of that Ubuntu or Debian release, where the file has it: `noble`, not `zena`, on Linux Mint
22.3.

```fettle
role docker(keySha256: string)
  aptRepository "docker"
    uris = ["https://download.docker.com/linux/debian"]
    suites = [host.codename.orElse("bookworm")]
    components = ["stable"]
    key = "https://download.docker.com/linux/debian/gpg"
    keySha256 = keySha256
```

## The network

| Fact | Type | What it is |
|---|---|---|
| `host.ipv4`, `host.ipv6` | `string?` | The address the host reaches other networks from: the first of the interface its default route leaves by |
| `host.defaultInterface` | `string?` | That interface's name, IPv4's where the two differ |
| `host.allIpv4`, `host.allIpv6` | `[string]` | Every address but the loopback's |
| `host.interface("eth1")` | `HostInterface` | One interface, which the host must have |
| `host.interfaces` | `{string: HostInterface}` | All of them by name, in the order of their names |

A host may have no IPv6, no IPv4 or no default route, so `ipv4`, `ipv6` and `defaultInterface`
are optional: give a default with `orElse`, test with `is none`, or take the two cases apart with
`match` ([optional values](/reference/language/#optional-values)). Of several default routes, the
one with the lowest metric counts.

A `HostInterface` has these fields:

| Field | Type | What it is |
|---|---|---|
| `name` | `string` | `eth0` |
| `mac` | `string?` | Its hardware address; `none` for `lo` and tunnels, and where macOS does not let a program read it |
| `ipv4`, `ipv6` | `string?` | Its first address of each |
| `ipv4Addresses`, `ipv6Addresses` | `[HostAddress]` | All of them, each with its `ip` and the length of its network's `prefix` |

```fettle
role exporter()
  val lan = host.interface("eth1").ipv4.orElse("127.0.0.1")
  val networks = host.interface("eth1").ipv4Addresses
    .map(a -> "${a.ip}/${a.prefix}")
  file "/etc/default/exporter"
    content = """
      LISTEN=$lan:9100
      ALLOW=${networks.mkString(",")}
      """

  if host.interfaces.contains("wg0")
    service "wg-quick@wg0"
      enabled = true
```

Reading an interface the host does not have stops that host's plan with [E0491](errors.md#e0491), which lists those it
has. Link-local addresses (`169.254.…`, `fe80:…`) are left out, as they mean nothing without an
interface, and so are IPv6's temporary and deprecated addresses, which change by themselves. So is
a `veth…` interface without an address, the host's end of a container's network.

## Disks

| Fact | Type | What it is |
|---|---|---|
| `host.mount("/var")` | `HostMount` | The file system mounted at exactly this path, which must be there |
| `host.mounts` | `{string: HostMount}` | All of them by path, in the order of their paths |

A `HostMount` has `path`, `device` (`/dev/sda1`), `fstype` (`ext4`), `size` and `free`, the space an
ordinary user can still fill. Reading a mount the host does not have is [E0492](errors.md#e0492), which lists those it
has; `host.mounts.contains("/data")` asks first.

Only file systems on the host's own disks are there, ZFS datasets among them, and whatever is at `/`.
Network file systems are left out, because asking a server that does not answer for its size would
hang the run; so are `tmpfs` and the kernel's own, snap images, and what Docker, containerd, Podman
and Kubernetes mount for their containers. A mount the account may not look into is left out too.

### ZFS datasets {#zfs}

On Linux, FreeBSD and macOS each mounted dataset is a mount of its own. Its `device` is the dataset's
name (`zroot/ROOT/default`) and its `fstype` is `zfs`.

- `free` is what the dataset may still take from its pool, so datasets of one pool show the same space.
  Do not add them up.
- `size` is what the dataset holds and what is free to it together. It is not a fixed size: it moves
  as any dataset of the pool fills.
- The snapshots ZFS mounts by itself under `.zfs/snapshot` are left out.

### `free` changes between runs {#free}

Use `free` in an `assert` or an `if`, as above. Written into a file, it
changes the file at every run, and the plan never comes out clean. `size` is safe there, except on
ZFS.

## Packages

| Fact | Type | What it is |
|---|---|---|
| `host.hasPackage("nginx")` | `bool` | Whether the package is installed |

The names are gathered by the facts script with the rest, from the first of `dpkg-query`
(installed packages only), `rpm -qa`, apk's database, `pacman -Qq` and FreeBSD's `pkg query` the host
has, so a call costs no round trip. A name matches a package's name whole: no name another package provides, no prefix.
On a host with none of those managers every call is `false`. `fettle facts` prints how many there
are (`packages  612 installed`), and `--json` writes them.

### Packages are read before the apply

A program is evaluated once, from the facts, before anything
changes, so a package the same run installs is still `false`. Use it to adapt to what the host
already has, not to what the program declares:

```fettle
role hardening()
  if host.hasPackage("nginx")
    file "/etc/nginx/conf.d/tokens.conf"
      content = "server_tokens off;\n"
```

## Files

`host.file(path)` reads what is at a path on the host: whether it exists, what it is, and its
mode, owner, size and checksum. It is Ansible's `stat` followed by `register` and `when`, as one
typed value:

| Field | Type | What it is |
|---|---|---|
| `path` | `path` | The path, made absolute and normal (`/etc//./x` is `/etc/x`) |
| `exists` | `bool` | Whether anything is there, a broken link included |
| `isFile` | `bool` | A regular file, or a link to one |
| `isDir` | `bool` | A directory, or a link to one |
| `isLink` | `bool` | A symbolic link |
| `linkTarget` | `string?` | Where a link points, as written |
| `mode` | `string?` | The permission bits as four octal digits (`"0644"`) |
| `owner` | `string?` | The owning user's name |
| `group` | `string?` | The owning group's name |
| `size` | `size?` | The size in bytes |
| `sha256` | `string?` | The SHA-256 of a readable regular file up to 16 MiB |

A link has its own `linkTarget` and the other fields of what it leads to. A missing path has
`exists` false and none of the optional fields.

A common Ansible pattern writes a drop-in only where the OpenSSH server reads drop-ins (OpenSSH
8.2 and later):

```yaml
- ansible.builtin.stat:
    path: /etc/ssh/sshd_config.d
  register: dropins

- ansible.builtin.copy:
    dest: /etc/ssh/sshd_config.d/50-hardening.conf
    content: "PasswordAuthentication no\n"
  when: dropins.stat.exists and dropins.stat.isdir
```

In fettle the read is a value, and the `when` an `if`:

```fettle
role sshd()
  if host.file("/etc/ssh/sshd_config.d").isDir
    file "/etc/ssh/sshd_config.d/50-hardening.conf"
      content = "PasswordAuthentication no\n"
  else
    lineInFile "/etc/ssh/sshd_config"
      line = "PasswordAuthentication no"
      replaces = "^#?PasswordAuthentication"
```

### Computed paths

The path may be computed, from a parameter, a fact or another read. fettle evaluates the
program, reads every path it asked for in one round trip, and evaluates it again with the reads
among its facts. A path built from what a read gave costs one round more; a program that still asks
for new paths after 8 rounds is refused. A program that reads no file costs nothing extra.

```fettle
role certs()
  // The certificate the link points at, read in a second round.
  val live = host.file("/etc/ssl/app/current.pem")
  val cert = host.file(live.linkTarget.orElse("/nonexistent"))
  if cert.exists && cert.mode.orElse("") != "0600"
    file cert.path
      mode = 0o600
```

### Reads run no command of the program's

The read is a script fettle writes itself, using `test`,
`readlink`, `stat`, `ls` and a checksum tool, so a plan stays read-only on the host by construction.
To decide by a command's result, put `unless` or `onlyIf` on the resource
([guards](/reference/kinds/#guards-on-every-resource)).

### Files are read before the apply

The read shows the host before the apply, as `hasPackage` does: a file the same run creates still reads
as missing.

### Paths the login may not read

A path the login may not look at stops the host's plan ([E0421](errors.md#e0421)), rather than reading as missing,
which would be a wrong answer. Without `become`, read only what the login may see. A secret cannot be
the path ([E0267](errors.md#e0267), or [E0422](errors.md#e0422) where a function hides it), since the path travels on the read's command
line.

`fettle facts --json` writes the reads under `files`. `fettle graph --facts` refuses a path its
facts lack ([E0420](errors.md#e0420)): add it to `files`, or plan against the host.

## Facts in a file

`fettle facts <host> --json` writes the facts as `fettle graph --facts` reads them, to evaluate a
program without reaching the host. A file written by an older version may lack facts a newer one
gathers. It still loads, and only a program that reads a fact it lacks is refused, with [E0490](errors.md#e0490): write
the file again.
