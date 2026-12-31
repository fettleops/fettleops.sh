---
title: Files and directories
summary: The file, directory and symlink resource kinds.
weight: 10
---

## file

- **Title:** path
- **Providers:** POSIX shell

A `file` is one regular file on the host: its content, its owner, its group and its mode. The
content is written in the program, made by a [template](../command-line.md#templates), read from a
[secret](../vault.md#reading-a-secret), or copied from a file of the project:

```fettle
user "app"

directory "/etc/app"
  owner = "root"
  group = "app"
  mode = 0o750

file "/etc/app/app.conf"
  content = "listen = 9090\nworkers = 4\n"
  owner = "root"
  group = "app"
  mode = 0o640
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `content` | `string` or `secret` | none | no | The whole text of the file. Not with `source` (`E0430`); with neither, see [a file with no content](#a-file-with-no-content) |
| `source` | path | none | no | The [file of the project](#files-of-the-project) copied to the host, byte for byte |
| `owner` | `string` | as it is | no | The owner. A new file belongs to the account fettle applies as, root with `become` |
| `group` | `string` | as it is | no | The group. A new file has the group of the account fettle applies as |
| `mode` | `mode` | as it is | no | The permissions, in octal (`0o640`). A new file is 0644, or 0600 when its `content` is a secret |
| `validate` | `Command` | none | no | A command that [checks the new content](#validate) before it is put in place |
| `present` | `bool` | `true` | no | `false` removes the file, or the symlink at its path |

The plan compares the content by SHA-256, and each attribute the program declares. A text file of up
to 256 KiB is shown as a diff, a secret as `(secret)`, and any other content by its size:

```
web1 (debian 12, arm64)
  ~ file /etc/app/app.conf
      @@ -1 +1 @@
      -listen = 8080
      +listen = 9090
```

New content is written to a copy beside the file, which gets its owner, group and mode, is checked by
`validate`, and is then moved over the file. A reader finds the old file or the new one, and a step
that fails leaves the old one. Where only an attribute differs, it is changed on the file itself.

A symlink at the path is replaced by a file, and the plan says so (`replace the symlink with a file`).
A directory or a special file there cannot be planned. The file's directory must be on the host, be
declared, or be made by an earlier resource; see [a path's directory](../plan-and-apply.md#a-paths-directory).

An existing file whose `content` is a secret and that everyone on the host can read keeps its mode
unless `mode` is declared, and the plan warns of it.

### Checking new content: validate {#validate}

`validate` is a command that reads the new content while it is still a copy beside the file. `staged`
is the path of that copy (inside a word, `%s` is too). A command that fails leaves the old file in
place and fails the resource:

```fettle
file "/etc/sudoers.d/deploy"
  content = "deploy ALL=(ALL) NOPASSWD: ALL\n"
  mode = 0o440
  validate = cmd("visudo", "-cf", staged)
```

The command must name the copy (`E0431`) and takes no `.stdin(…)` (`E0432`). `fettle check` finds
both, and the plan finds a computed command that does not name the copy. The copy lies in the
file's own directory, so a configuration that includes its neighbours by a relative path can be
checked. The command runs only when the content is to change. The kinds that
[edit a file](file-edits.md) take the same field.

### What a replaced file keeps

What the program does not declare is carried over from the file replaced: owner, group and mode, its
access control list and extended attributes, and its SELinux label. This holds for a `file`, a
`download` and the kinds that [edit a file](file-edits.md).

- A `mode` declared for a file with an access control list sets the list's mask, as `chmod` does:
  `0o600` leaves the entries there and without effect.
- A list or an attribute that cannot be carried over fails the step, and the old file stays.
- **A file the login cannot read is not replaced**, as fettle cannot see what would be lost with it. A
  `file` with `content` or `source`, a `download`, an `archive` and the kinds that edit a file cannot be
  planned there; any other kind that replaces a file fails before it writes. Let the login read the
  file, or set [`become`](../reaching-a-host.md#running-as-root-become). A change of only the mode, the
  owner or the group does not replace the file and goes on, and so does `present = false`.
- On Alpine, reading them takes the packages `acl` and `attr`. Without these the file is replaced, and
  the apply ends with a note that names them.
- File capabilities belong to the content and are not kept. A hard link is broken: the file's other
  name keeps the old content.

On FreeBSD, a file fettle replaces keeps its access control list, extended attributes and file flags
too. If a `mode` that changes the permissions is declared, named users and groups in the list keep no
more than the group's rights. A file with a flag that guards it, such as `schg` or `uchg`, is never
replaced: clear the flag first.

### Labels under SELinux

On a host with SELinux, a file, directory or link fettle makes gets the type the policy gives its path,
as `restorecon` would set it, and one it changes keeps the label it had. To give a path a label of your
own, declare a [`sefcontext`](system.md#selinux-selinux-seboolean-and-sefcontext) before it. The plan
does not look at labels: a wrong label on a file that is already there stays until `restorecon` is run.

What an `archive` or a `venv` unpacks and a new `gitCheckout` are labelled by the same rule. For the first
two the host needs `find` and `xargs`, from the package `findutils`. Without them, an `archive` or a
`venv` that has something to write cannot be planned, unless a resource before it may bring them:
declare `package "findutils"` before it. A host without SELinux does not need them for this. Files
that git writes in a later update, and all that npm writes, get the type of their directory.

### A file with no content

A `file` with neither `content` nor `source` manages only its `owner`, `group` and `mode`: a
missing file is made empty, and an existing one keeps its content. This is Ansible's
`state: touch`, except that the file's times are left alone, so a second run changes nothing:

```fettle
file "/var/log/app.log"
  owner = "app"
  mode = 0o640
```

`content = ""` is a different declaration: the file is empty, and content already in it is
removed.

## directory

- **Title:** path
- **Providers:** POSIX shell

A `directory` is one directory on the host, with its owner, group and mode. It can also copy a tree
of the project, hand its attributes down to all it holds, and remove what nothing declares:

```fettle
directory "/srv/app"

directory "/srv/app/releases"
  owner = "app"
  group = "app"
  mode = 0o750
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `source` | path | none | no | The [directory of the project](#files-of-the-project) to [copy](#directory-with-a-source) with all it holds |
| `owner` | `string` | as it is | no | The owner. A new directory belongs to the account fettle applies as, root with `become` |
| `group` | `string` | as it is | no | The group. A new directory has the group of the account fettle applies as |
| `mode` | `mode` | as it is | no | The permissions of the directory, and of its subdirectories with `source` or `recurse`. A new directory is 0755 |
| `fileMode` | `mode` | none | no | The permissions of the files, with `source` or `recurse` only (`E0263`) |
| `present` | `bool` | `true` | no | `false` removes the directory, which must be empty |
| `purge` | `bool` | `false` | no | [Removes](#directory-with-a-source) what the directory holds that no resource declares |
| `recurse` | `bool` | `false` | no | Gives [all it holds](#directory-with-recurse) the `owner`, `group`, `mode` and `fileMode` |

A `directory` makes one level: `/srv/app/releases` needs `/srv/app` to be on the host or declared, and
a missing one cannot be planned; see [a path's directory](../plan-and-apply.md#a-paths-directory).
Declared directories are made from the top down, whatever their order in the program. A link to a
directory, a file or anything else at the path cannot be planned.

`present = false` runs `rmdir`, after every resource that is made or changed. It never empties a
directory: one that still holds something fails, and nothing in it is touched. Directories, files and
links in it that are declared absent too are removed first. A directory declared absent takes no
`source`, `purge` (`E0263`) or `recurse` (`E0510`).

```
failed: web1 directory /srv/app (main.fettle:6:3): a command failed
  command: rmdir /srv/app
  exited with status 1
  | rmdir: failed to remove '/srv/app': Directory not empty
```

### directory with a source

A `directory` with a `source` copies that [directory of the project](#files-of-the-project) to the
host with all it holds, and with `purge` removes what the host's directory holds that nothing
declares:

```fettle
directory "/srv/site"
  source = "files/site"
  owner = "www-data"
  mode = 0o755
  fileMode = 0o644
  purge = true
```

Each subdirectory of the tree becomes a `directory` and each file a `file` (with that local file as
its `source`) when the program is evaluated, planned and applied like any other; `fettle graph`
shows them `(from directory "/srv/site")`. `owner` and `group` go to every entry, `mode` to the
subdirectories and `fileMode` to the files; a mode left out is the local entry's. Hidden names are
copied, and a link to a file is copied as that file; a link to a directory, a dangling link or a
FIFO in the tree means the directory cannot be planned. Templates are not rendered in a tree: a
`file` declared at a path in it (`content = render(…)`), or any other resource declared there,
replaces the tree's entry. `on site -> reload` runs when any entry changes, and `after site` waits
for all of them.

`purge` removes, in the directory and in each subdirectory its tree made, every entry that no
resource of the host declares at or below it (a directory with all it holds), listing each in the
plan under `- purge /srv/site`.

The purge runs last, after every other resource, and is skipped when anything on the host failed:
a configuration that was refused, or a service that did not reload, may still use the files the
program no longer declares. The next apply in which nothing fails removes them. Here `validate`
refused the Caddyfile that names a renewed certificate, so the one in use still names the old:

```
web1  changed file /etc/caddy/certs/app-2027.crt
web1  failed  file /etc/caddy/Caddyfile
web1  skipped purge /etc/caddy/certs
web1  [2/3]  changed 1, failed 1, skipped 1
```

The ending says what held the purge back: ``skipped: web1 purge /etc/caddy/certs: `file
/etc/caddy/Caddyfile` did not apply, and may still need what the purge removes``.

A `directory` declared itself below it is kept with all it holds. It refuses `/`, every directory
directly under it, each `/home/<name>`, the shared directories of `/usr` and `/var`, and a
directory an `archive` unpacks into.

### directory with recurse

`owner`, `group` and `mode` on a `directory` are those of the directory itself. With
`recurse = true` they reach everything it holds on the host, whoever put it there:

```fettle
directory "/srv/app"
  owner = "app"
  group = "app"
  recurse = true
```

To set modes too, give subdirectories and files each their own:

```fettle
directory "/srv/app"
  owner = "app"
  group = "app"
  mode = 0o750
  fileMode = 0o640
  recurse = true
```

`mode` goes to the directory and every subdirectory, `fileMode` to every file, and one left out is
left as it is. A file that can be executed stays so: `fileMode = 0o640` makes it 0750, adding an
execute bit wherever there is a read bit, as `X` does in `chmod`. A `fileMode` that has an execute
bit, such as `0o755`, is given to every file exactly. `mode = 0o644` is an error (E0512), since
nobody could enter the subdirectories. Setuid, setgid and sticky bits stay as they are, except that
`mode = 0o2750` adds setgid to every subdirectory.

The plan counts what differs and names the first five entries:

```text
~ recurse /srv/app  40000 entries differ: owner of 40000, mode of 2
    ~ /srv/app/bin  owner root -> app, mode 0755 -> 0750
    ~ /srv/app/bin/run  owner root -> app, mode 0700 -> 0750
    ~ /srv/app/config  owner root -> app
    ~ /srv/app/config/app.ini  owner root -> app
    ~ /srv/app/lib  owner root -> app
    ~ and 39995 more
```

Only those entries are changed. `recurse` runs after everything the program puts in the directory (a
`file`, an `archive` unpacked there, a `command` whose `creates` is there), so one apply is enough,
and before what comes `after` the directory. A change runs `on app -> restart` like any change of
the directory.

**The host needs `find`**, which openSUSE Leap 16 and Rocky Linux 8 lack in their smallest installation.
Without it the tree cannot be planned: declare `package "findutils"` before the directory, and it plans
`(find is not installed yet)` and is done in the same run.

**What another resource declares wins.** A `file "/srv/app/key"` with `owner = "root"` and
`mode = 0o600` keeps both; a field it leaves out is the directory's. Some things are left whole:

- a directory below with `recurse = true` of its own;
- a `gitCheckout` and a `venv`, which have their own `owner` and `group`, and the `node_modules` of a
  `nodeModules`;
- the `home` of a `user` other than the owner, and an `authorizedKey`'s `path`;
- every `.ssh` directory, as `sshd` ignores keys with the wrong owner or mode;
- any file system mounted below, with its mount point.

**Links.** A symbolic link is given the owner itself and is never followed. A file that has another
name outside the directory (a hard link) would change there too, so the plan refuses it and names
it: copy the file, or remove one of the links.

**Setuid programs.** A file that gets another owner or group loses its setuid and setgid bits. The
plan lists such files first, with `loses setuid`. Declare the file itself to give it the bit.

`recurse` refuses the directories that the system or several programs share (E0511): `/`, `/etc`,
`/home`, `/opt`, `/srv`, `/usr`, `/var` and the others of the system directly under `/`; anything in
`/bin`, `/boot`, `/dev`, `/lib`, `/proc`, `/sbin` or `/sys`; the shared directories of `/usr` and
`/var`; and `/etc/ssh`, `/etc/pam.d` and `/etc/sudoers.d`. `/srv/app`, `/data` and `/home/ana` are
fine. If a program keeps writing files there as another user, every plan finds them again; run that
program as the owner. Hand over a tree only when nobody untrusted is changing it at that moment, as
with `chown -R`.

## symlink

- **Title:** path
- **Providers:** POSIX shell

A `symlink` is a symbolic link at its path that points to `target`. Here it names the release in use,
and the service restarts when it moves to another:

```fettle
role release(version: string)
  directory "/srv/app/releases/$version"
    owner = "app"

  val current = symlink "/srv/app/current"
    target = "/srv/app/releases/$version"

  service "app"
    on current -> restart
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `target` | `path` | none | unless absent | The absolute path the link points to |
| `present` | `bool` | `true` | no | `false` removes the link, and never what it points to |

```
web1 (debian 12, arm64)
  + directory /srv/app/releases/1.5.0               owner app
  ~ symlink /srv/app/current                        target
 /srv/app/releases/1.4.0 -> /srv/app/releases/1.5.0
```

A link that is present needs its `target` (`E0245`), an absolute path: a relative one is an error
(`E0220`). It is compared with the link as it is written, and need not exist on the host. A `symlink`
comes after the resource that declares its target.

A file at the path is replaced by the link, and the plan says so (``replace the file with a symlink to
…``). A directory there cannot be planned. With `present = false`, anything at the path but a link
cannot be planned either. A link has no owner or mode of its own to declare; `recurse` on a directory
above it gives it an owner.

## Files of the project

The `source` of a `file`, a `directory` or an `archive` is on the machine fettle runs on. A relative
path names a file of the project, wherever you run fettle from, as `local(…)` does:

```fettle
/* files/ is in the project, beside the program. */
file "/etc/motd"
  source = "files/motd"
  mode = 0o644

directory "/srv/site"
  source = "files/site"
```

An absolute path is taken as it is. In a [package](../packages.md#what-a-package-may-do), a relative
path names a file of the package, and what counts is where `source` is written: a package's role
given a path by your program looks for it in the package. To take a relative path as a parameter,
declare the parameter a `string`; a `path` is absolute.

`fettle check` reports a relative `source` that is not there ([E0211](../errors.md#e0211)), and the
plan a computed one ([E0318](../errors.md#e0318)) or an absolute one. Every other path of a resource,
such as its title, `creates` or `into`, is on the host and begins with `/`.
