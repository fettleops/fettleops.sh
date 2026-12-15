---
title: The command line
summary: Every command, its options and exit statuses, and how a project's files are found.
weight: 10
---

## Synopsis

```
fettle check [<vault options>] [dir]
fettle fmt [--check] [files or directories…]
fettle graph --facts <fixture.json> --host <name> [--ssh-config f]
    [<vault options>] [dir]
fettle facts --local [--json]
fettle facts <host> [--json] [--dir d] [--ssh-config f] [--known-hosts f]
    [--accept-new]
fettle trust <host> [--yes] [--dir d] [--ssh-config f] [--known-hosts f]
fettle plan <targets> [--parallel n] [--host-timeout d] [--dir d]
    [--ssh-config f] [--known-hosts f] [--accept-new] [<vault options>]
fettle plan --local [--host <name>] [--host-timeout d] [<vault options>] [dir]
fettle apply <targets> [--yes] [--parallel n] [--max-failures n]
    [--stop-on-failure] [--host-timeout d] [--dir d] [--ssh-config f]
    [--known-hosts f] [--accept-new] [<vault options>]
fettle apply --local [--host <name>] [--yes] [--stop-on-failure]
    [--host-timeout d] [<vault options>] [dir]
fettle run <targets> [--become] [--parallel n] [--max-failures n]
    [--host-timeout d] [--dir d] [--ssh-config f] [--known-hosts f]
    [--accept-new] [<vault options>] -- <command> [args…]
fettle run --local [--host <name>] [--host-timeout d] [<vault options>] [dir]
    -- <command> [args…]
fettle get [<url>[@<version>]] [--dir d]
fettle update [<package>] [--dir d]
fettle vendor [--dir d]
fettle vault create|edit|view|encrypt|decrypt|rekey [<vault options>] <file>
fettle help [<command>]
fettle --version
```

The vault options are `--vault-password-file <file>` and `--vault-password-command <command>`;
`rekey` also takes `--new-vault-password-file <file>` (see [secrets in a vault](/reference/vault/)).
`get`, `update` and `vendor` manage the project's [packages](/reference/packages/).

`fettle --help` (or `-h`, or `fettle help`) prints these forms; `fettle <command> --help` (or
`fettle help <command>`) prints one command's forms and what it does; `fettle --version` prints the
version. A usage error is two lines, the mistake and where the command's help is, and exits 2.

## A project's files

- A project's directory may be written any way a directory can be: absolute or relative, `.`, `..`,
  with a trailing slash, through a symbolic link. Where a command takes one and none is given, it is
  the current directory. A directory that holds no `.fettle` file is an error that names it.
- A project's files are every `.fettle` and `.tmpl` file below its directory. A name that starts
  with `.` (`.git`) is not looked at. A symbolic link to a directory is not followed, so a link back
  up the tree is no loop and no file is read twice; a link to a file is read as that file, under the
  link's name; a link that names nothing is skipped. A directory that may not be read is an error
  that names it, and so is a FIFO, socket or device with a project file's name, or a link to one: it
  is never opened. A directory named like a file (`x.fettle/`) is a directory, and is gone into.
- Every local file fettle reads by a path it is given — a project's files, what `local(…)` reads, a
  `file`'s or an `archive`'s `source`, a secret file, a vault and its passphrase file, a facts
  fixture — must be a regular file or a link to one. A directory, a FIFO or a device is refused with
  an error naming it, before it is opened.

## check

`check` parses and checks every `.fettle` file and `.tmpl` template of the project, and renders each
diagnostic with its source excerpt. A name stands for one thing: a module's types, functions, roles,
values, groups and hosts and the names a file imports share one namespace, and no binding shadows
another. A name is letters, digits and `_`; it holds no `-`. A clean check ends with one line on
standard output naming the directory as given and saying what was checked, and exits 0; with an
error it exits 1. `fettle check site` prints:

```
checked site: 4 files, 1 template, 3 hosts
```

With no directory the line begins `checked .:`.

## Templates

A template (`*.tmpl`) becomes a `file`'s content through `render("name.tmpl", arg = …)`. It begins
with `@params(name: Type, …)`; the rest is text in which `$name` and `${expr}` interpolate and `$$`
writes `$`:

```fettle-template
@params(site: Site, crt: path, key: path)
server {
@if site.port == 443
  listen ${site.port} ssl;
@else
  listen ${site.port};
@end
  server_name ${site.domain};
  ssl_certificate $crt;
  ssl_certificate_key $key;
}
```

- A line whose first non-blank characters are `@for p in xs`, `@if cond`, `@else if cond`, `@else`
  or `@end` is a directive line and writes nothing, its indentation and line end included. The lines
  between are written as they stand, once per element of a `@for` (which takes the binding forms
  and collections of the language's `for`), and for the first `@if` branch whose condition holds.
  Blocks nest, and each closes with `@end`.
- `@@` at the start of a line writes one `@`; any other line beginning with `@` (`@reboot`, a zone
  file's `@`) is text.
- The `@params` line and a directive line take comments as a `.fettle` line does, a block comment
  closing on its line (outside brackets). The text's own comment is `@/* … */`, which runs over
  lines, nests, and writes nothing: a line holding only comments writes no line, and one never
  closed is E0117. `@@/*` writes `@/*`, and `//` and a `/*` without the `@` are written as they
  stand.
- `check` checks a template against its parameters and reports each mistake, a misplaced `@else` or
  an unclosed block too, at the template's line. `fmt` never touches a template.

## fmt

`fmt` writes each file in its canonical form, comments kept: a block comment as written, the lines
inside it untouched. A directory stands for every `.fettle` file under it, and with no argument it
is the current directory. `--check` writes nothing: it names the files that are not in their
canonical form and exits 1 when there is any. How it lays out a value too long for its line is in
[the language](/reference/language/#values-over-lines).

## graph

`graph` evaluates the program for one host against a fact fixture and prints the resource graph:
each resource in the order it would run, the edges that order it, and the triggers.

```sh
fettle graph --facts debian12.json --host web1 .
```

## facts

`facts --local` runs the facts script on this machine and prints its facts; `--json` prints them in
the form of a fact fixture, so the output can be passed to `graph --facts`. Each is named as the
program reads it, `host.ipv4` as `ipv4`; [Host facts](/reference/facts/) says what each one is.

`facts <host>` gathers a host's facts over SSH, as its login user. `<host>` is a host of the
inventory in `--dir` (the current directory by default), reached as its `connect` settings say
(`user`, `port`, `key`, `password`, `hostKey`), or else `[user@]host[:port]`, where `host` may be
an alias of `~/.ssh/config` (or of `--ssh-config`).

## trust

`trust <host>` shows the fingerprint of a host key the known-hosts file does not list and, once
confirmed (`--yes` confirms at once), records it. A key that changed is refused; remove the old line
with `ssh-keygen -R` first.

## plan and apply

`plan <targets>` and `apply <targets>` plan and apply the program for the hosts of the inventory in
`--dir` that the targets name, over SSH; with `--local` they do it on this machine. What they print
and how a run proceeds are in [plan and apply](/reference/plan-and-apply/).

**Targets** are hosts and groups by name, `all` being every host: several words, comma lists
(`web,db`), and exclusions written `!name`, alone or after a `:` (`web:!web2`, `all !db1`). The hosts
run in the order the inventory declares them, each once. A name the inventory does not have, a group
with no host, or a selection that excludes every host is a usage error naming the word.

## run

`run <targets> -- <command> [args…]` runs one command on every host the targets name, the way
`ansible <pattern> -m command -a …` does. The hosts are reached as `plan` and `apply` reach them
(same targets, connection settings, `--parallel`, rollout, `--max-failures` and `--host-timeout`).

- The command runs as the login user; `--become` runs it as root the way each host's `become` says.
- The words after `--` are the program and its arguments, each quoted once for the host's shell, so
  nothing in them is expanded or split: a pipe, a redirect or a variable is written
  `-- sh -c 'df -h | tail -1'`. The command reads nothing on its standard input. A `--help` after
  the `--` is the command's, not fettle's.
- Each host's part is printed whole, in the inventory's order and byte for byte as `--parallel 1`
  prints it: a line with the host and how its command ended (`exited with status 0`, `killed by
  signal 9`, or why it did not run: `unreachable: …`, `its scripts cannot run as root: …`,
  `timed out: …`, `not run: …`), then each line it printed on standard output after `  | `, then
  each line it printed on standard error after `  ! `, on fettle's standard error. A summary line
  ends the run:

```
web1  exited with status 0
  |  10:02:11 up 3 days,  1:04,  0 users,  load average: 0.00, 0.01, 0.00
web2  unreachable: ssh deploy@10.0.0.2:22: connection refused

Run: 2 hosts; 1 succeeded, 0 failed, 1 unreachable.
```

Nothing of the program is evaluated, planned or recorded on a host: the command is not a resource.
`run --local` runs the command on this machine as fettle's own user (`--become` is refused with it).

## Exit statuses

| Command | 0 | 1 | 2 |
|---|---|---|---|
| `check` | the program is clean | an error | usage error |
| `fmt --check` | every file is canonical | a file is not | usage error |
| `plan` | nothing would change | an error, or a host not reached or not planned | something would change |
| `apply` | everything applied | anything failed, or a host was not reached, not applied, timed out or not run | usage error |
| `run` | the command exited 0 on every host | it did not on some host, or a host was not reached, timed out or not run | usage error |
