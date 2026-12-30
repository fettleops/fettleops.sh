---
title: Users and SSH keys
summary: The user, group, groupMember, authorizedKey and knownHost resource kinds.
weight: 60
---

## user

- **Title:** the account's name: a letter or `_`, then letters, digits, `_`, `.` and `-`, 32
  characters at most, and a `$` at the end where the account is a machine's
- **Providers:** the shadow utilities (`useradd`, `usermod`, `userdel`), busybox (`adduser`,
  `deluser`), FreeBSD's `pw`

A `user` is an account of the host, with its groups, its password and the SSH keys that log in to
it:

```fettle
group "app"
  gid = 1500

user "deploy"
  groups = ["app"]
  shell = "/bin/bash"
  authorizedKeys = [local("files/deploy.pub").trim()]

user "app"
  system = true
  group = "app"
  home = "/srv/app"
  shell = "/usr/sbin/nologin"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `present` | `bool` | `true` | no | `false` removes the account and leaves its home directory |
| `uid` | `int` | none | no | The number of the account |
| `group` | `string` | none | no | The primary group |
| `groups` | `[string]` | none | no | Every other group the account is in; it leaves the ones not listed |
| `shell` | `path` | none | no | The login shell |
| `home` | `path` | none | no | The home directory |
| `system` | `bool` | `false` | no | A new account is a system account |
| `authorizedKeys` | `[string]` | none | no | Every line of the account's `~/.ssh/authorized_keys` |
| `password` | `string` or secret | none | no | The password's hash, as crypt(3) writes it |

A field left out is left as the host has it. When the account is made, the host's own tool chooses
what the program leaves out: the uid, the shell, the home, and the primary group, on most systems a
new group of the user's name. `system` counts only then: it does not change an account that exists.

```
  + group app                                       gid 1500
  + user deploy                                     groups app, shell /bin/bash,
      1 key
  + user app                                        group app, shell
      /usr/sbin/nologin, home /srv/app, system
```

(the long lines broken here). A later plan names each field that differs, and the groups that are
joined and left:

```
  ~ user deploy                                     groups +ops -app, shell
      /bin/bash -> /bin/sh, home /home/deploy -> /home/deploy2,
      authorizedKeys -1
```

**The home directory** of a new account is made and filled from the host's skeleton
(`/etc/skel`). A `system` account gets one only where `home` or `authorizedKeys` is given. When a
`gitCheckout` of the program is at the home, it is made empty. A changed `home` changes the
account's entry and moves no files. A changed `uid` gives the files in the home directory to the new
number; files elsewhere keep the old one.

**`groups` and `authorizedKeys` are whole lists.** An account is taken out of a group the list does
not name, the primary group aside, and a key the list does not hold is removed; `groups = []` leaves
only the primary group. To add one membership or one key and leave the rest, use
[`groupMember`](#groupmember) or [`authorizedKey`](#authorizedkey). The keys are written to
`~/.ssh/authorized_keys`, mode 0600 in a `~/.ssh` of mode 0700, both owned by the user, and the
modes and owner are put back where they differ. A `~/.ssh` that is a symbolic link cannot be planned.

**`password`** is a hash, never the password itself, which is an error (`E0438`).
[`passwordHash`](../functions.md#password-hashes) makes one from a vault's secret:

```fettle
user "deploy"
  password = secret.vault("secrets.vault", "deploy").passwordHash("q8Ld2vXr")
```

A hash written out in a string has each `$` doubled (`"$$6$$…"`), since `$` begins an
interpolation. `"!"` before a hash, or alone, locks the password. An account made without
`password` has none, so nobody logs in to it with one. The hash is compared on the host by its
SHA-256 and sent on standard input, so it is in no process's arguments; a secret one is `(secret)`
in the plan.

**The order:** a user comes after the `group`s it names. A group the program does not declare must
be on the host by then.

`fettle check` refuses a name no account can have, the title's and a group's, and a `uid` outside 0 to
4294967294 (`E0437`), a `password` that is not a hash (`E0438`), and an item of `authorizedKeys` that is
empty or more than one line (`E0460`). What a program computes is checked when the host is planned.

**On busybox** (Alpine as installed) an account can be made, removed, and moved between groups, and
its password and keys set. A changed `uid`, `group`, `shell` or `home` cannot be planned there:
declare `package "shadow"`, which brings `usermod`.

**An account cut off while it was being made**, by a lost host or a full disk, is shown as
`finish an interrupted account`, and the next apply makes what is missing. It takes nothing out of
the home.

### Users on FreeBSD

FreeBSD's `pw` makes and changes the account, and the same program plans the same way. What differs:

- `password` takes a hash FreeBSD's crypt(3) knows: `$6$…`, which `passwordHash` makes, `$5$…`,
  `$2b$…` or `$1$…`. A `$y$…` hash, the default of Debian's `mkpasswd`, cannot be planned, as nobody
  could log in with it.
- A `!` before the hash is written as FreeBSD's `*LOCKED*`, which also refuses a login by key. A
  hash without it unlocks a locked account, and the plan says so.
- A `system` account that declares no `uid` gets the highest free one from 749 down to 100.
- `home = "/nonexistent"` is an account without a home directory.
- A shell from a package is under `/usr/local`: `bash` is `/usr/local/bin/bash`.
- `present = false` also removes the account's crontab, `at` jobs and mailbox.
- The primary group of an account with the uid 0 cannot be changed.

## group

- **Title:** the group's name, written as a [user](#user)'s is
- **Providers:** the shadow utilities (`groupadd`, `groupmod`, `groupdel`), busybox (`addgroup`,
  `delgroup`), FreeBSD's `pw`

A `group` is a group of the host. It has no list of members: those are the `groups` of a
[`user`](#user), or a [`groupMember`](#groupmember) each.

```fettle
group "app"
  gid = 1500

group "metrics"
  system = true

group "oldteam"
  present = false
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `present` | `bool` | `true` | no | `false` removes the group |
| `gid` | `int` | none | no | The number of the group; left out, a new group gets a free one |
| `system` | `bool` | `false` | no | A new group is a system group, numbered with those |

A changed `gid` plans as `gid 1500 -> 1600`. The users whose primary group it is get the new number
with it; files keep the old one. busybox cannot change a `gid`: declare `package "shadow"`, which
brings `groupmod`. `system` counts only when the group is made. A group that is still the primary
group of a user is not removed, and the apply says so. A name or a `gid` no group can have is `E0437`.

On FreeBSD, `gid = 0` cannot be planned, as it is `wheel`'s, and a `system` group that declares no
`gid` gets the highest free one from 749 down to 100.

## groupMember

- **Title:** the group
- **Providers:** the shadow utilities (`usermod`, `gpasswd`), busybox (`addgroup`, `delgroup`),
  FreeBSD's `pw`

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

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `user` | `string` | none | yes | The account to put in the group |
| `present` | `bool` | `true` | no | `false` takes the user out of the group |

A membership is its group and its user, so one group has several
`groupMember`s and one user is in several groups. The plan names it `groupMember docker deploy`
and marks it `+` when the user is added and `-` when it is taken out. A user already counts as a
member when the group is its primary group. A `groupMember` never changes a primary group: that
is the `group` field of `user`, and `present = false` for a user's primary group cannot be
planned.

A user is added with `usermod -a -G` and taken out with `gpasswd -d`, or with busybox's
`addgroup <user> <group>` and `delgroup <user> <group>` on Alpine; on FreeBSD it is
`pw groupmod <group> -m <user>` and `pw groupmod <group> -d <user>`. Removing a membership leaves
the user and the group. One declared `present = false` is in sync when the user or the group is not
on the host.

A membership comes after the `group` of its title and the `user` it names. When the host lacks
the user or the group, the plan waits for a resource before it that may make it: a `user` or
`group` of that name, a `package` (installing Docker makes the `docker` group) or a `command`.
The plan then says ``no group `docker` yet``, and the apply checks again when it reaches the
membership. With nothing to make it, the membership cannot be planned, and the plan names what to
declare.

A `user` with `groups` owns all of its groups and sets them to its list on every run, so a
`groupMember` of the same user is an error (`E0465`): list the group in `groups`, or drop
`groups` and declare each membership.

## authorizedKey

- **Title:** the user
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

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `key` | `string` | none | yes | One public key line, as the `.pub` file holds it: type, key, comment |
| `options` | `string` | none | no | What the line holds before the key, as sshd reads it: `no-pty,from="…"` |
| `path` | `string` | `~/.ssh/authorized_keys` | no | Another file: absolute, or from the user's home |
| `present` | `bool` | `true` | no | `false` removes every line of the key |

The user's home comes from the host, not from a guess. A key is its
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
then says ``key added (no user `deploy` yet)``.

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

- **Title:** the server's host name or address, as `ssh` is given it, in lower case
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

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `key` | `string` or `[string]` | none | unless `present = false` | The server's public keys: one, a list, or lines as `ssh-keyscan` prints them |
| `port` | `int` | `22` | no | The server's SSH port; another names it `[host]:port`, as `ssh` does |
| `user` | `string` | none | no | Edit this user's `~/.ssh/known_hosts`; with none, the host's `/etc/ssh/ssh_known_hosts`, which every account reads |
| `present` | `bool` | `true` | no | `false` removes every line of the server |

A key is written alone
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
