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
| `host.distro` | `Distro` | `Debian(12)`, `Ubuntu("24.04")`, `Fedora(42)`, `Rhel(9)` (Rocky Linux, AlmaLinux and CentOS too), `Alpine("3.20")`, `Arch`, `Macos("15.6")` or `Other("<id>")` |
| `host.codename` | `string?` | The release's codename: `bookworm` on Debian 12, `noble` on Ubuntu 24.04; `none` on Fedora, RHEL, Alpine, Arch and macOS, which have none |
| `host.kernel` | `string` | The kernel's release, as `uname -r` prints it |
| `host.arch` | `Cpu` | `Amd64` or `Arm64` |
| `host.init` | `Init` | `Systemd`, `OpenRc`, `Launchd` or `NoInit` |
| `host.cpus` | `int` | Processors online |
| `host.memory`, `host.swap` | `size` | Memory, and swap space, 0 where there is none. On macOS, which makes swap as it needs it, `swap` is always 0 |
| `host.hostname` | `string` | The name the host gives itself |
| `host.user`, `host.root` | `string`, `bool` | The account resources are applied as, and whether it is root |
| `host.login` | `string` | The account fettle logs in as |
| `host.vm` | `string?` | The hypervisor the host is a guest of, or `none` on hardware |
| `host.container` | `string?` | The container the host is, or `none` |

`vm` and `container` use the names `systemd-detect-virt` prints: `kvm`, `qemu`, `vmware`,
`microsoft`, `oracle` (VirtualBox), `xen`, `amazon`, `google`, `apple`; `docker`, `podman`, `lxc`,
`systemd-nspawn`, `wsl`. A container on a virtual machine has both. Where that program is not
installed, as on Alpine, fettle reads the firmware's vendor and product and the files container
managers leave, and a guest it cannot name is `vm-other`.

Debian's and Ubuntu's repositories, and those of vendors such as Docker, are laid out by
codename. `codename` is `VERSION_CODENAME` from `/etc/os-release`, so a role that adds such a
repository reads it there rather than mapping versions to names itself:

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

Reading an interface the host does not have stops that host's plan with E0491, which lists those it
has. Link-local addresses (`169.254.…`, `fe80:…`) are left out, as they mean nothing without an
interface, and so are IPv6's temporary and deprecated addresses, which change by themselves. So is
a `veth…` interface without an address, the host's end of a container's network.

## Disks

| Fact | Type | What it is |
|---|---|---|
| `host.mount("/var")` | `HostMount` | The file system mounted at exactly this path, which must be there |
| `host.mounts` | `{string: HostMount}` | All of them by path, in the order of their paths |

A `HostMount` has `path`, `device` (`/dev/sda1`), `fstype` (`ext4`), `size` and `free`, the space an
ordinary user can still fill. Reading a mount the host does not have is E0492, which lists those it
has; `host.mounts.contains("/data")` asks first.

Only file systems on the host's own disks are there, and whatever is at `/`. Network file systems
are left out, because asking a server that does not answer for its size would hang the run; so are
`tmpfs` and the kernel's own, snap images, and what Docker, containerd, Podman and Kubernetes mount
for their containers. A mount the account may not look into is left out too.

**`free` changes between runs.** Use it in an `assert` or an `if`, as above. Written into a file, it
changes the file at every run, and the plan never comes out clean. `size` is safe there.

## Packages

| Fact | Type | What it is |
|---|---|---|
| `host.hasPackage("nginx")` | `bool` | Whether the package is installed |

The names are gathered by the facts script with the rest, from the first of `dpkg-query`
(installed packages only), `rpm -qa`, apk's database and `pacman -Qq` the host has, so a call costs
no round trip. A name matches a package's name whole: no name another package provides, no prefix.
On a host with none of those managers every call is `false`. `fettle facts` prints how many there
are (`packages  612 installed`), and `--json` writes them.

**It is the host before the apply.** A program is evaluated once, from the facts, before anything
changes, so a package the same run installs is still `false`. Use it to adapt to what the host
already has, not to what the program declares:

```fettle
role hardening()
  if host.hasPackage("nginx")
    file "/etc/nginx/conf.d/tokens.conf"
      content = "server_tokens off;\n"
```

## Facts in a file

`fettle facts <host> --json` writes the facts as `fettle graph --facts` reads them, to evaluate a
program without reaching the host. A file written by an older version may lack facts a newer one
gathers. It still loads, and only a program that reads a fact it lacks is refused, with E0490: write
the file again.
