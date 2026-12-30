---
title: Files and directories
summary: The file, directory and symlink resource kinds.
weight: 10
---

## file

- **Title:** path
- **Fields:** `content` (string or secret) or `source` ([a file of the project](#files-of-the-project)) (neither: [made empty, content never changed](#a-file-with-no-content)), `owner`, `group`, `mode`, `validate`, `present`
- **Providers:** POSIX shell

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
- **Fields:** `owner`, `group`, `mode`, `present`, `source` ([a tree of the project](#files-of-the-project) to copy) with `fileMode`, `purge` (`false`), `recurse` (`false`: `owner`, `group`, `mode` and `fileMode` for [all it holds](#directory-with-recurse))
- **Providers:** POSIX shell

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
- **Fields:** `target`, `present`
- **Providers:** POSIX shell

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
