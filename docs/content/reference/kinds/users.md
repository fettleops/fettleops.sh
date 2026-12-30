---
title: Users and SSH keys
summary: The user, group, groupMember, authorizedKey and knownHost resource kinds.
weight: 60
---

## user

- **Title:** name
- **Fields:** `present`, `uid`, `group`, `groups` (exclusive; one group: [`groupMember`](#groupmember)), `shell`, `home`, `system`, `authorizedKeys` (exclusive), `password` (a crypt hash, string or secret)
- **Providers:** shadow utilities or busybox

## group

- **Title:** name
- **Fields:** `present`, `gid`, `system`
- **Providers:** shadow utilities or busybox

## groupMember

- **Title:** group and user
- **Fields:** `user` (required), `present`
- **Providers:** shadow utilities or busybox

A `groupMember` puts one user in one group, as `usermod -aG docker deploy` does and Ansible's
`user` with `groups` and `append: true`. The group's other members and the user's other groups
are left as they are, so it suits an account the program does not declare whole: a deploy user
that needs the `docker` group, `www-data` in a group of shared files, a cloud image's `ubuntu`.

```fettle
package "docker-ce"

groupMember "docker"
  user = "deploy"

groupMember "adm"
  user = "ubuntu"
  present = false
```

| Field | Default | Meaning |
|---|---|---|
| `user` | (required) | The account to put in the group |
| `present` | `true` | `false` takes the user out of the group |

The title is the group. A membership is its group and its user, so one group has several
`groupMember`s and one user is in several groups. The plan names it `groupMember docker deploy`
and marks it `+` when the user is added and `-` when it is taken out. A user already counts as a
member when the group is its primary group. A `groupMember` never changes a primary group: that
is the `group` field of `user`, and `present = false` for a user's primary group cannot be
planned.

A user is added with `usermod -a -G` and taken out with `gpasswd -d`, or with busybox's
`addgroup <user> <group>` and `delgroup <user> <group>` on Alpine. Removing a membership leaves
the user and the group. A membership is in sync when the user or the group is not on the host.

A membership comes after the `group` of its title and the `user` it names. When the host lacks
the user or the group, the plan waits for a resource before it that may make it: a `user` or
`group` of that name, a `package` (installing Docker makes the `docker` group) or a `command`.
The plan then says `no group docker yet`, and the apply checks again when it reaches the
membership. With nothing to make it, the membership cannot be planned, and the plan names what to
declare.

A `user` with `groups` owns all of its groups and sets them to its list on every run, so a
`groupMember` of the same user is an error (`E0465`): list the group in `groups`, or drop
`groups` and declare each membership.

## authorizedKey

- **Title:** user and key
- **Fields:** `key` (required), `options`, `path`, `present`
- **Providers:** POSIX shell and `cksum`

An `authorizedKey` is one SSH key in a user's `~/.ssh/authorized_keys`, Ansible's
`authorized_key`. The rest of the file is left as it is, so it suits a user the program does not
declare: `root`, a cloud image's `ubuntu` or `fedora`, an account a package created.

```fettle
authorizedKey "deploy"
  key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGJ5… ci@build"

authorizedKey "root"
  key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIK9x… backup@vault"
  options = """from="10.0.0.0/8",no-pty,command="/usr/bin/backup""""

authorizedKey "ubuntu"
  key = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQC7… old@laptop"
  present = false
```

| Field | Default | Meaning |
|---|---|---|
| `key` | (required) | One public key line, as the `.pub` file holds it: type, key, comment |
| `options` | none | What the line holds before the key, as sshd reads it: `no-pty,from="…"` |
| `path` | `~/.ssh/authorized_keys` | Another file: absolute, or from the user's home |
| `present` | `true` | `false` removes every line of the key |

The title is the user, and the user's home comes from the host, not from a guess. A key is its
user and its fingerprint: a different comment or different `options` rewrite the key's line
in place, and a later copy of the key is removed. A new key is added at the end of the file. Other
keys, comments and blank lines are never touched and keep their order, and a file with CRLF line
ends gets CRLF lines.

`fettle check` refuses a private key (`E0461`), a line that is not a public key (an unknown type,
base64 that is not a key of that type, options written before the type, more than one line:
`E0460`), `options` with a space outside double quotes (`E0462`), and a `path` holding `%u` or
another of sshd's tokens, which fettle does not expand (`E0463`). Write the options with a
`"""…"""` string when they hold quotes, as above. A `path` is absolute
(`/etc/ssh/authorized_keys/deploy`) or from the home (`.ssh/authorized_keys2`).

A missing `~/.ssh` and file are made, owned by the user, modes 0700 and 0600, and a file or
`~/.ssh` with another owner or mode is put back. Any other directory of `path` must already exist.
A symlink at `~/.ssh` or at the file is refused. The key comes after the `user` of its name, and a
user the host does not have cannot be planned unless such a `user` before it creates it; the plan
then says `key added (no user deploy yet)`.

A `user` with `authorizedKeys` owns the whole file and replaces it on every run, so an
`authorizedKey` of the same user's default file is an error (`E0464`): declare its keys in one
place or the other.

The plan names a key as `ssh-keygen -l` and sshd's `Accepted publickey` log line do: by its
SHA-256 fingerprint, whole, so you can find it in the log, then its comment in parentheses when
the line has one, and before them the file when `path` names another:

```text
authorizedKey ci SHA256:Cb8JLjGLBnK0fP0Xkpke2tZbgLMEMTvNSnO6b9PKhuA (ci@build)
```

The plan says `key added`, `key changed`, `key removed` or `ownership and modes`.

## knownHost

- **Title:** host (and `user`, `port`)
- **Fields:** `key` (one key, a list, or `ssh-keyscan`'s lines; needed unless `present = false`), `port` (`22`), `user` (none: `/etc/ssh/ssh_known_hosts`), `present`
- **Providers:** POSIX shell and `cksum`

A `knownHost` pins the keys of an SSH server in a `known_hosts` file, Ansible's `known_hosts`, so
`ssh` and `git` reach it without asking whether to trust it, and refuse a server whose key is not
the pinned one. fettle never scans for the key: the program says what it is. Paste what
`ssh-keyscan` prints, checked against the fingerprint the service publishes:

```fettle
knownHost "github.com"
  key = "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6U…"

knownHost "git.example.com"
  port = 2222
  user = "deploy"
  key = [
    "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHkI9H4YZ532bKfBtYKLIuSI6o+dnY…",
    "ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTYAAAAIbmlzdHAyN…"
  ]

knownHost "old.example.com"
  present = false
```

| Field | Default | Meaning |
|---|---|---|
| `key` | (needed unless `present = false`) | The server's public keys: one, a list, or lines as `ssh-keyscan` prints them |
| `port` | `22` | The server's SSH port; another names it `[host]:port`, as `ssh` does |
| `user` | none | Edit this user's `~/.ssh/known_hosts`; with none, the host's `/etc/ssh/ssh_known_hosts`, which every account reads |
| `present` | `true` | `false` removes every line of the server |

The title is the host as `ssh` is given it, in lower case. A key is written alone
(`ssh-ed25519 AAAA…`) or after its host names, as `ssh-keyscan` prints it; the names must then
include the server. A `"""…"""` string may hold several such lines, and `#` comment lines and blank
lines in it are skipped, so the whole of `ssh-keyscan`'s output can be pasted.

The declared keys are the server's whole. A line for the server whose key is declared is kept as
it is, whether its host name is written out or hashed (`|1|…`, as `HashKnownHosts` writes it). A
line for the server with any other key is removed, since a stale key is what pinning protects
against; when that line names other hosts too, only the server's name is taken out of it. A
declared key no line holds is added at the end of the file, unhashed. Other servers' lines,
patterns such as `*.example.com`, `@cert-authority` and `@revoked` lines, comments and blank lines
are never touched. The plan shows the lines as hunks and says `1 key added`, `1 key removed`, or
`ownership and modes`:

```
  ~ knownHost github.com user=deploy                1 key added, 1 key removed
  @@ -1 +0,0 @@
  -github.com ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQCj7ndNxQowgcQnjshcLrqPEi…
  @@ -2,0 +2 @@
  +github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH…
```

A resource is its host, its user and its port, and is named that way:
`knownHost github.com user=deploy port=2222`. A user's `~/.ssh` and file are made as an
[`authorizedKey`](#authorizedkey)'s are, owned by the user, modes 0700 and 0600, and put back when
they differ. The host's file is made 0644 owned by root, with `/etc/ssh` when it is missing; an
existing one keeps its owner and mode. A user the host does not have, or whose home does not
exist, cannot be planned unless a `user` (or a `directory` for the home) before it makes it.

A `knownHost` comes after the `user` it names and after a `directory` holding the file. A
`gitCheckout` whose `repo` is on that server (`git@github.com:acme/app.git`,
`ssh://git@git.example.com:2222/app.git`) comes after it, so the first checkout finds the key in
place. A `file` of the same path that declares only attributes is applied first; one declaring the
file's content owns every line of it, so a `knownHost` beside it is an error (`E0364`).

`fettle check` refuses a title that is not a lower-case host name or address, or holds a port
(`E0360`), a `port` outside 1 to 65535 (`E0361`), a `key` that is not a public host key or names
another host (`E0362`), a private key (`E0363`), a missing `key` (`E0245`), and `key` with
`present = false` (`E0365`).
