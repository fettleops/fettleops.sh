---
title: Commands and waiting
summary: The command and waitFor resource kinds.
weight: 80
---

## command

- **Title:** name
- **Fields:** `run` (required), `creates`, `removes`, `unless`, `onlyIf`, `always`, `okStatus` (`[0]`), `failIfOutputHas`, `dir`, `environment`, `user`; action `run`
- **Providers:** POSIX shell

A `command` runs only when every guard it has says so:

| Guard | The command runs while |
|---|---|
| `creates = "/path"` | the path is missing |
| `removes = "/path"` | the path exists |
| `unless = cmd(…)` | that command fails |
| `onlyIf = cmd(…)` | that command succeeds |

A path counts as existing when anything is at it, a dangling symbolic link included. The guards
run in the plan's probe, so `fettle plan` shows `> command name` with the reason (`/var/old
exists`) only when the command will run. A command with no guard needs `always = true`, which runs
it on every apply, or a trigger (`on conf -> run`), and `fettle check` refuses one with neither
(E0222). A triggered command still checks its guards first. A guard whose program is not on the
host yet, while a `package`, `command` or `archive` before it is still to apply, plans as
`> command name (pg_isready is not installed yet)` and is run again at apply, once that has run.
So does a guard whose program is in a `gitCheckout`, a `directory` with a `source` or a `venv` still
to apply, or is a `file` or `download` itself. An `unless` or `onlyIf` that keeps the command from
running now, and names a path that a resource before it changes, shows it as `*` may run.
A `creates` that a resource before the command removes, or a `removes` that one makes, shows the
command as one that will run, or `*` may run when it has other guards
([what a change brings along](../plan-and-apply.md#what-a-change-brings-along)).

A command succeeds when it exits with a status `okStatus` lists, `[0]` when not given; 0 is not
implied, so list it. With `failIfOutputHas`, it also fails when that text, matched exactly, is in
its standard output or its standard error, whatever its status:

```fettle
command "import queue"
  run = cmd("/usr/local/bin/importer", "/var/spool/app/queue")
  removes = "/var/spool/app/queue"
  okStatus = [0, 1]
  failIfOutputHas = "ERROR"
```

The report of a failure names the rule (`exited with status 2, which okStatus = [0, 1] does not
accept`, or `its output holds ERROR`) with the last lines of standard error, or the lines holding
the text. A command that handles a secret shows none of its output. A status outside 0 to 255 or an
empty list is E0293 and an empty `failIfOutputHas` E0294, at `fettle check` when written out and at
plan when computed. `unless` and `onlyIf` take neither: their status is their answer.

### Where, with what, and as whom a command runs

Three fields set the command's surroundings, and its `unless` and `onlyIf` run in the same ones,
so a guard checks what the command would see:

| Field | Type | The command runs |
|---|---|---|
| `dir` | path | in that directory |
| `environment` | `{string: string or secret}` | with those variables exported |
| `user` | string | as that user, through `su` (needs a root login, or `become`) |

```fettle
command "migrate"
  run = cmd("bin/rails", "db:migrate")
  unless = cmd("bin/rails", "db:migrate:status")
  dir = "/srv/app"
  user = "deploy"
  environment = {
    "RAILS_ENV": "production",
    "SECRET_KEY_BASE": secret.vault("app.vault", "key_base"),
  }
```

The plan shows them after the reason, a secret's value as `(secret)`: here ``> command migrate
`unless` failed with status 1 (as deploy in /srv/app with RAILS_ENV=production,
SECRET_KEY_BASE=(secret))``, on one line.

A variable's name is a letter or `_`, then letters, digits and `_` (E0450), and is given once
(E0451). A secret value never appears in the plan, the report, the script fettle sends, or any
process's arguments on the host: it travels on the step's standard input, ahead of the command's
own `.stdin(…)`, and is exported by the shell that runs the command. A command with a secret
variable shows none of its output.

`user` wins over an enclosing `as "…"`. The command runs through `su` without a login shell: the
user's profile files are not read, and `HOME`, `USER`, `LOGNAME` and `SHELL` are the user's.

`creates` and `removes` stay absolute paths, checked as the login; write `"$appDir/done"` where
Ansible would write a path relative to `chdir`.

A user or directory that is not on the host fails the command at plan, naming it (``there is no
user `deploy` on the host``), unless a resource before the command is still to make it: then it
plans as `> command migrate (no user `deploy` yet)` and runs once that has applied. So does a
directory the command's user cannot enter (`` `deploy` cannot enter `/srv/app` ``), which waits for
a resource before it that may open it: one that makes the directory, sets its owner or mode or
those of a directory above it, or puts the user in a group. A command is
ordered after the `user` it runs as and the `directory` it runs in.

In `run`'s shell text (`sh"…"` or `sh"""…"""`) each interpolation is quoted as one word, and a
list standing alone as a word, outside any quotes, gives each of its elements a word of its own,
as in `cmd"…"`; an empty list gives none. A word ends at white space or the shell's `;`, `&`, `|`,
`)`, `<` and `>`, and starts after white space or `;`, `&`, `|` and `(`, so
`for x in $xs; do echo "$$x"; done` loops over the elements. A list of options built with `map`
goes straight into the command:

```fettle
role app(name: string, ports: [string])
  val args = ports.map(p -> "--publish=$p")
  command "recreate"
    run = sh"""
      docker rm -f $name
      docker run -d --name $name $args nginx
      """
    always = true
```

With `app("web", ["80"])`, `fettle graph` shows the shell text it runs, the `=` putting the
option in quotes; with `["80", "443"]` it would run two `--publish` options:

```
1. command "recreate"
     run = sh("docker rm -f web\ndocker run -d --name web '--publish=80' nginx")
     always = true
```

A list inside quotes (`"$args"`) or joined to other text (`x$args`) has no one place for its
words and is E0287; build one word with `mkString` instead (`${args.mkString(",")}`). A secret in
a list is refused as any secret in a command's arguments is (E0209): pass it with `.stdin(…)`.

## waitFor

- **Title:** `port <n>`, an `http://` or `https://` URL, or an absolute path
- **Fields:** `address` (a port's host, `127.0.0.1`), `status` (a URL's, one or a list; any 2xx), `contains`, `insecure` (`false`; an `https://` URL's certificate unverified); `timeout` is `5m`, `delay` `1s`
- **Providers:** `bash`, `/proc/net/tcp` or `nc` for a port; `curl` or `wget` for a URL

`waitFor` waits for a condition on the host before what follows it runs, and changes nothing. Its
title says what to wait for:

```fettle
service "postgresql"
  running = true

waitFor "port 5432"

waitFor "http://localhost:8000/health"
  contains = "ok"
  timeout = 2m

waitFor "/run/app/app.sock"
```

| Title | Holds when | Fields |
|---|---|---|
| `port 5432` | the port takes a TCP connection | `address` (`127.0.0.1`) |
| `http://…` or `https://…` | the URL answers with a 2xx status | `status` (a status, or a list of them), `contains`, `insecure` |
| `/path` | the path exists | `contains` (the file holds the text) |

`contains` is one line of text, matched as written. The URL is fetched on the host, so `127.0.0.1`
is the application running there. `status` takes one status or a list, any of which will do.
`insecure = true` accepts an `https://` URL's certificate without verifying it, for a service with a
self-signed certificate:

```fettle
waitFor "https://127.0.0.1:8443/health"
  status = [200, 204]
  insecure = true
```

A condition that already holds is in sync. One
that does not plans a wait, which the summary counts apart from changes:

```
web1 (debian 12, amd64)
  ~ service postgresql                              start
  ~ waitFor port 5432                               (wait up to 5m)

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions. 1 condition to w
ait for.
```

At apply the condition is probed again every `delay` (one second unless set) until it holds, when
the progress line says `waited` and nothing counts as changed, or until its `timeout` (five minutes
unless set) has passed. A wait that times out fails with what the last probe saw (for a URL,
`it did not hold within 5m: status 503`), and stops that host, since what follows it expects the
condition met:

```
failed: web1 waitFor port 5432 (site.fettle:4:1): it did not hold within 5m: not
hing took a connection on 127.0.0.1 port 5432
```

A port is tested by connecting with `bash`'s `/dev/tcp`. On a host without `bash` (BusyBox), a
loopback port is found listening in `/proc/net/tcp` and `/proc/net/tcp6`; elsewhere `nc -z` is
used. `timeout 5` bounds the connection where the host has `timeout`. A URL is fetched with `curl`,
else `wget`, following redirects, for at most ten seconds; `insecure` passes `curl -k` or
`wget --no-check-certificate`. A host with none of these tools cannot be planned, unless a
`package`, `command` or `archive` before the wait is still to apply. The wait then plans as
`(curl or wget is not installed yet; wait up to 5m)`, and if that resource fails, the wait fails
too, naming both tools and the resource:

```
failed: web1 waitFor http://127.0.0.1:3000/health (site.fettle:9:1): the host ha
s neither `curl` nor `wget` to fetch a URL with, and `package curl` failed
```

`fettle check` refuses a title that is none of the three forms (E0296), a field its form does not
take, such as `status` on a port, `insecure` on an `http://` URL or `retries` on any `waitFor`
(E0297), a `status` outside 100 to 599, an empty or multi-line `contains` or an `address` holding a
space (E0298), and an empty `status` list (E0366).
