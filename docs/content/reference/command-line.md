---
title: Command line
summary: Every command, its options and exit statuses, and how a project's files are found.
weight: 10
---

## Synopsis

```
fettle check [<vault options>] [dir]
fettle fmt [--check] [files or directories…]
fettle graph --facts <fixture.json> [--facts <host>=<fixture.json>]...
    --host <name> [--ssh-config f] [<vault options>] [dir]
fettle roles [dir]
fettle facts --local [--json]
fettle facts <host> [--json] [--dir d] [--ssh-config f] [--known-hosts f]
    [--accept-new]
fettle trust <host> [--yes] [--dir d] [--ssh-config f] [--known-hosts f]
fettle plan <targets> [--only names] [--skip names] [--parallel n]
    [--host-timeout d] [--dir d] [--ssh-config f] [--known-hosts f]
    [--accept-new] [<vault options>]
fettle plan --local [--host <name>] [--only names] [--skip names]
    [--host-timeout d] [<vault options>] [dir]
fettle apply <targets> [--only names] [--skip names] [--yes] [--parallel n]
    [--max-failures n] [--stop-on-failure] [--host-timeout d] [--dir d]
    [--ssh-config f] [--known-hosts f] [--accept-new] [<vault options>]
fettle apply --local [--host <name>] [--only names] [--skip names] [--yes]
    [--stop-on-failure] [--host-timeout d] [<vault options>] [dir]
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

`get`, `update` and `vendor` manage the project's [packages](/reference/packages/).

`fettle --help` (or `-h`, or `fettle help`) prints these forms; `fettle <command> --help` (or
`fettle help <command>`) prints one command's forms and what it does; `fettle --version` prints the
version. A usage error is two lines, the mistake and where the command's help is, and exits 2.

### Vault options {#vault-options}

`check`, `graph`, `plan`, `apply`, `run` and `vault` take these. With neither, and no
`FETTLE_VAULT_PASSWORD`, the passphrase is asked for at the terminal when it is needed
([the passphrase](vault.md#the-passphrase)).

| Option | Meaning |
|---|---|
| `--vault-password-file <file>` | Read the passphrase from this file |
| `--vault-password-command <command>` | Read the passphrase from what this command prints |
| `--new-vault-password-file <file>` | `vault rekey` only: the new passphrase |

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
another; a binding may share only a resource kind's name, which never stands as a value. A name is
letters, digits and `_`; it holds no `-`. A clean check ends with one line on
standard output naming the directory as given and saying what was checked, and exits 0; with an
error it exits 1. `fettle check site` prints:

```
checked site: 4 files, 1 template, 3 hosts
```

With no directory the line begins `checked .:`. Its only options are the [vault options](#vault-options).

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
  closed is [E0117](errors.md#e0117). `@@/*` writes `@/*`, and `//` and a `/*` without the `@` are written as they
  stand.
- `check` checks a template against its parameters and reports each mistake, a misplaced `@else` or
  an unclosed block too, at the template's line. `fmt` never touches a template.

### Fragments

A template renders another with the same `render(…)`, inside `${…}`. The path is relative to the
template that renders it, and `check` checks the arguments against the fragment's `@params`, so a
wrong one is reported at the line that renders it. A shared piece of text is a fragment with
typed parameters: what Jinja calls an `include` and a `macro`.

```fettle-template
@params(name: string)
location $name {
  proxy_pass http://127.0.0.1:8080;
  proxy_set_header Host $$host;
}
```

```fettle-template
@params(domain: string, apps: [string])
server {
  listen 443 ssl;
  server_name $domain;
@for app in apps
  ${render("location.tmpl", name = "/$app/")}
@end
}
```

With `apps = ["api", "admin"]` this writes:

```nginx
server {
  listen 443 ssl;
  server_name app.example.com;
  location /api/ {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
  }
  location /admin/ {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
  }
}
```

A template that renders itself, directly or through other templates or functions, is [E0345](errors.md#e0345), which
names the templates in the cycle. Jinja's inheritance (`extends` and `block`) has no counterpart: a
common skeleton is a template that renders the fragments that differ, or each page renders the
shared head and foot.

### Indentation

An interpolation alone on its line (blanks before it, nothing after it) puts the line's blanks
before every line of its text after the first, so a fragment lines up with the nesting it is
dropped into. An empty line of the text stays empty, and a line end ending the text is left out,
as the template's line has its own (on a last line with none, the text's is kept). Anywhere else
the text goes in as it is. That is what lines up `location` above, and a list of YAML entries
under its key:

```fettle-template
@params(env: {string: string})
services:
  app:
    image: registry.example.com/app:1.4
    environment:
      ${render("env.tmpl", env = env)}
    restart: always
```

```fettle-template
@params(env: {string: string})
@for (k, v) in env
$k: "$v"
@end
```

The same holds for a value of several lines, a `Match` block of `sshd_config` here:

```fettle-template
@params(users: [string], sftpRules: string)
PermitRootLogin no
AllowUsers ${users.mkString(" ")}
Match Group sftp
    $sftpRules
```

```fettle
val sftpRules = """
  ForceCommand internal-sftp
  ChrootDirectory /srv/sftp/%u
  AllowTcpForwarding no
  """
```

Text with something before it on its line is not indented; `indent(n)` puts `n` spaces before each
line after the first, as Jinja's `indent` does, for text built that way:

```fettle
val banner = "Notice:  " + notice.indent(9)
```

### The managed-file header

A file fettle writes can say so at its top, so whoever opens it on the host knows a hand edit will
not last. `managed` is that text, and `comment()` writes it in the file's comment syntax:

```fettle-template
@params(port: int)
${managed.comment()}
listen $port;
```

renders as

```text
# Managed by fettle: do not edit this file by hand.
# Local changes are overwritten on the next apply.
listen 80;
```

`managed` is the same on every run and every host (no date, host or user in it), so the header
never makes a file change by itself and a second plan shows nothing. A project's own `managed`
hides the built-in one.

`comment(open, close)` takes the file's own comment marker:

| Call | Writes each line as | For |
|---|---|---|
| `comment()` | `# line` | shell, YAML, INI, nginx, systemd |
| `comment("//")` | `// line` | JavaScript, Go, Caddyfile, C++ |
| `comment(";")` | `; line` | INI, zone files, Lisp |
| `comment("--")` | `-- line` | SQL, Lua, Haskell |
| `comment("/*", "*/")` | `/*`, then each line indented two spaces, then `*/` | C, CSS |
| `comment("<!--", "-->")` | `<!--`, then each line indented two spaces, then `-->` | XML, HTML |

A blank line becomes the marker alone (empty inside a block), so no line ends in a space; a line
end ending the text ends the comment, and empty text writes nothing. An empty marker is [E0470](errors.md#e0470), and
text holding the end marker, which would close the comment early, is [E0471](errors.md#e0471), both at `check` when
they are literals. `comment` works on any string, not only `managed`:
`"Generated from the inventory".comment("//")`.

## fmt

`fmt` writes each file in its canonical form, comments kept: a block comment as written, the lines
inside it untouched. A directory stands for every `.fettle` file under it, and with no argument it
is the current directory. `--check` writes nothing: it names the files that are not in their
canonical form and exits 1 when there is any. It is the only option. How it lays out a value too long for its line is in
[the language](/reference/language/#values-over-lines).

## graph

`graph` evaluates the program for one host against a fact fixture and prints the resource graph:
each resource in the order it would run, the edges that order it, and the triggers.

```sh
fettle graph --facts debian12.json --host web1 .
```

| Option | Meaning |
|---|---|
| `--facts <fixture.json>` | Required: the facts, as `fettle facts --json` writes them |
| `--facts <host>=<fixture.json>` | The facts of another host of the inventory whose [`at` block](at-blocks.md#graph) reads them; may be given for each. A file with `=` in its name is given with a directory, as `./a=b.json` |
| `--host <name>` | Required: the host of the inventory to evaluate the program for |
| `--ssh-config <f>` | The SSH configuration `host.login` is read from (`~/.ssh/config`) |

It also takes the [vault options](#vault-options).

## roles

`roles` lists the roles the project applies, under the target of each `apply`, each role with the
roles it calls indented below it. These are the names `--only` and `--skip` take. No host is
reached, so a role called only on some hosts (inside an `if`) is listed too.

```
apply web
  nginx
    tls
  backups
```

## facts

`facts --local` runs the facts script on this machine and prints its facts; `--json` prints them in
the form of a fact fixture, so the output can be passed to `graph --facts`. Each is named as the
program reads it, `host.ipv4` as `ipv4`; [Host facts](/reference/facts/) says what each one is.

`facts <host>` gathers a host's facts over SSH, as its login user. `<host>` is a host of the
inventory in `--dir` (the current directory by default), reached as its `connect` settings say
(`user`, `port`, `key`, `password`, `hostKey`), or else `[user@]host[:port]`, where `host` may be
an alias of `~/.ssh/config` (or of `--ssh-config`).

| Option | Meaning |
|---|---|
| `--local` | This machine's facts, with no host given |
| `--json` | Print a fact fixture |
| `--dir <d>` | The project whose inventory names the host (`.`) |
| `--ssh-config <f>`, `--known-hosts <f>`, `--accept-new` | As for [`plan`](#run-options) |

## trust

`trust <host>` shows the fingerprint of a host key the known-hosts file does not list and, once
confirmed (`--yes` confirms at once), records it. A key that changed is refused; remove the old line
with `ssh-keygen -R` first.

| Option | Meaning |
|---|---|
| `--yes` | Record the key without asking |
| `--dir <d>` | The project whose inventory names the host (`.`) |
| `--ssh-config <f>`, `--known-hosts <f>` | As for [`plan`](#run-options) |

## plan and apply

`plan <targets>` and `apply <targets>` plan and apply the program for the hosts of the inventory in
`--dir` that the targets name, over SSH; with `--local` they do it on this machine. What they print
and how a run proceeds are in [plan and apply](/reference/plan-and-apply/).

### Targets {#targets}

Targets are hosts and groups by name, `all` being every host: several words, comma lists
(`web,db`), and exclusions written `!name`, alone or after a `:` (`web:!web2`, `all !db1`). The hosts
run in the order the inventory declares them, each once. A name the inventory does not have, a group
with no host, or a selection that excludes every host is a usage error naming the word.

### Options {#run-options}

These are the options of `plan`, `apply` and `run`. One that not all three take says which do.

| Option | Default | Meaning |
|---|---|---|
| `--local` | off | Work on this machine, with no SSH. Takes no targets |
| `--host <name>` | the only host | With `--local`: the host of the inventory this machine is |
| `--only <names>` | everything | `plan`, `apply`: only this [part of the program](#part-of-a-program). May be repeated |
| `--skip <names>` | nothing | `plan`, `apply`: all but this part. May be repeated |
| `--yes` | off | `apply`: do not ask before applying. Needed away from a terminal |
| `--become` | off | `run`: run the command as root, the way the host's `become` says |
| `--parallel <n>` | 32 | How many hosts are at work at once |
| `--max-failures <n>` | the rollout's | `apply`, `run`: start no further host once more than `n` have failed |
| `--stop-on-failure` | off | `apply`: stop a host at its first failed resource |
| `--host-timeout <d>` | none | The longest a host may take to plan and, separately, to apply or run: `30s`, `10m` (`ms`, `s`, `m`, `h`, `d`) |
| `--dir <d>` | `.` | The project's directory. With `--local` it may also be given as an argument |
| `--ssh-config <f>` | `~/.ssh/config` | The SSH configuration to read |
| `--known-hosts <f>` | `~/.ssh/known_hosts` | The known-hosts file, over the configuration's `UserKnownHostsFile` |
| `--accept-new` | off | Record the key of a host the known-hosts file does not list. A changed key is still refused |

With `--local`, the options about several hosts, SSH or becoming root are usage errors: `--parallel`,
`--max-failures`, `--ssh-config`, `--known-hosts`, `--accept-new` and `--become`. All three commands also take the
[vault options](#vault-options).

[= warning =]
`--accept-new` trusts whatever answers the first time. Use it where hosts are made and thrown away, not
for one whose fingerprint you can check with `fettle trust`.
[= /warning =]

### Part of a program

`--only` and `--skip` plan and apply part of the program, the way `ansible-playbook --tags` and
`--skip-tags` do. Nothing is declared for it: the names are the program's own roles, which
[`fettle roles`](#roles) lists.

```sh
fettle plan web --only nginx
fettle apply web --only nginx,php
fettle apply web --skip backups
fettle apply web --only nginx --skip tls
fettle apply web --only 'file /etc/hosts'
```

- **A role** stands for every resource it declares and every role it calls, at any depth, each time
  it is called. Where two modules have a role of one name, the name means both; `ufw.allow` is the
  one in the module or package `ufw`.
- **A resource** is written as the plan shows it, kind and title in one quoted argument. A title
  that holds several resources (the lines of a file) means all of them.
- Both options take a comma list and may be repeated. A resource runs to the end of its argument,
  so it comes last in a list. `--skip` takes away from what `--only` names, or from the whole
  program. A resource that two roles declare stays selected while either role is.
- The whole program is still checked and evaluated, so a selection never changes a value.

The summary counts what was left out, and the exit status is that of the selected part alone: a
`plan` whose selected resources are as declared exits 0.

#### What a selected resource needs

Nothing more is applied than was asked for. When the plan
changes a resource that comes after an unselected one which is out of date, or runs an action on
it, a line marked `?` says so:

```
web1 (debian 12, amd64)
  + file /etc/nginx/conf.d/a.conf                   9 lines
  ? package nginx                                   needed, but not selected: wo
uld be created (install 1.22.1-9)

Plan: 1 host; 1 to create, 0 to change, 0 to remove, 0 actions. 6 resources not
 selected.
```

A resource that cannot be made without the unselected one (a file whose directory is not on the
host, a command whose program a package was to install) cannot be planned, and the plan says which
resource `was left out of this run`.

#### Actions of unselected resources

A selected change still runs the action it triggers on a resource `--only` does not
name: `--only 'file /etc/nginx/conf.d/a.conf'` reloads nginx. On a resource that `--skip` names the
action is not run but stays pending, and the next run that selects the resource runs it. Actions
an earlier run left pending on unselected resources stay pending too. The plan shows both with `?`.

#### Names that match nothing

A role the program does not apply is a usage error (exit status 2)
that suggests the nearest name. A name that matches on some of the hosts and not on others is fine;
one that matches on none of the hosts planned, or a selection that leaves nothing, is an error
(exit status 1), and `apply` then changes nothing.

## run

`run <targets> -- <command> [args…]` runs one command on every host the targets name, the way
`ansible <pattern> -m command -a …` does. The hosts are reached as `plan` and `apply` reach them
(same targets, connection settings and rollout), and the options are [listed with theirs](#run-options).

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

## Files and environment {#environment}

| File | What fettle uses it for |
|---|---|
| `~/.ssh/config` | Host names, ports, users, keys and jump hosts the inventory leaves out ([the session](reaching-a-host.md#the-session)) |
| `~/.ssh/known_hosts` | The keys hosts are checked against; `trust` and `--accept-new` add to it |
| `fettle.hocon`, `fettle.sum`, `vendor/` | In the project: its [packages](packages.md) |
| `~/Library/Caches/fettle/pkg` | Fetched packages, on macOS; `$XDG_CACHE_HOME/fettle/pkg` elsewhere |

What it keeps on a host is in the [security model](../security-model/_index.md#what-is-on-a-host).

| Variable | What fettle uses it for |
|---|---|
| `FETTLE_VAULT_PASSWORD` | The vault's passphrase, where no [vault option](#vault-options) gives it |
| `FETTLE_SSH_PASSPHRASE` | The passphrase of an SSH key that needs one, in place of asking |
| `SSH_AUTH_SOCK` | The SSH agent, which is tried before any key file |
| `VISUAL`, `EDITOR` | The editor of `vault create` and `vault edit`, else `vi` |

## Exit statuses

| Command | 0 | 1 | 2 |
|---|---|---|---|
| `check` | the program is clean | an error | usage error |
| `fmt --check` | every file is canonical | a file is not | usage error |
| `plan` | nothing would change | an error, or a host not reached or not planned | something would change |
| `apply` | everything applied | anything failed, or a host was not reached, not applied, timed out or not run | usage error |
| `run` | the command exited 0 on every host | it did not on some host, or a host was not reached, timed out or not run | usage error |
| any other command | it did what it was asked | it did not | usage error |

A usage error of `plan` is 2 as well, the status that says something would change. A script that acts
on a 2 can tell them apart by standard output, which is empty after a usage error and ends with the
`Plan:` line otherwise.
