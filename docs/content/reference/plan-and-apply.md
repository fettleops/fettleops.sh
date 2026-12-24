---
title: Plan and apply
summary: What a plan shows, the resource kinds, how a run orders and applies them, rollouts, failure limits and timeouts.
weight: 30
---

## plan

`fettle plan <targets>` connects to each host the targets name as its `connect` settings say,
gathers its facts, evaluates the program for it, probes every resource in one round trip, and
prints what would change under the host's heading. One summary line covers the run:

```
web1 (debian 12, amd64)
  + package nginx                                   install 1.22.1-9
  + directory /etc/nginx/tls                        mode 0750, owner root:root
  + file /etc/nginx/tls/a.example.com.key           (secret), mode 0600
  + file /etc/nginx/conf.d/a.example.com.conf       9 lines
  > service nginx                                   start, enable; reload if tri
ggered
web2 (debian 12, amd64)
  ~ file /etc/nginx/conf.d/b.example.com.conf
      @@ -2 +2 @@
      -  listen 80 ssl;
      +  listen 443 ssl;
  > service nginx                                   reload (file /etc/nginx/conf
.d/b.example.com.conf)

Plan: 2 hosts; 4 to create, 1 to change, 0 to remove, 2 actions.
```

| Mark | Meaning |
|---|---|
| `+` | creates |
| `~` | changes (a line diff for text under 256 KiB) |
| `-` | removes (`present = false`) |
| `>` | runs an action a trigger asked for, or a command its guards say will run |
| `!` | a command that runs every time |
| `x` | a resource that cannot be planned |
| `*` | may change, or an action that may run, by what is applied before it ([what a change brings along](#what-a-change-brings-along)); or a step of a [`rescue`](#recovery) |
| `?` | something a run of [part of the program](/reference/command-line/#part-of-a-program) leaves undone that bears on it |

A secret is shown as `(secret)`, never its content, with the mode a new file will have. Every script, the facts' among them, runs as
root the way the host's `become` says, or as the login user where it has none.

`plan` exits 0 when nothing would change, 2 when something would, and 1 on an error — a host not
reached or not planned among them, whatever the other hosts would change.

### Hosts that cannot be planned

A host that cannot be used does not stop the others: under its name is one line saying which
trouble it is, the summary counts it, and the exit status is 1:

```
web1
  unreachable: ssh deploy@10.0.0.11:22: …
web2
  its host key is not trusted: ssh deploy@10.0.0.12:22: …; if that is its key, r
ecord it with `fettle trust`
db1
  the login was refused: ssh deploy@10.0.0.13:22: …
db2
  its scripts cannot run as root: become root: sudo needs a password to run as `
root`, …

Plan: 4 hosts; 0 to create, 0 to change, 0 to remove, 0 actions. 3 hosts unreach
able. 1 host not planned.
```

A host is `unreachable` when it was not connected to, its key is not trusted, its login was refused
or its session broke; `not planned` when its scripts cannot run as root, its facts cannot be
gathered, the program has errors for it, or its plan cannot be made.

### Planning this machine

`fettle plan --local` does the same on this machine, with no connection: the program of one host of
the inventory (`--host`, or the only one) against this machine's facts.

```
me (macos 15.1, arm64)
  + directory /srv/site                             mode 0750
  ~ file /srv/site/index.html
      @@ -2 +2 @@
      -<h1>Old</h1>
      +<h1>New</h1>

Plan: 1 host; 1 to create, 1 to change, 0 to remove, 0 actions.
```

### A path's directory

A `file`, `directory`, `symlink`, `download`, `archive` or `venv` creates its own path and nothing
above it. The directory it is created in (and an `archive`'s `into`, when that is to be made) must
already be a directory on the host, or be declared by a `directory` of the same host, which the
path then comes after, or be left to a resource that applies before the path and may make it.
Otherwise the resource cannot be planned, its `x` line naming the directory and where the resource
is declared, so `apply` changes nothing on that host, and a mistyped `/etc/cady` is caught before
anything changes:

```
  x file /srv/app/site/index.html                   cannot be planned: its direc
tory /srv/app/site does not exist on the host and is not declared (main.fettle:4
:3); declare it with `directory "/srv/app/site"`
```

A resource that may make a directory fettle cannot see in advance is a `package`, a `command`, an
`archive`, a `gitCheckout` at, under or above the directory, a `venv` at or above it, a `user`
whose home it is, and a
resource of a [custom kind](/reference/custom-kinds/) whose `makes` names the directory or one
below it. When one of them comes before the path in the host's order and the plan finds it still to
apply, the missing directory is left to it, and the path's line says so. On a fresh host,
`package "caddy"` followed by `file "/etc/caddy/Caddyfile"` plans as:

```
  + package caddy                                   install
  + file /etc/caddy/Caddyfile                       3 lines (its directory /etc/
caddy is to be made by `package caddy`)
```

The line names the likely makers only. A package or command is likely when its name (an
archive's: the file name of its path) is a component of the directory's path, or such a component
followed by a digit, `-` or `.`: `nginx` and `nginx-extras` for `/etc/nginx/sites-available`,
`php8.3-fpm` for `/etc/php/8.3/fpm`, `postgresql` for `/etc/postgresql/16/main`. A
`gitCheckout`, a `venv`, a `user` and a resource whose `makes` names the directory always are. When none is
likely, all of them are named if there are at most three, else the first and the last with a
count:

```
  + file /etc/letsencrypt/renewal-hooks/deploy/reload-nginx  2 lines (its direct
ory /etc/letsencrypt/renewal-hooks/deploy is to be made by `package unzip` … `co
mmand certbot-app.example.com` (9 earlier resources))
```

Only the wording narrows: the path still waits for every earlier resource that may make its
directory. Just before the path is made, `apply` checks the directory again, whichever of them made
it. If it is still missing, the path fails with ``its directory /etc/caddy does not exist, though
`package caddy`, applied before it, was to make it``, or, when that package failed, ``…, and
`package caddy` failed``; the host stops there, every resource after it skipped. A resource that comes after the path, or that is already as declared and so will
not run, leaves nothing to wait for.

Every resource that cannot be planned gets its own line. A directory declared `present = false`
above a path that is kept, or a directory that is a file on the host or is declared as one, is
refused the same way. A resource being removed, or already there, needs nothing of its directory.
The directories are probed in the plan's one round trip.

### What a change brings along

The plan probes the host before anything is applied. A resource that reads a path an earlier
resource changes can be as declared now and still change once that resource has run: a `venv`
whose requirements file is in a checkout that moves to a new commit, or a `nodeModules` whose lock
file a `file` rewrites. The plan shows each such resource, why, and the actions it would start, so
what you approve is what the apply may do. After a push that changed both `requirements.txt` and
`package-lock.json`:

```
web1 (debian 12, amd64)
  ~ gitCheckout /srv/app                            revision 008863cd21f5 -> 740
efe34ee5a (branch main)
  * venv /opt/app                                   may change: it reads /srv/ap
p/requirements.txt, in `gitCheckout /srv/app`, which changes first
  * nodeModules /srv/app                            may change: it reads /srv/ap
p/package-lock.json, in `gitCheckout /srv/app`, which changes first
  * service app                                     restart if venv /opt/app or 
nodeModules /srv/app changes

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions. 2 resources may 
change, 1 action may run.
```

A `*` line is a "may": the apply probes the resource again at its turn and changes it only if it
needs it, and runs the action only if one of its sources changed. fettle does not fetch the new
commit to compare the files, as a plan never writes to the host. Where the plan can tell for
certain, the line is an ordinary change: a `file` or an edit that rewrites the very requirements
file or lock file whose hash the `venv` or `nodeModules` records, or that removes a command's
`creates` (or makes its `removes`) when that is the command's only guard:

```
  ~ file /srv/app/requirements.txt
      @@ -3 +3 @@
      -flask==3.0.3
      +flask==3.1.0
  ~ venv /opt/app                                   it reads /srv/app/requiremen
ts.txt, which `file /srv/app/requirements.txt` changes first
  > service app                                     restart (venv /opt/app)
```

| Resource | Reads |
|---|---|
| `venv` | its `requirements` file and every file it includes (`-r`, `-c`) |
| `nodeModules` | its lock file, `package.json`, and an `npm-shrinkwrap.json` that would take over |
| `command` | its `creates` and `removes`; the paths its `unless` and `onlyIf` name, its `dir`, and the paths in its `environment` |
| `archive` | its `creates` |
| `lineInFile`, `blockInFile`, `replaceInFile`, `iniSetting` | the file it edits |
| `directory` with `recurse` | its tree, where an `archive` unpacks into it |

What changes a path is a `file`, `symlink`, `download`, `directory`, `gitCheckout`, `archive` (its
path and `into`), `venv`, `nodeModules` (its `node_modules`) or edit, and a resource that may
change itself. Only a change that can matter counts: one of only `owner`, `group` or mode changes
no content, a `creates` rewritten cannot make its command run, and a `command` or `package` is not
counted, as fettle cannot see what they write. A `file` does not follow a checkout it lies in: it
declares its whole content, and git leaves a file it does not track alone. A program with no such
link shows no `*` line, and finding the links costs nothing: they come from the plan's one probe.

`*` lines are counted apart in the summary. They never stand alone, since something changes before
them, so they leave `plan`'s exit status as it is: 2 when something changes.

## apply

`fettle apply <targets>` (or `fettle apply --local`) prints the plan of every host, asks once for the
whole run at a terminal (`--yes` skips the question; away from a terminal it is required), then
applies the hosts. A host not reached, or whose plan has a resource that cannot be planned, is not
applied, and the others are. Each host's line ends the run, `unreachable` or `not applied` in place
of the counts for one that was not, and one summary names every host:

```
web1  [3/3]  changed 3
db1   unreachable
web1, db1: done in 4 s. 3 changed, 0 failed, 1 unreachable.
```

The count is what the host's apply got to of the whole: every line of its plan, `*` lines included,
and anything that did work the plan did not show, such as a resource a `command` before it changed.
A resource or action skipped because of a failure was not got to; a `*` action that was not wanted
was. The count never shows more done than the whole.

`apply` exits 0 when everything applied, and 1 when anything failed or a host was not reached, not
applied, timed out or not run.

### On each host

Every resource is applied in order: probed again, changed, and probed once more to verify it.

- **Order.** Each resource comes after what it needs — a path after its directory, a user after its
  groups, a job after its user, an owner after its user and group, and whatever `after` names —
  and otherwise in the program's order. A trigger orders nothing but its action. The plan lists the
  resources in the order they run.
- **Removals.** What is declared `present = false` is removed after everything else, in the reverse
  of that order: whatever must exist before a resource to create it is removed after it, so a user
  goes before its groups, a file before its directory, a service is stopped before its package
  goes.
- **Failures.** A resource that fails skips only what depends on it; what else is to happen then is
  a [`rescue`](#recovery)'s to say. A resource after it that the
  plan left waiting for something it may supply (a program, a service, a file, a repository's
  package) is still tried, and if that is still missing, its failure names the cause:
  ``ufw is not installed, and `package ufw` failed``. Two things need every resource before them to
  have applied: once anything on a host has failed, the host is not restarted by a
  [`reboot`](#reboot), and no directory is [purged](#directory-with-a-source).
- **Files.** A file's content travels on standard input to a temporary file beside the target, is
  checked by `validate` (in which `staged`, or `%s`, names the staged file) and moved into place, so a file that does
  not validate never replaces a working one.
- **Triggers.** `on conf -> reload` asks for an action when `conf` changes. As with an Ansible
  handler, the trigger orders only the action: the service's own state (`running`, `enabled`)
  applies where the order puts it, and the reload runs once, right after the last of its sources,
  and only if one of them changed. The plan shows the action on its own line at that place. Before
  such a change, the action is written to the host's pending record (`/var/lib/fettle/pending`, or
  `~/.local/state/fettle/pending` for a non-root login) and cleared once the action has run, so an
  action a failed run left behind runs on the next one; an action whose source failed is skipped
  and stays pending. Programs applied to one host share its record: an action whose resource this
  program does not declare stays there for the program that does. A restart asked for in the same
  run as a reload or a start does both, after the sources of all of them. An action is not run
  when its own resource changes after every source that changed and that change does its work: a
  service the run starts already reads the new configuration, and a declared kind whose `apply` is
  the action's own command (a container recreated for new settings) is remade once.

### Triggers and order

A trigger lets a service start early and reload late. On RHEL, where installing nginx does not
start it, nginx must be running before `certbot --webroot` asks it to serve the challenge, and
must reload once the site's configuration, written after the certificate, changes:

```
role site()
  // `server()` installs nginx and starts it.
  server()
  val root = "/usr/share/nginx/html"
  val cert = command "cert"
    run = cmd"certbot certonly --webroot -w $root -d a.example.com"
    creates = "/etc/letsencrypt/live/a.example.com/fullchain.pem"
  val conf = file "/etc/nginx/conf.d/a.conf"
    content = "server {}\n"
    after cert
  service "nginx"
    running = true
    on conf -> reload
```

The service is declared first, by `server()`, so the plan lists its start there, before the
certificate's command; the reload comes last, on its own line after the file's,
`> service nginx  reload (file /etc/nginx/conf.d/a.conf)`.

A source of `on` may also be a value the role binds later, in the resource's block or a block
around it, so the service can carry its trigger where it is declared:

```
role site()
  service "nginx"
    running = true
    on conf -> reload
  val conf = file "/etc/nginx/conf.d/a.conf"
    content = "server {}\n"
```

A name bound in another role, or only inside a later `if` or `for` block, is an unknown name
(E0201). Since a trigger is no ordering, it is never part of an ordering cycle: `after nginx` on
the certificate, where `nginx` is the service the configuration reloads, is fine. A resource that
names itself in its own trigger is an error (E0405). `fettle graph` lists no edge for a trigger,
and its `triggers:` line says where the action runs when that is not its resource, here for a
configuration declared after its service:

```
triggers:
  file /etc/app.conf -> service app reload; runs after `file /etc/app.conf`
```

### Once for the whole run

A `once` block holds what one host does for every host of the run, such as migrating the database
that all the web servers use. Here each web server takes a new release, the first one migrates the
database, and then every one restarts:

```fettle
connect all
  user = "deploy"
  become = Sudo

group web
  host web1 at "203.0.113.10"
  host web2 at "203.0.113.11"

role release(version: string)
  val done = "/srv/app/.migrated-$version"
  val code = gitCheckout "/srv/app"
    repo = "https://git.example.com/app.git"
    tag = version
  val schema = once
    command "migrate"
      run = sh"/srv/app/bin/migrate && touch $done"
      creates = done
  service "app"
    running = true
    on code, schema -> restart

apply web -> release("v2")
```

`once` stands alone on its line, and `val schema = once` names the block, for `on` and `after`. The
plan names the host that does the block, and shows the restart on both:

```
web1 (debian 12, arm64)
  ~ gitCheckout /srv/app                            revision 03270658d33a -> 771
c1e23efd2 (tag v2)
  > command migrate                                 /srv/app/.migrated-v2 does n
ot exist; once, on web1
  > service app                                     restart (gitCheckout /srv/ap
p, command migrate)
web2 (debian 12, arm64)
  ~ gitCheckout /srv/app                            revision 03270658d33a -> 771
c1e23efd2 (tag v2)
    command migrate                                 once, on web1
  > service app                                     restart (gitCheckout /srv/ap
p, command migrate)

Plan: 2 hosts; 0 to create, 2 to change, 0 to remove, 3 actions.
```

The apply prints the migration on `web1` only, and a second apply has nothing to do:

```
web1  changed gitCheckout /srv/app
web1  changed command migrate
web1  changed service app: restart
web2  changed gitCheckout /srv/app
web2  changed service app: restart
web1  [3/3]  changed 3
web2  [2/2]  changed 2
web1, web2: done in 0 s. 5 changed, 0 failed, 0 unreachable.
```

- **Which host.** The first of the run, in the inventory's order, that declares the block's resource
  and can be planned. Where `web1` is unreachable or left out of the run, `web2` does it. The choice
  is made in the plan and does not move during the apply.
- **The others wait.** The block keeps its place in the program: on every host, what is declared
  before it is done before it, and what is declared after it waits until the block is done. The wait
  does not count in a host's `--host-timeout`.
- **Once a run, not once a batch.** In a [rollout](#rollouts-failure-limits-and-timeouts) the first
  batch does the block and later batches do not repeat it, where Ansible's `run_once` under `serial`
  runs once in each batch. A later batch still runs the old release after the migration, so the
  old release must work with the new schema.
- **When it fails.** No other host tries it. Every host skips what comes after the block, so the
  servers here are not restarted. Each keeps its restart pending for the next apply:

```
web1  changed gitCheckout /srv/app
web1  failed  command migrate
web1  skipped service app
web2  changed gitCheckout /srv/app
web2  skipped command migrate
web2  skipped service app
web1  [2/3]  changed 1, failed 1, skipped 1
web2  [1/2]  changed 1, skipped 2
```

The ending says why: `skipped: web2 command migrate: it is done once a run, on web1, which did not
do it`.

A `once` block has these limits:

- **fettle remembers nothing between runs.** The command's own guard says whether the work is
  done. With `always = true` in its place, every apply migrates and restarts every server. A command
  with only a trigger (`on code -> run`) is not repeated by a second apply, but its run does not
  count as a change of the command, so `on schema -> restart` restarts nothing.
- **The guard is read on the host that does the block.** The file `creates` names is on `web1`, so a
  later run in which `web2` does the block migrates again and restarts again. Use a migration that is
  safe to repeat, or an `unless` that asks the database.
- **The plan reads the guard before the new release is there.** With
  `unless = cmd"/srv/app/bin/migrate --check"`, the old release answers. The plan therefore shows the
  migration as `*` may run, and the apply asks again after the checkout:

```
web1 (debian 12, arm64)
  ~ gitCheckout /srv/app                            revision 5f5b1019caaa -> 5a6
ed39f9db3 (tag v2)
  * command migrate                                 may run: its `unless` reads 
/srv/app/bin/migrate, in `gitCheckout /srv/app`, which changes first; once, on w
eb1
  > service app                                     restart (gitCheckout /srv/ap
p)

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 1 action. 1 resource may ch
ange.
```

On a host with no release yet, the migration waits for the checkout, and plans as
`(/srv/app/bin/migrate is not installed yet)`.

- **The plan knows only the paths a guard names.** It does not foresee that an earlier `command` or
  `package` changes a guard's answer, or that something changes a database the guard asks. The apply
  may then run a migration that the plan did not show.
- **A host outside the run is not told.** One left out or unreachable does not get the restart that
  the migration calls for.
- A `once` inside another is an error (E0473), and so is a resource declared both inside a block and
  outside it, or in two blocks (E0474, reported by `plan` and `apply`).

### Recovery

A `try` block holds resources whose failure needs an answer, and the blocks around it say what that
answer is. Here a deploy that does not pass its health check puts the previous release back:

```fettle
role app(version: string)
  val link = "/srv/app/current"
  // Where the link points before the deploy: the release to go back to.
  val previous = host.file(link).linkTarget

  try
    val release = symlink link
      target = "/srv/app/releases/$version"
    service "app"
      running = true
      on release -> restart
    waitFor "http://127.0.0.1:8000/health"
      timeout = 10s
  rescue
    match previous
      // The first deploy of all: there is no release to go back to.
      none ->
        service "app"
          running = false
      earlier ->
        val back = symlink link
          target = earlier
        service "app"
          running = true
          on back -> restart
```

The four blocks stand in this order, each written once, `try` with at least one of the others:

| Block | Runs |
|---|---|
| `before` | just ahead of the first resource of `try` that has something to do |
| `try` | its resources, planned and applied like any others |
| `rescue` | after the last resource of `try`, when one of them, or an action on one, has failed |
| `always` | after that, whenever the block began or something in it failed |

Where nothing in `try` has anything to do, none of the other blocks runs. A maintenance mode
therefore needs no guard of its own:

```fettle
before
  command "maintenance on"
    run = cmd"/srv/app/bin/app down"
try
  command "migrate"
    run = cmd"/srv/app/bin/app migrate"
    onlyIf = cmd"/srv/app/bin/app migrate --pending"
always
  command "maintenance off"
    run = cmd"/srv/app/bin/app up"
```

`before`, `rescue` and `always` are steps taken around the resources of `try`, not part of what the
host is declared to be:

- They hold resources of any kind, with an order and triggers of their own, probed when the block
  runs. They may declare again, with other fields, what `try` declares, as the rescue above does.
- A `command` in them needs no guard and no `always = true`, as the block says when it runs.
- `before` may bring what `try` needs, such as the program of a guard. While that program is not on
  the host, the plan shows the resource with `(… is not installed yet)`, and the apply runs `before`
  first and then asks the guard, so the block runs even if the guard finds nothing to do.
- They read values bound before the block, not those bound in `try`. Every value is computed before
  anything is applied, so `host.file(…)` above reads the link as it was before the deploy.
- Their `on` and `after` name only resources of the same block (E0493), and they hold no `reboot`
  and no `try` (E0494). A `try` may stand inside another's `try`; the inner one ends first, and its
  failure is the outer one's too.
- They hold no [`once`](#once-for-the-whole-run) block (E0495), as they run on each host for itself
  and only sometimes, so other hosts could wait for a block that never runs. `try` may hold one: if
  the host that does it fails, that is a failure in the `try` of every host waiting for it, and each
  runs its own `rescue` and `always`.
- A [purge](#directory-with-a-source) of a directory declared in `try` still runs last on the host,
  after `always`. What it removes is safe to remove only once nothing has failed, so a failure holds
  it back even where a `rescue` dealt with it.
  An action in `try` that the directory triggers runs there for what was written, so a health check
  after it sees the change; if the purge then removes something, the action runs once more.

The plan shows each step at its place, `>` for one that will run and `*` for one that may, and counts
them apart from the changes:

```
web1 (debian 12, arm64)
  ~ symlink /srv/app/current                        target /srv/app/releases/v1 
-> /srv/app/releases/v2
  > service app                                     restart (symlink /srv/app/cu
rrent)
  * symlink /srv/app/current                        only if the `try` at deploy.
fettle:6 fails
  * service app                                     only if the `try` at deploy.
fettle:6 fails

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 1 action. 2 steps around a
`try`, 2 only if it fails.
```

The health check has no line here, as the release that runs now passes it; the apply probes it again
after the restart. The steps of a block are named, not probed, since what they find depends on what
`try` did.

**A rescued host has still failed.** Unlike Ansible's `rescue`, fettle's does not clear the failure:
the apply reports it, says what the rescue changed and exits 1, because the host is not as the
program declares it. The next plan shows what `try` still has to do. Where `v2` has no health page, the
apply of the program above ends:

```
web1  changed symlink /srv/app/current
web1  changed service app: restart
web1  failed  waitFor http://127.0.0.1:8000/health
web1  rescue  the `try` at deploy.fettle:6: `waitFor http://127.0.0.1:8000/healt
h` failed
web1  changed symlink /srv/app/current
web1  changed service app: restart
web1  [5/5]  changed 4, failed 1
web1: done in 10 s. 4 changed, 1 failed, 0 unreachable.

failed: web1 waitFor http://127.0.0.1:8000/health (deploy.fettle:12:5): it did n
ot hold within 10s: status 404

rescued: web1 the `try` at deploy.fettle:6: 2 changed
```

What depends on the failed resource is skipped, as after any failure, and the rest of the host goes
on. A failure that stops the host, such as a `waitFor` that never holds, still stops it, but the
`rescue` and `always` of the block run first. Where `before` fails, `try` is skipped, and `rescue` and
`always` run. [`retries`](#waitfor-retries-and-delay) are all spent before a rescue starts.

**`always` is owed until it has run.** Before the block's first step, its `always` is written to the
host's pending record, and it is cleared once it has run without a failure. An apply that is killed,
loses the host or runs past `--host-timeout` leaves it there; the next plan shows it as `pending from
an earlier run` and exits 2, and the next apply runs it, whether or not `try` has anything left to do.
Ctrl-C ends fettle at once, so it too runs no `rescue` and leaves `always` owed. A `rescue` is never
owed: the next apply works on `try` itself.

**A lost connection is no failure of the block.** fettle
[connects again](#what-fettle-tries-again-by-itself) and goes on where it was, in `try` or in a
section, and `rescue` does not run for it. If it cannot connect again, no section can run: the host
has failed and `always` stays owed. A change that ran past its `timeout` is a failure: fettle ends
what is still running of it on the host, over a new connection, before `rescue` starts.

[`--only` and `--skip`](/reference/command-line/#part-of-a-program) choose among the resources of
`try`, and the other blocks follow. A run that leaves out all of them leaves an owed `always` owed,
and its plan says so on a `?` line.

### Failures that are allowed

`mayFail = true` on a resource reports its failure without failing the host:

```fettle
command "warm the cache"
  run = cmd"/srv/app/bin/warm"
  always = true
  mayFail = true
```

The failure is printed in full, headed ``failed, as `mayFail` allows``, and counted as `allowed to
fail`. It leaves the exit status alone, skips nothing that depends on the resource, starts no
`rescue`, and stops nothing, under `--stop-on-failure` too. Actions the resource triggers do not run,
as its change did not happen, and stay pending. A resource that cannot be planned is an error with
`mayFail` or without it. A `directory` hands its `mayFail` to the entries its `source`, `recurse`
and `purge` manage. One thing does wait: after an allowed failure no directory of the host is
[purged](#directory-with-a-source) in that run, as the failed resource may still need what the purge
would remove.

### One apply at a time

Two applies on one host at once would each rewrite its pending record and lose the other's actions,
so an apply holds a lock on the host, `/var/lib/fettle/lock` beside the record (or
`~/.local/state/fettle/lock` for a non-root login), from before its plan reads the record until it
is done with the host, the confirmation included. `plan` takes no lock. A second apply waits for the
lock, saying so once on standard error, with the machine, process and start of the run that holds
it: `fettle: waiting for another fettle apply on web1 (ctl1, pid 4242, since
2026-12-17T10:00:00Z)…`.

It waits ten minutes, or half of `--host-timeout` where that is shorter. Where the lock is still
held then, the host's plan says why in place of its resources, `another fettle apply holds its lock
(ctl1, pid 4242, since 2026-12-17T10:00:00Z), and did not let it go in 10m`; the host is not
applied, and the run goes on with the others.

The lock is `flock`'s, which every supported distribution has (util-linux, or busybox's on
Alpine), held by a process fettle keeps on the host for the run. It ends with that process: an apply
that is killed, or whose connection drops, leaves no lock behind for the next one to wait for.

### When a run fails or is interrupted

Run `fettle apply` again. Every built-in kind is made so that an apply stopped at any point, by
`Ctrl-C`, a lost network, a killed process or a power cut, can be repeated and ends at the declared
state. The next plan probes the host afresh, so it shows only what is still to do.

- **Files** are written beside their place and moved over it whole. `file`, `download`, the
  line-editing kinds, keys, job files and repository files are either as they were or as declared,
  never half written, and an upload cut short is refused before the move.
- **`archive`, `gitCheckout`, `venv`, `nodeModules` and `npmPackage`** record that they are at work.
  One that was cut off is shown as a change by the next plan and finished by the next apply. For a
  `gitCheckout`, finishing resets the tracked files to the commit that was being checked out, so do
  not edit an interrupted checkout before running fettle again.
- **`user`** records that it is making an account, as `useradd` writes the account first and its home
  after. One that was cut off, or that a full disk stopped halfway, is shown by the next plan, and
  the next apply makes the missing home, with the host's own mode and the files of `/etc/skel`. What
  is already in the home stays, so an account you have repaired by hand keeps what you did; it is
  shown once more, until an apply has checked it.
- **Packages** are left to the package manager. Where `dpkg` was interrupted, fettle runs `dpkg
  --configure -a`, has `apt-get` reinstall a package that was only half unpacked, and tries again. The lock file a killed `pacman` leaves is removed, if it was
  fettle's `pacman` and no process holds it.
- **Triggered actions** stay in the pending record until they have run, so a restart that an
  interrupted apply owed is run by the next one.
- **A step still running on the host** when its connection was lost is waited for before the next
  apply starts, as is another apply. If it is still running when that wait ends, and is past its
  resource's `timeout`, it is ended. Scratch files it left are removed.

The plan after an apply that was killed while `useradd` filled a home:

```
web1 (debian 12, arm64)
  ~ user ana                                        finish an interrupted accoun
t

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions.
```

A `command` is only as safe to repeat as what it runs. Give it a guard (`creates`, `unless`,
`onlyIf`); one without a guard is marked `!` in the plan, because it runs every time.

#### What fettle tries again by itself

Some failures pass. fettle tries those again without being asked, within limits, and prints a line for
each. Here the server answered 503 to the first request:

```
web1  changed directory /srv/shop
web1  retry   download /srv/shop/app.tgz: the server answered 503; again in 2s
web1  changed download /srv/shop/app.tgz
web1  [2/2]  changed 2, retried 1
web1: done in 2 s. 2 changed, 0 failed, 0 unreachable.
```

| Failure | Tried again |
|---|---|
| The connection to the host is lost | connected again, for about a minute; the resource is then probed, and changed again only if it is not as declared, up to three times |
| A connection refused, reset or timed out, a name that does not resolve, a status 408, 429, 500, 502, 503 or 504 | after 2, 8 and 30 seconds |
| Another program holds the package manager's or the account files' lock | every 5 to 15 seconds, until half of the resource's `timeout` |
| `dpkg` was interrupted earlier | once, after `dpkg --configure -a` and a reinstall of what was half unpacked |

The end of the apply counts them, and the connections made again as `reconnected`. Every other failure
is reported at once: a 404, a package no repository has, a wrong checksum, a refused login or a changed
host key. A failure that does not pass is reported with the last error and the number of tries.

A `command`, and the scripts of a kind you declare, are never run again by themselves. If the
connection is lost while one runs, fettle connects again and probes: a guard or a probe that now
holds counts as a change, and otherwise the resource fails, saying that how it ended is not known.

A resource's own [`retries`](#waitfor-retries-and-delay) decides alone for the network, server and
lock failures above: `retries = 0` turns them off, and `retries = 5` tries five more times, `delay`
apart. Give it to a `command` that is safe to repeat.

### Parallel hosts

Hosts are planned, and then applied, up to `--parallel n` (32 by default) at once, each on a thread
of its own with its own SSH session, started in the inventory's order. What each prints comes out
whole and in that order, never interleaved, exactly as `--parallel 1` prints it.

## Rollouts, failure limits and timeouts

An inventory's `rollout = Batches(size = 2, maxFailures = 0)` (on a group, a host or a `connect`)
applies the run's hosts a batch at a time: the selected hosts are cut into batches of `size` in the
inventory's order, and a batch starts only once every host of the one before has ended. Planning is
not batched. Where the selected hosts ask for different rollouts, the run takes the smallest batch
and the smallest `maxFailures` among them.

Once more hosts have failed than `maxFailures` (or `apply --max-failures n`) allows, no further host
starts, even within a batch; hosts at work finish, and those left are `not run`. A host not reached,
not planned or timed out counts as failed. The summary counts the hosts not run only when there are
any:

```
web1  [1/2]  changed 0, failed 1
web2  [2/2]  changed 2
db1   not run
web1, web2, db1: done in 6 s. 2 changed, 1 failed, 0 unreachable. 1 host not run
.
```

- `apply --stop-on-failure` stops a host at its first failed resource: everything after it on that
  host is skipped.
- `--host-timeout 30s` (on `plan` and `apply`; units `ms`, `s`, `m`, `h`, `d`) bounds a host's
  planning and, separately, its applying; a host past it is `timed out`, its session closed.
  The end of the apply names the limit and the resource at work, and says so when the host was
  restarting:

  ```
  timed out: web1: it ran longer than --host-timeout, 8s, while applying
    reboot if needed (site.fettle:4:3), waiting for the host to come back
  ```

- Every resource has a `timeout` field (`timeout = 30m`; ten minutes by default) bounding its change
  and each action on it. One that runs longer is `timed out`, and as its session cannot be trusted,
  the rest of that host is skipped.
- A resource's `retries` tries a failed change or action again, `delay` apart; `timeout` bounds
  each try (see [waitFor, retries and delay](#waitfor-retries-and-delay)).

`--max-failures` and `--stop-on-failure` are `apply`'s alone: a plan applies nothing, so `plan`
refuses them (exit status 2).

## Resource kinds

| Kind | Title | Fields | Providers |
|---|---|---|---|
| `file` | path | `content` (string or secret) or `source` ([a file of the project](#files-of-the-project)) (neither: [made empty, content never changed](#a-file-with-no-content)), `owner`, `group`, `mode`, `validate`, `present` | POSIX shell |
| `directory` | path | `owner`, `group`, `mode`, `present`, `source` ([a tree of the project](#files-of-the-project) to copy) with `fileMode`, `purge` (`false`), `recurse` (`false`: `owner`, `group`, `mode` and `fileMode` for [all it holds](#directory-with-recurse)) | POSIX shell |
| `symlink` | path | `target`, `present` | POSIX shell |
| `lineInFile` | path and line | `line` (required), `replaces`, one of `insertAfter`, `insertBefore` and `atStart`, `validate`, `present` | POSIX shell and `awk` |
| `blockInFile` | path and name | `name` (required), `block` (needed unless `present = false`), `comment` (`"#"`), `commentEnd`, one of `insertAfter`, `insertBefore` and `atStart`, `validate`, `present` | POSIX shell and `awk` |
| `replaceInFile` | path and pattern | `pattern` and `replacement` (both required), `onlyAfter`, `onlyBefore`, `validate` | POSIX shell and `cksum` |
| `iniSetting` | path, section and option | `option` (required), `section`, `value`, `separator`, `validate`, `present` | POSIX shell and `cksum` |
| `user` | name | `present`, `uid`, `group`, `groups` (exclusive; one group: [`groupMember`](#groupmember)), `shell`, `home`, `system`, `authorizedKeys` (exclusive), `password` (a crypt hash, string or secret) | shadow utilities or busybox |
| `group` | name | `present`, `gid`, `system` | shadow utilities or busybox |
| `groupMember` | group and user | `user` (required), `present` | shadow utilities or busybox |
| `authorizedKey` | user and key | `key` (required), `options`, `path`, `present` | POSIX shell and `cksum` |
| [`knownHost`](#knownhost) | host (and `user`, `port`) | `key` (one key, a list, or `ssh-keyscan`'s lines; needed unless `present = false`), `port` (`22`), `user` (none: `/etc/ssh/ssh_known_hosts`), `present` | POSIX shell and `cksum` |
| `command` | name | `run` (required), `creates`, `removes`, `unless`, `onlyIf`, `always`, `okStatus` (`[0]`), `failIfOutputHas`, `dir`, `environment`, `user`; action `run` | POSIX shell |
| [`download`](#download) | path | `url` (required), `sha256` or `sha256From` (one of them), `owner`, `group`, `mode` | `curl` or `wget` |
| `archive` | path (the kept archive) | `url` or `source`, `sha256`, `into` (both required), `creates`, `owner`, `group`, `stripComponents` (`0`) | `tar` with `gzip`, `xzcat` or `bzip2`, or `unzip`; `curl` or `wget` for a `url` |
| `package` | name | `present`, `version` (exact or `latest`), `refresh` (index age, `1h`), [`hold`](#a-held-package) | apt (Debian, Ubuntu), dnf (RHEL family, Fedora), apk (Alpine), zypper (openSUSE, SLES), [pacman](#packages-on-arch-linux) (Arch Linux), [pkg](#packages-on-freebsd) (FreeBSD) |
| [`debconf`](#debconf) | the question (`tzdata/Areas`) | `type`, `value` (string or secret; both required), `package` (the question's part before `/`) | `debconf-set-selections` (Debian, Ubuntu) |
| `upgrade` | mode: `safe` or `full` | `refresh` (index age, `1h`); `timeout` is `1h` | as for `package` |
| `reboot` | `if needed` or `on change` | none of its own; `timeout` is `10m`, `delay` `5s`; action `restart` | `systemctl reboot`, `openrc-shutdown`, else `reboot` |
| `service` | name (and `user`) | `running`, `enabled`, `masked` (systemd), `user` (the user's own systemd manager); actions `start`, `stop`, `restart`, `reload` | systemd, OpenRC |
| `aptRepository` | name | `uris`, `suites`, `components`, `architectures`, `key` (URL), `keySha256`, `present` | apt (a deb822 `.sources` file and its key) |
| `rpmRepository` | id | `description` (the id), `baseurl`, `metalink` or `mirrorlist` (one needed), `enabled` (`true`), `gpgcheck` (`true`), `repoGpgcheck` (`false`), `key` (URL), `keySha256`, `present` | dnf (a `.repo` file in `/etc/yum.repos.d` and its key, imported with `rpm --import`) |
| `cron` | name | `schedule`, `command` (both needed unless `present = false`), `user` (`root`), `environment` (`{string: string}`), `present` | a file in `/etc/cron.d` (Vixie cron, cronie), or the user's crontab (BusyBox crond) |
| `gitCheckout` | path | `repo` (required); one of `revision` (a full commit SHA-1), `branch` or `tag`; `update` (`true`), `owner`, `group`, `depth`, `present` | `git` |
| `venv` | path | `packages` (names for pip), `requirements` (a file on the host), `python` (`python3`), `owner`, `group`, `present` | Python 3.8 or later with `venv`, and `pip` |
| `nodeModules` | the project's directory | `dev` (`true`), `owner`, `present` | `npm ci` |
| `npmPackage` | name | `version` (exact or `latest`), `present` | `npm install --global` |
| `waitFor` | `port <n>`, an `http://` or `https://` URL, or an absolute path | `address` (a port's host, `127.0.0.1`), `status` (a URL's, one or a list; any 2xx), `contains`, `insecure` (`false`; an `https://` URL's certificate unverified); `timeout` is `5m`, `delay` `1s` | `bash`, `/proc/net/tcp` or `nc` for a port; `curl` or `wget` for a URL |
| `sysctl` | key (`net.ipv4.ip_forward`) | `value` (needed unless `present = false`), `present` | `/proc/sys` and a drop-in in `/etc/sysctl.d` |
| `hostname` | the host name | none | `hostnamectl` (systemd), else `/etc/hostname` and `hostname` |
| `timezone` | the zone (`UTC`, `Europe/Paris`) | none | `timedatectl` (systemd), else the link `/etc/localtime`; zone data from `tzdata` |
| `mount` | the mount point | `src`, `fstype` (both needed unless `present = false`), `options` (`defaults`), `dump` (`0`), `passno` (`0`), `mounted` (`true`), `present` | `/etc/fstab`, `mount`, `umount` |
| `locale` | the locale (`en_CA.UTF-8`) | `default` (`false`; `true` makes it `LANG`), `present` | `/etc/locale.gen` and `locale-gen` (Debian, Ubuntu), a langpack (RHEL family), nothing (Alpine) |
| `kernelModule` | the module's name (`br_netfilter`) | `params` (a map of its options), `persistent` (`true`; loaded at every boot), `present` | `modprobe`; `/etc/modules-load.d` and `/etc/modprobe.d` |
| `selinux` | the mode: `enforcing`, `permissive` or `disabled` | `policy` (`SELINUXTYPE`, left as it is unless given) | `/etc/selinux/config` and `setenforce` (RHEL family, Fedora) |
| `seboolean` | the boolean (`httpd_can_network_connect`) | `value` (`true`), `persistent` (`true`; kept for every boot) | `getsebool` and `setsebool` |
| `sefcontext` | the expression of the paths (`/srv/web(/.*)?`) | `type` (needed unless `present = false`), `restore` (the path labelled again; the expression's root unless given), `present` | `semanage fcontext` and `restorecon` |

Every kind also takes `timeout` (`10m`), `retries` (`0`) and `delay` (`5s`); see
[waitFor, retries and delay](#waitfor-retries-and-delay); `unless` and `onlyIf`; see
[guards on every resource](#guards-on-every-resource); and `mayFail` (`false`); see
[failures that are allowed](#failures-that-are-allowed).

### Files of the project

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

An absolute path is taken as it is. In a [package](packages.md#what-a-package-may-do), a relative
path names a file of the package, and what counts is where `source` is written: a package's role
given a path by your program looks for it in the package. To take a relative path as a parameter,
declare the parameter a `string`; a `path` is absolute.

`fettle check` reports a relative `source` that is not there ([E0211](errors.md#e0211)), and the
plan a computed one ([E0318](errors.md#e0318)) or an absolute one. Every other path of a resource,
such as its title, `creates` or `into`, is on the host and begins with `/`.

### Guards on every resource

Every resource, of a built-in kind or [one you declare](/reference/custom-kinds/), takes the
`command` kind's two guards:

| Guard | The resource is left alone when |
|---|---|
| `unless = cmd(…)` | that command succeeds |
| `onlyIf = cmd(…)` | that command fails |

```fettle
role app()
  file "/etc/app/local.conf"
    content = "workers = 4\n"
    unless = cmd("test", "-e", "/etc/app/managed-by-hand")

  service "app-worker"
    running = true
    onlyIf = cmd("systemctl", "cat", "app-worker.service")
```

The guards run in the host's plan probe, after the resource's own probe, so they cost no round
trip. They see the host before the apply, as [`host.file`](/reference/facts/#files) does. A
resource they leave alone is as declared: the plan does not show it, nothing changes it, no
trigger's action runs on it, and it stays so for the whole apply, even once a resource before it
has changed the host.

A guard whose program is not on the host yet (status 126 or 127), while a `package`, `command` or
`archive` before it is still to apply, plans the resource as a change with `(ufw is not installed
yet)`. At its turn in the apply its guards run again first: left alone, it is skipped with its
actions; let be, it is probed and applied as any other; still unable to run, it fails with the
guard's error. With nothing before it that may install the program, the resource cannot be planned
(`x`), naming the guard. Any other status is the guard's answer.

Use a guard to skip a resource by a command's result. To compute a value from the host, such as
what to write or whether to declare a resource at all, read it with
[`host.file`](/reference/facts/#files) instead.

A host's packages are probed in one command, and those next to each other install in one
transaction; the package index is refreshed at most once a run. Packages come after every
`aptRepository` and `rpmRepository`, and a changed apt repository refreshes the index itself.

A package the host's repositories do not hold cannot be planned: `package "epel-release"` on a
Fedora host is `x`, with ``there is no package `epel-release` in the host's repositories``. So is
`version = "latest"` of such a package, an exact `version` they do not hold (``there is no version
`2.6.0` of package `caddy` ...``; dnf, zypper and pacman take a version without its release), and an apt virtual
package, which no version installs. The exception is a package something earlier in the order may
still add: an `aptRepository` or `rpmRepository`, another `package` (installing `epel-release`
adds EPEL), a `command`, or a `file`, `download`, `lineInFile` or `blockInFile` under `/etc/apt/`,
`/etc/yum.repos.d/`, `/etc/apk/repositories`, `/etc/zypp/repos.d/` or the other files a manager reads
its repositories from. While one of those is still to apply, the package
plans as `install (not in the repositories yet)`; the apply installs it in its own transaction
after them and probes it again first, and a package still missing then fails with the same
reason.

On apt, apk and zypper the probe reads the local index, so its answer holds only for a fresh one. When the
index is older than `refresh` and the install refreshes it first, a package it lacks plans as
`install (not in the index yet; it is refreshed first)`, and the package manager has the last
word. Once a resource that may add a repository has changed in the run, the index is refreshed
again before such a package installs.

On dnf, zypper and pacman a name another package provides is that package. `package "dnf-automatic"` on Fedora 41 or
later is installed once `dnf5-plugin-automatic`, which provides it, is, and is in sync from then on;
the plan shows the providing package's version. `present = false` on such a name removes the
package that provides it, and the plan says which: ``remove 5.2.1-1.fc41 (`dnf-automatic` is
provided by `dnf5-plugin-automatic`, which is removed)``. An exact `version` of a provided name is
compared with the providing package's version once it is installed; dnf installs `name-version`
only for a real package name.

When another process holds the package manager's lock, as unattended-upgrades does for minutes
on a freshly booted Ubuntu, each install, removal and index refresh waits for it for half the
resource's `timeout`: five minutes by default, 15 minutes with `timeout = 30m`. A lock still held
then fails the resource with the manager's own message. apt waits through
`-o DPkg::Lock::Timeout` (apt 1.9.11 and later: Debian 11, Ubuntu 20.04), apk through `--wait`,
zypper through `ZYPP_LOCK_TIMEOUT`, pkg through `LOCK_RETRIES`, and dnf waits for its own lock. pacman
has no such option, so fettle waits until `/var/lib/pacman/db.lck` is gone before it runs pacman; one
left behind by a pacman that was killed fails with pacman's message, which says how to remove it. An `upgrade` waits for half its own `timeout`, 30 minutes by
default. `--host-timeout` bounds the whole host, the wait included.

zypper installs no recommended package, as apt does not, and accepts the licences of the packages the
program declares. Of its informational exit statuses, 102 (a reboot is suggested) and 103 (zypper
itself was updated) are successes, and so is 106, which the apply reports: a repository that could not
be refreshed was left out. 107, a package installed whose own script failed, fails the resource.

### Packages on Arch Linux

Arch Linux supports a host upgraded as a whole. A package installed from an index newer than the rest
of the host may be built against libraries the host does not have, so on pacman the index is refreshed
only by an [`upgrade "full"`](#upgrade), in the one command that then upgrades everything (`pacman
-Syu`). A `package` installs from the index as it stands:

```fettle
upgrade "full"

package "nginx"
package "certbot"
```

| Written | On pacman |
|---|---|
| `package "nginx"` | installed from the host's index, however old |
| `version = "1.28.0-1"` | planned only while the index holds that version, as a repository holds one of each package |
| `version = "latest"` | the newest version in the index; the program must declare an `upgrade "full"`, which keeps the index |
| `refresh` on a `package` | refused: write it on the `upgrade` |
| the name of a group (`xfce4`) | refused: declare the packages of it you want |
| `present = false` | `pacman -R`, which refuses to remove a package another one needs |

A host whose index was never fetched, as a new image's, cannot plan a package until an `upgrade "full"`
comes before it. With one there, the package plans as `install (not in the repositories yet)` and
installs after it.

### Packages on FreeBSD

`package` and `upgrade "full"` run FreeBSD's `pkg`, which refreshes its own catalogue, so `refresh` has
nothing to do. A version is written whole, with the port's revision and epoch (`1.28.0_1,3`), and a
repository holds one version of a package. A host that has never used `pkg` gets it with its first
package.

**This has not been run on a FreeBSD host.** It follows pkg's manual pages and source and is tested
against programs that print what they document. An apply also needs the program `flock`, which FreeBSD's
base system lacks and the port `sysutils/flock` has, and there is no provider for FreeBSD's services.

### A held package

`hold = true` installs the package as declared and keeps it at that version: an
[`upgrade`](#upgrade) and the manager's own upgrade leave it alone. `hold = false` releases a
hold; without `hold`, a hold made by hand is left as it is.

```fettle
package "postgresql-16"
  version = "16.6-1.pgdg120+1"
  hold = true
```

| Manager | Held with | Released with |
|---|---|---|
| apt | `apt-mark hold` | `apt-mark unhold` |
| dnf | `dnf versionlock add` | `dnf versionlock delete` |
| apk | the name pinned to its version in `/etc/apk/world` (`nginx=1.26.2-r0`) | `apk add` of the bare name |
| zypper | `zypper addlock` | `zypper removelock` |
| pacman | an `IgnorePkg` line in `/etc/pacman.conf` | the name taken out of its `IgnorePkg` lines |
| pkg | `pkg lock` | `pkg unlock` |

The probe reads the hold with the package (dpkg's selection, apk's world, and on dnf `dnf
versionlock list`, which it runs only when a package of the host sets `hold`), and a hold to make
or release is a change of its own, or part of the install:

```
web1 (debian 12, arm64)
  ~ package nginx                                   hold
  + package redis-server                            install 5:7.0.15-1~deb12u10,
 hold
```

A hold is laid after the transaction that installs the package and released before the one that
changes it. When the program changes the version of a package held on the host, the change goes
through: apt with `--allow-change-held-packages`, dnf, zypper and pkg by lifting the lock for the
transaction and laying it again after it. An `upgrade` comes after the packages held from it, so the hold is in
place first.

On zypper and pacman a pattern may hold a package (`IgnorePkg = linux*`). It counts as held; `hold =
false` on it cannot be planned, as the pattern may hold other packages, and the message names it.

pacman and dnf keep the hold of a package they remove, so it holds again once the package is
reinstalled. `hold = false` beside `present = false` releases it first. zypper and pkg refuse to remove
a held package, so there the hold always goes with it.

dnf4 (the RHEL family) has `versionlock` only from the package `python3-dnf-plugin-versionlock`;
dnf5 (Fedora 41 and later) has it itself. Where the command is missing, a hold cannot be planned,
and the message names the package to declare. Declared in the program, it installs first:

```fettle
package "python3-dnf-plugin-versionlock"
package "nginx"
  hold = true
```

`hold = true` beside `present = false` is `E0400` (there is nothing to hold; `hold = false` is
allowed and releases the hold before the removal), and beside `version = "latest"` `E0406`.

### debconf

`debconf` answers a question a Debian or Ubuntu package asks, as an installer would, so the package
installs without asking it. Its title is the question:

```fettle
debconf "tzdata/Areas"
  type = "select"
  value = "Etc"

package "tzdata"
```

The question belongs to the package named by its part before `/`, here `tzdata`; `package` names
another when it differs (`shared/accepted-oracle-license-v1-1` is asked by `oracle-java8-installer`). An
answer comes before the `package` it belongs to, wherever it is declared.

`type` is one of `boolean`, `error`, `multiselect`, `note`, `password`, `select`, `string`, `text`
and `title` (`E0407`); a `boolean` answer is `"true"` or `"false"`, and no answer holds a line end
(`E0409`). A title that is not `<owner>/<name>` is `E0408`.

The probe reads debconf's database, `/var/cache/debconf/config.dat` (and `passwords.dat` for a
`password` question), and the apply gives the line `<package> <question> <type> <value>` to
`debconf-set-selections` on its standard input, so the answer is never on a command line:

```
web1 (debian 12, arm64)
  + debconf tzdata/Areas                            set select "Etc"
  + package tzdata                                  install 2026f-0+deb12u1
  ~ debconf mysql-server/root_password              value: (secret) -> (secret)
```

A `secret` value, and any answer to a `password` question, is shown as `(secret)` in the plan and
the report, and the step's output is withheld. On a host other than Debian or Ubuntu a `debconf`
cannot be planned, the message naming the host's distribution. It has no `present`: debconf drops a
package's answers when the package is purged.

### service

`running` and `enabled` are the unit's state on systemd, and on OpenRC its state and its place in
the `default` runlevel. A field left out is left as the host has it.

**Unit files and drop-ins are files.** fettle runs `systemctl daemon-reload` itself: once a
`file`, `directory`, `symlink`, `download`, `lineInFile`, `blockInFile` or `replaceInFile` changes
anything under `/etc/systemd/system`, `/run/systemd/system` or the `lib` unit directories, the
next `service` reloads systemd before it starts, stops or restarts anything, and one reload
serves every unit file written before it. The plan shows it on that service
(`~ service app daemon-reload`). A changed `[Service]` section takes effect at the next start, so
the drop-in triggers a restart:

```fettle
directory "/etc/systemd/system/app.service.d"

val limits = file "/etc/systemd/system/app.service.d/limits.conf"
  content = "[Service]\nLimitNOFILE=65536\n"

service "app"
  running = true
  enabled = true
  on limits -> restart
```

A unit file that no `service` follows is read at systemd's next reload or boot; a `service` of the
unit, even with no fields (a timer's, say), reloads it.

**`masked = true`** masks the unit and stops it (`systemctl mask --now`), so nothing starts it,
not a dependency and not a package's scripts; it plans as `~ service cups stop, mask`. With
`masked = true`, `running = true` or `enabled = true` is error `E0410`; `enabled = false` beside it
also removes the unit's links. A unit masked on the host and declared running or enabled cannot be
planned unless the service says `masked = false`, which unmasks it first:

```fettle
service "cups"
  masked = true

service "chrony"
  masked = false
  running = true
  enabled = true
```

Some Debian and Ubuntu packages, Caddy's among them, mask their unit when they are removed without
being purged, and unmask it when they are installed again. fettle tells such a mask from an
administrator's by the record the package leaves, so a `package` declared before its `service` puts
both back in one apply, with no `masked = false`. The service plans as
`~ service caddy start, enable (masked until its package is installed)`.

The mask is a link to `/dev/null` at `/etc/systemd/system/<unit>`, so systemctl refuses to mask
a unit whose own file is there; mask a vendor's unit, and remove one of your own with
`present = false`. OpenRC has no masking: `masked = true` on an OpenRC host cannot be planned,
and `masked = false` holds there as written.

**A user's own services.** `user = "ana"` manages the unit in ana's systemd manager
(`systemctl --user`, as Ansible's `scope: user`), its files under `/etc/systemd/user` or ana's
`~/.config/systemd/user`, which reload ana's manager as unit files reload the system's. A user's
manager runs only while the user is logged in or lingers, so fettle makes the user linger
(`loginctl enable-linger ana`) and starts the manager; lingering is never turned off. The user
is part of the resource's name, so one unit is declared for the system and for several users:

```fettle
user "ana"

service "syncthing"
  user = "ana"
  running = true
  enabled = true
```

```
 + user ana
 ~ service syncthing "ana" linger, start, enable (user not created yet)
```

Until the manager runs, the unit's state cannot be read, so the plan sets every declared field and
says why. A user's service needs systemd's PAM module, `libpam-systemd` on Debian and Ubuntu
(server installs have it; minimal container images may not), and cannot be planned on OpenRC.

### aptRepository and rpmRepository

A vendor's repository is an `aptRepository` on Debian and Ubuntu and an `rpmRepository` on the
RHEL family and Fedora. Each names its signing key by URL and pins it by SHA-256. fettle
fetches an `https://` or `http://` key itself, on the machine it runs on, refuses it unless it
matches the pin, and sends it to the host, so the host needs neither `curl` nor `wget`; nothing
is written when the key does not match. A repository of
the other family cannot be planned, and the error names the host's manager, so a program for
both declares each under a test of `host.distro`:

```fettle
if host.distro is Rhel(_)
  rpmRepository "docker-ce"
    description = "Docker CE Stable"
    baseurl =
      "https://download.docker.com/linux/rhel/$$releasever/$$basearch/stable"
    key = "https://download.docker.com/linux/rhel/gpg"
    keySha256 =
      "e6c650e0700b1bf4868b693b30761b926844befc8a0acb7ac0dd9b1faf1b7423"
  package "docker-ce"
```

On a Rocky host the plan shows `+ rpmRepository docker-ce` with its URL as dnf reads it,
`https://download.docker.com/linux/rhel/$releasever/$basearch/stable`, and `+ package docker-ce`
as `install (not in the repositories yet)`; on a Debian host neither is declared.

An `rpmRepository`'s title is the repository id: its file is `/etc/yum.repos.d/<id>.repo`, its
section `[<id>]`.

| Field | Default | In the `.repo` file |
|---|---|---|
| `description` | the id | `name=`, one line |
| `baseurl` | | `baseurl=`, one URL |
| `metalink` | | `metalink=` |
| `mirrorlist` | | `mirrorlist=` |
| `enabled` | `true` | `enabled=1` or `0` |
| `gpgcheck` | `true` | `gpgcheck=1` or `0`: packages are signed |
| `repoGpgcheck` | `false` | `repo_gpgcheck=1` or `0`: the metadata is signed |
| `key`, `keySha256` | | `gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-<id>` |
| `present` | `true` | `false` removes the file and the key file |

One of `baseurl`, `metalink` and `mirrorlist` is needed, and not both `metalink` and
`mirrorlist`; each is an `https://`, `http://`, `ftp://` or `file:///` URL. The file is written
whole, so a line edited by hand shows in the plan as a diff and is put back.

**dnf's variables are written with `$$`.** `$releasever`, `$basearch` and the others are dnf's,
expanded on each host; in a fettle string `$name` is fettle's, and `$$` is a literal `$`. So
`$$releasever` reaches the file as `$releasever`. Written alone, `$releasever` is `E0201` at
`fettle check`:

```
error[E0201]: there is no value `releasever`
 --> main.fettle:3:45
  |
3 |     baseurl = "https://repo.example.com/el/$releasever/$$basearch"
  |                                             ^^^^^^^^^^ unknown name
  |
help: dnf's variable is written `$$releasever`, leaving `$releasever` to dnf
```

**The key.** It is kept as `/etc/pki/rpm-gpg/RPM-GPG-KEY-<id>` and imported with `rpm --import`
whenever the repository is written, so dnf trusts it before it first reads the repository, and
the plan says when it changes, with the first 12 digits of each hash (`key <old> -> <new>`). It
must be ASCII-armored (`-----BEGIN PGP PUBLIC KEY BLOCK-----`), as rpm imports no other kind.

**Where the key comes from.** For both kinds, a key at an `https://` or `http://` URL is
fetched by fettle, following redirects, within 30 seconds to connect and 60 in all; the host is
never told the URL. A failed fetch, a key that is not the pin, and (for rpm) a key that is not
armored each fail the repository before anything is written. Each message names the URL: `the
key at <url> cannot be fetched:` and why (the server's status, a timeout, a refused
connection), or `the key at <url> has SHA-256 <actual>, not the pinned <expected>`.

A `file:///` URL names a file on the host, as a `file:///` repository does to apt and dnf; the
host copies it and checks the pin itself. That serves a host that reaches no vendor: put the key
there with a `file` first.

A repository that checks no signatures (`gpgcheck = false`, `repoGpgcheck` off) needs no key;
one that checks either needs one.

**No refresh.** dnf reads a new repository's metadata, and a changed one's, the next time it
runs, so nothing is refreshed: a package only the repository holds plans as `install (not in the
repositories yet)` and installs in the same apply.

**Removing.** `present = false` removes the `.repo` file and the key file. The key stays in rpm's
database, since another repository or an installed package may be checked against it; remove it
with a `command` running `rpm -e gpg-pubkey-<keyid>` when nothing needs it. Module streams
(`dnf module`) are not managed.

### upgrade

`upgrade` upgrades every installed package that has a newer version, in one transaction. Its title
is the mode:

```fettle
upgrade "safe"
```

| Manager | `safe`: nothing is removed | `full`: what the upgrade needs may be installed, replaced or removed |
|---|---|---|
| apt | `apt-get upgrade` | `apt-get dist-upgrade` |
| dnf | `dnf upgrade` without obsoletes | `dnf upgrade` with obsoletes and `--allowerasing` |
| apk | `apk upgrade` | `apk upgrade --available` |
| zypper | `zypper update --no-allow-name-change` | `zypper dist-upgrade` |
| pacman | cannot be planned | `pacman -Syu` |
| pkg | cannot be planned | `pkg upgrade` |

pacman and pkg have no upgrade that promises to remove nothing, so on Arch Linux and FreeBSD write
`full`. openSUSE Tumbleweed is upgraded with `full` too; a `dist-upgrade` may remove an installed
package that no repository holds, and the plan lists it. A `safe` upgrade whose simulation removes a
package cannot be planned.

apt's `safe` installs no new package either, and keeps back an upgrade that needs one; dnf, apk and
zypper may install a new dependency in either mode. apt runs with `DEBIAN_FRONTEND=noninteractive` and
keeps a configuration file the administrator changed (`--force-confdef --force-confold`). Like a
package, it waits for the manager's lock, here for half its `timeout`, which is an hour by default:
30 minutes. Any other title is `E0295` at `fettle check`.

The probe asks the manager to simulate the upgrade (`apt-get -s`, `dnf check-update`, `apk upgrade
--simulate`, `zypper --dry-run`, `pacman -Sup`, `pkg upgrade -n`), and the plan lists every package it would touch under the resource:

```
web1 (debian 12, amd64)
  ~ upgrade full                                    2 to upgrade, 1 to install
      ~ libssl3 3.0.14-1~deb12u2 -> 3.0.15-1~deb12u1
      ~ openssl 3.0.14-1~deb12u2 -> 3.0.15-1~deb12u1
      + linux-image-6.1.0-28-amd64 6.1.119-1
```

Nothing to upgrade is no change. The package index is shared with `package`: it is refreshed at
most once a run, by whichever of them comes first, when it is older than the resource's `refresh`
(one hour unless set); the plan says `the index (older than 1h) is refreshed first`, and with
nothing pending on a stale index it plans `refresh the index (older than 1h) for newer versions`.
dnf and pkg keep their own metadata and are never refreshed. zypper simulates a `full` upgrade for root
only, so it is planned with `become`. On a host whose index a daily job refreshes
(unattended-upgrades), `refresh = 1d` keeps the plan quiet.

An `upgrade` comes after every `aptRepository`; next to `package` resources it goes where the
program declares it (`after` orders it otherwise). Declared before them, the packages install the
newest versions on an upgraded host; after them, it upgrades what they installed too. It may take
an hour unless its `timeout` says otherwise, since a package manager cut off midway leaves its work
half done.

An `upgrade` never reboots the host; a [`reboot`](#reboot) after it does, when the host needs one.
Without it, the apply's ending says that a reboot is needed, whether or not the upgrade had
anything to do:

```
note: web1 upgrade safe: a reboot is required (/var/run/reboot-required,
  for libc6, linux-image-6.1.0-28-amd64)
```

(printed as one line). Debian and Ubuntu say so in `/var/run/reboot-required`; the RHEL family
through `needs-restarting -r` when it is installed (dnf-utils); openSUSE and SLES through `zypper
needs-rebooting`. On Alpine and Arch Linux, a running kernel whose modules are gone from
`/lib/modules` has been upgraded; on FreeBSD, one that is not what `freebsd-version -k` prints.

### reboot

`reboot` restarts the host, waits for it to come back, connects again and goes on with the rest of
the program. Its title says when:

| Title | The host is restarted |
|---|---|
| `if needed` | when the system asks for it, by the signs an [upgrade](#upgrade) reports |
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
passphrases it already has. The host is back once it runs another boot than before (the kernel's
boot id), since a host that answers may be one still going down. Where systemd runs the host, its
services have until the same `timeout` to finish starting. The host's facts are then gathered again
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

To wait for what the host serves as well, put a [`waitFor`](#waitfor-retries-and-delay) after the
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
[rollout](#rollouts-failure-limits-and-timeouts):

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
- a container whose first process is not an init, which only its manager can restart. One with an
  init comes back if its manager is set to start it again;
- for `if needed`, a RHEL family host without `needs-restarting`. Declare `package "dnf-utils"`
  before the `reboot` (`dnf5-plugins` on Fedora 41 and later).

`fettle check` refuses any other title (E0540), `retries` (E0541), since the wait already tries
until its `timeout`, and an `on change` with no `on` (E0542).

### command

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
([what a change brings along](#what-a-change-brings-along)).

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

#### Where, with what, and as whom a command runs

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

### waitFor, retries and delay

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

Any resource can be tried again when its change fails, with `retries` and `delay`:

```fettle
command "migrate"
  run = cmd"/srv/app/bin/migrate"
  unless = cmd"/srv/app/bin/migrate --check"
  retries = 3
  delay = 10s
```

After a failed try and its `delay` (five seconds unless set), the resource is probed again. If the
probe finds it as declared, it counts as changed. If it still differs, it is tried again, up to
`retries` more times (`0` by default). The actions a trigger runs are retried the same way, and
resources applied together, such as packages in one transaction, are retried together with the
largest `retries` and `delay` among them. `timeout` bounds each try, and a try that runs past it is
not tried again. The plan does not mention retries. The apply prints each failed try, and a
resource that fails every time reports the last try's error:

```
web1  retry   command migrate: try 1 of 4 failed (a command failed, exited with
status 1); again in 10s
web1  changed command migrate
```

`retries` is 0 or more (E0298). fettle has no `until`: a command whose success is another
program's answer runs that program as its last step (`run = sh"migrate && check"`), or reads its
own output with `failIfOutputHas`; waiting for a condition is a `waitFor` after the command.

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

### download

A `download` is one file fetched from `url` (`https`, `http`, `ftp` or `file`) to its path, and
checked against a SHA-256 before it takes the path's place:

```fettle
download "/usr/local/bin/caddy"
  url = "https://example.com/caddy-2.8.4-linux-amd64"
  sha256 = "…"
  mode = 0o755
```

The host fetches it with `curl` or `wget` into a temporary file beside its path, hashes it, sets its
`owner`, `group` and `mode` (0644 when not declared), and only then moves it over the path, so a
file whose hash does not match leaves the path as it was. A file already there with the declared
hash is not fetched again. `sha256` is 64 hexadecimal digits in either case; anything else written
out is `E0275` at `fettle check`.

A release that publishes its checksums can be checked against them instead, with `sha256From`
naming the checksum file:

```fettle
role nodejs(version: string)
  download "/srv/dl/node-v$version-linux-x64.tar.xz"
    url = "https://nodejs.org/dist/v$version/node-v$version-linux-x64.tar.xz"
    sha256From = "https://nodejs.org/dist/v$version/SHASUMS256.txt"
```

fettle fetches the checksum file on the machine it runs on and reads the line for the download's
file name, the last segment of `url`'s path: `<hash>  <name>` or `<hash> *<name>`, as `sha256sum`
and `shasum` write them, the name matched by its last segment (`./dist/app.tar.gz` lists
`app.tar.gz`); a file holding only one hash is that hash. The host then checks the download against
it as against `sha256`, and the plan shows its first twelve digits and where it came from, `+
download /srv/dl/node-v22.12.0-linux-x64.tar.xz from https://…/node-v22.12.0-linux-x64.tar.xz
(sha256 9c4a8fd8a5f2 from https://…/SHASUMS256.txt)`.

A checksum file that cannot be fetched, has no line for the name, or lists the name with two
different hashes (`linux/amd64/app` and `linux/arm64/app`) stops the host's plan, naming the file:
a download is never fetched unchecked. Each checksum file is fetched once a run, and every host
reads the same copy. It is fetched at every plan, since a new release changes its line.

`sha256From` is an `https://` URL (`E0443` otherwise): it trusts the checksum site's TLS
certificate, and whoever can publish there, to say what the file must be. A `sha256` written in the
program pins the file itself and is the stronger form; `sha256From` suits a version that moves with
a variable. A download declares one of the two: neither is `E0245`, both `E0442`.

### archive

An `archive` is titled by where the archive is kept on the host; its format is that path's suffix
(`.tar.gz`/`.tgz`, `.tar.xz`/`.txz`, `.tar.bz2`/`.tbz2`/`.tbz`, `.tar`, `.zip`):

```fettle
archive "/srv/dl/app-1.2.tar.gz"
  url = "https://example.com/app-1.2.tar.gz"
  sha256 = "…"
  into = "/opt/app"
  creates = "/opt/app/bin/app"
  owner = "app"
  group = "app"
  stripComponents = 1
```

The archive is fetched (or, with `source = "files/app-1.2.tar.gz"` in place of `url`, uploaded from
[the project](#files-of-the-project)) beside its path, checked
against `sha256` before anything is unpacked, unpacked into `into` (made if missing), and only then
kept at its path, which is how a second apply knows there is nothing to do. `sha256` is 64
hexadecimal digits in either case, as for a `download`; anything else written out is `E0275` at
`fettle check`. When `into` is empty or `creates` is missing it is unpacked again from the kept
archive, without fetching; a new `sha256` unpacks over the tree, and files the old archive left
stay. A host without the tool a format needs plans the archive with `(unzip is not installed yet)`,
and the apply stops naming the package.

`stripComponents` drops that many leading path components from every entry, as tar's
`--strip-components` does, for zip archives too: above, `app-1.2/bin/app` lands at
`/opt/app/bin/app`. `owner` and `group` are given to everything the archive unpacks, never to `into`
itself (a `directory` declares its owner) or to other files in it, and the archive comes after the
`user` and `group` they name. Either field, or a strip, unpacks through a scratch directory beside
`into`, so an account the host lacks, or a strip deeper than the archive, fails before `into` is
touched. Changing `owner`, `group` or `stripComponents` unpacks the kept archive again without
fetching it; a strip other than 0 is recorded in a file beside the kept archive, `<path>.unpacked`.

### gitCheckout

A `gitCheckout` is a git working tree at one commit, pinned or followed:

```fettle
package "git"

gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  revision = "9fceb02d0ae598e95dc970b74767f19372d61af8"
  owner = "app"
  depth = 1
```

`revision` is the commit's full 40-digit SHA-1, so every run checks out the same tree; anything
else is `E0265` at `fettle check`. To follow a branch, write `branch` instead; a tag, `tag`.
Exactly one of the three is set (`E0245` for none, `E0440` for two), and a name git would not take
is `E0441`:

```fettle
val app = gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

service "app"
  on app -> restart
```

The plan reads the branch or tag on the host, with `git ls-remote` run as the account git runs as,
so the host's network and deploy key answer it, and shows the commit it names (an annotated tag
peeled to its commit):

```text
 ~ gitCheckout /srv/app revision 9fceb02d0ae5 -> 4f2a8c1e7b3d (branch main)
 > service app restart (gitCheckout /srv/app)
```

The apply checks out that commit, never a newer one pushed after the plan read it; the next run
moves to that. A move is a change, so the checkout's triggers fire, and with the branch where it
was a second plan shows no change. A branch or tag the repository does not hold (one deleted
upstream), or a repository that cannot be read, cannot be planned, and the checkout stays as it
is. `update = false`, Ansible's `update: no`, makes a missing checkout and then leaves it at its
commit: the repository is not read again, and the checkout's files are its own; only `owner` and
`group` are still kept.

The plan shows a move as `revision <old> -> <new>`, followed by `(branch main)` or `(tag v1.4)` for
one followed.

A new checkout is fetched beside its path and moved there once checked out; an empty directory at
the path is used where it stands. The commit is checked out detached, recorded as
`refs/fettle/revision`, and fetched by its SHA-1, `depth` commits deep when declared (1 or more,
`E0266`); a server that will not give a commit by its SHA-1 is fetched from whole. A changed `repo`
sets `origin`'s URL.

fettle never discards work in a checkout: changed tracked files, or commits on HEAD that no
remote-tracking ref, tag or fettle's record holds, cannot be planned; untracked files stay.
`present = false` removes a checkout only when it holds no changed or untracked file, no commit of
its own on any branch and no stash. A path holding anything else — files, a file, a symlink —
cannot be planned.

With `owner` (and a root login), git runs as the owner, and `group` is given to the whole tree
after every change. A host without `git` cannot be planned unless a package still to apply comes
before the checkout; a checkout comes after a `package "git"` by itself, and after the directory of
its path or above it.

On a new host the owner is often made by the same run. The checkout comes after its `user`, and the
plan shows the commit as `?` and adds `(user not created yet)`, since the branch or tag is read as
that user; the apply reads it once the user is there.

An owner the host does not have, with nothing before the checkout still to apply that may make it (a
`user` of that name, another package than `git`, a `command`), cannot be planned.

When the checkout is at the new user's own home (`home = "/srv/app"`), that
home is made empty, without the files of `/etc/skel`, because fettle never checks out over files. A
home made earlier keeps its files, and the checkout is refused.

git never prompts, and fettle forwards no agent: a private repository is read with the owner's own
SSH key and `known_hosts`. Declare them as `file`s, the key a `secret`:

```fettle
user "app"
  home = "/var/lib/app"

directory "/var/lib/app/.ssh"
  owner = "app"
  mode = 0o700

file "/var/lib/app/.ssh/id_ed25519"
  content = secret.vault("secrets.vault", "deployKey")
  owner = "app"
  mode = 0o600

file "/var/lib/app/.ssh/known_hosts"
  source = "files/known_hosts"
  owner = "app"

gitCheckout "/srv/app"
  repo = "git@github.com:example/app.git"
  branch = "main"
  owner = "app"
```

A checkout comes after such files by itself: anything in the owner's `~/.ssh` but `authorized_keys`,
its `~/.gitconfig`, `~/.config/git/config`, `~/.git-credentials`, `~/.config/git/credentials` and
`~/.netrc`, and `/etc/ssh/ssh_known_hosts`. While one of them is still to apply and the repository
cannot be read without it, the plan shows `?` and names what it waits for (`is
not applied yet`). Keep them out of the checkout's own directory: a checkout whose path something
before it puts files in cannot be planned.

### venv

A `venv` is a Python virtual environment at its path with what pip installs into it. List the
packages, each a name with the version you pin:

```fettle
package "python3-venv"

venv "/srv/app/venv"
  packages = ["gunicorn==23.0.0", "uvicorn[standard]", "django>=5,<6"]
  owner = "app"
```

Or name the requirements file of the application, which lies on the host: in a checkout, or put
there by a `file`. The service restarts when anything in the environment changes:

```fettle
gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

val env = venv "/srv/app/venv"
  requirements = "/srv/app/requirements.txt"
  owner = "app"

service "app"
  on env -> restart
```

`packages` and `requirements` may both be set; pip resolves them together. The unit runs
`/srv/app/venv/bin/gunicorn`; nothing needs to be activated.

```text
 ~ venv /srv/app/venv gunicorn 22.0.0 -> 23.0.0, requirements.txt changed
 > service app restart (venv /srv/app/venv)
```

**What the plan compares.** The environment's own Python reads what is installed, with no network.
Names, versions and extras compare as pip compares them: `Flask_Login` is `flask-login`, `1.0` is
`1.0.0`, and `uvicorn[standard]` is met once the packages of the extra are there. A requirement with
no version is met by any: pin versions, as a newer release on PyPI never shows in a plan. The plan
names at most five packages and counts the rest.

**When the requirements file changes.** The environment keeps the SHA-256 of the file, and of those
it includes with `-r` and `-c`, in `.fettle`. Another hash installs again, and so does a listed
package that someone removed by hand. Lines that name a URL, a path or a git repository are
followed by that hash alone. A package no longer listed stays installed, as with
`pip install -r`; to start clean, remove the environment and apply again. When a checkout or a
file before the environment changes one of those files in the same run, the plan says the
environment changes, or `*` may change ([what a change brings along](#what-a-change-brings-along)).

**Who runs pip.** Packages run code when they are installed, so pip runs as `owner`, to whom the
environment belongs. Without `owner` it is the account the environment belongs to already, or for
a new one the owner of the directory it is made in. Use `owner = "root"` for an environment its
service must not be able to change; pip then runs as root. The account must be able to read the
requirements file. A private index is set in that account's `~/.config/pip/pip.conf`, or for every
account in `/etc/pip.conf`; declare it as a `file`, with a password in it as a `secret`. pip's
cache is the account's, or a temporary directory for an account with no home of its own.

**What makes it.** `python` is the command or path of the Python to use (`python = "python3.12"`).
On Debian and Ubuntu it needs the package `python3-venv` (`python3.12-venv`), on the RHEL family and
Fedora `python3` (`python3.12`), on Alpine `python3`. A host without it cannot be planned unless a
package still to apply comes before, and the message names the package. Python 3.8 is the oldest a
`venv` takes: RHEL 8's `python3` is 3.6, so install `python3.12` there and name it.

**Where to put it under SELinux.** On Fedora and the RHEL family, SELinux does not let systemd start
a program that lies under `/srv`: the service fails with `status=203/EXEC` and `Permission denied`.
Make the environment of a service under `/opt`, where programs may run. The application itself can
stay in `/srv`:

```fettle
val env = venv "/opt/app"
  requirements = "/srv/app/requirements.txt"
  owner = "app"
```

The unit then runs `/opt/app/bin/gunicorn`, with `WorkingDirectory=/srv/app`.

The environment is made anew, with all its packages, when its Python is gone or is another version
than it was made with (after a release upgrade, say), or when `python` names another version:

```text
 ~ venv /srv/app/venv rebuild: its Python 3.11 is gone
```

An install that fails leaves the environment as pip left it. The next plan shows
`finish an interrupted install`, though the packages may look right.

A `venv` comes after the `package` of its Python, its `user` and `group`, the directory or
`gitCheckout` it lies in, and every resource that makes or edits the requirements file. The
directory above it must be there. A path that holds other files cannot be planned.
`present = false` removes the environment.

In `packages`, anything but a name with extras and versions is `E0550`; the same package twice is
`E0551`. URLs, paths, options and conditions belong in a requirements file.

**Not into the system's Python.** fettle has no field for that: pip would change the packages that
the system's own programs use. Debian 12, Ubuntu 23.04, Alpine 3.19 and later refuse it themselves
(`externally-managed-environment`). Install the distribution's package (`package "python3-requests"`), or
make a `venv`; a tool gets one of its own, with a `symlink` to its command:

```fettle
venv "/opt/httpie"
  packages = ["httpie==3.2.4"]

symlink "/usr/local/bin/http"
  target = "/opt/httpie/bin/http"
```

**Other Python tools.** A `command` installs with Poetry or uv. This one runs when the checkout
changes:

```fettle
val app = gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

command "uv sync"
  run = cmd"runuser -u app -- uv sync --frozen --directory /srv/app"
  on app -> run
```

### nodeModules

`nodeModules` installs the dependencies of a Node.js project from its lock file, with `npm ci`. Its
title is the directory of the project:

```fettle
package "npm"

gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

val deps = nodeModules "/srv/app"
  dev = false
  owner = "app"

service "app"
  on deps -> restart
```

The lock file is `npm-shrinkwrap.json` if there is one, else `package-lock.json`. A project without
either cannot be planned: `npm install` writes the lock file, and you commit it. `dev = false`
leaves out the development dependencies.

npm runs when the lock file changes, when `dev` changes, when Node.js has another major version
(compiled packages are built for one), and when a direct dependency is missing or has another
version than the lock file's. The plan needs no network:

```text
 ~ nodeModules /srv/app express 4.21.2 -> 5.1.0, package-lock.json changed
```

A lock file or `package.json` that a checkout or a file before it changes in the same run shows the
install as a change, or `*` one that may happen
([what a change brings along](#what-a-change-brings-along)).

`npm ci` empties `node_modules` first and installs everything again, so an application that is
running may miss files meanwhile. What it installed is recorded in `node_modules/.fettle`. The
record is gone while npm works, so an install that failed is found by the next plan.

npm runs the install scripts of the packages, so it runs as `owner`, or without one as the account
the project's directory belongs to. That account must be able to write to the directory. Its
`~/.npmrc` and the project's `.npmrc` name a private registry and its token.

A `nodeModules` comes after the `gitCheckout`, `archive` or `directory` of its project, any resource
that makes `package.json`, the lock file or `.npmrc`, its `user`, and the package that brings npm.
`present = false` removes `node_modules`.

Build the application with a `command` that the install starts:

```fettle
command "build the app"
  run = cmd"runuser -u app -- npm --prefix /srv/app run build"
  on deps -> run
```

**Yarn and pnpm.** A `command` installs with them when the checkout changes:

```fettle
val app = gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

command "pnpm install"
  run = cmd"runuser -u app -- pnpm --dir /srv/app install --frozen-lockfile"
  on app -> run
```

### npmPackage

An `npmPackage` is a command that npm installs for the whole host:

```fettle
package "npm"

npmPackage "pm2"
  version = "5.4.2"

npmPackage "@angular/cli"
  version = "latest"
```

Without `version`, any version installed will do, and no network is needed to plan. An exact version
is compared with the one installed. For `latest` the plan asks the registry, so the plan shows the
version the apply installs; a registry that does not answer makes it one that cannot be planned. A
range or a tag (`^5.4.0`, `next`) is `E0554`, and a name npm does not take, or one with its version
in it (`pm2@5.4.2`), is `E0553`.

```text
 ~ npmPackage pm2 5.4.1 -> 5.4.2
```

It is installed under npm's global prefix (`/usr/local` on Debian, Ubuntu, the RHEL family and
Alpine) by the account fettle applies as, which is root with `become`. Install scripts of a global
package run on behalf of root: install only those you trust with the host. An npm that a version
manager such as nvm put in a user's home is not used, as it is not on the host's `PATH`.

An `npmPackage` comes after `package "npm"` and any package whose name begins with `nodejs`. An
install that was cut short is found by the next plan. `present = false` removes the package.

**Gems, Composer and others.** A `command` with a guard installs what has no kind:

```fettle
command "bundler"
  run = cmd"gem install --no-document bundler -v 2.5.22"
  unless = cmd"gem list --installed --exact bundler --version 2.5.22"
```

### cron

A scheduled job is a `cron`, known by its name, so applying it again changes that one job and never
adds a second:

```fettle
cron "backup"
  schedule = "0 3 * * *"
  user = "deploy"
  command = sh"/usr/local/bin/backup --all >/dev/null 2>&1"
  environment = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "BACKUP_TARGET": "/srv/backup",
  }
```

`schedule` is cron's five fields (minute, hour, day of the month, month, weekday) or one of
`@reboot`, `@hourly`, `@daily`, `@midnight`, `@weekly`, `@monthly`, `@yearly`, `@annually`; one cron
could not read is an error of `fettle check`. `command` is one line of shell (`sh"…"`, or `cmd(…)`
for quoted words); a `%` in it is the character itself, whichever cron runs it. The name is
letters, digits, `_` and `-`.

Where cron reads `/etc/cron.d` (Debian, Ubuntu, the RHEL family) the job is the file
`/etc/cron.d/<name>`, and no other file there is touched. BusyBox crond (Alpine as installed) reads
only crontabs, so there the job is a marked pair of lines in its user's crontab, changed where it
stands, and every other line of the crontab is kept in its order. `present = false` removes the
job. A job comes after the `user` it runs as. The cron daemon is the program's to install and start
(`package "cron"`, `service "cron"`), and a host without one fails the job saying so.

`environment` gives the job variables, for this job only, each exactly as written: no `$` in a
value is expanded. A name is a shell variable's (`[A-Za-z_][A-Za-z0-9_]*`), not `LOGNAME` or `USER`
(cron sets those to the job's user). A value is one line, does not end in a blank (Debian's cron
drops those), and may not hold both `'` and `"` (cron has no escape for its quotes). In a job file
they are `NAME="value"` lines before the job's line, in name order, so `MAILTO`, `SHELL`, `HOME` and
`PATH` work as cron documents them. In a BusyBox crontab a variable line would reach the user's
other jobs too, so there the job's own line exports them (`export NAME='value'; <command>`), and
`MAILTO` and `SHELL`, which are BusyBox crond's own, are a plan error on such a host; so is a `#` in
the command or a value, since BusyBox crond reads one anywhere in a line as a comment's start. A
changed, added or removed variable is a change, with a diff in the plan.

### lineInFile

A `lineInFile` is one line of a file whose other lines are not the program's: a file a package
installed, or one the host's administrator keeps.

```fettle
val root = lineInFile "/etc/ssh/sshd_config"
  line = "PermitRootLogin no"
  replaces = "#?PermitRootLogin .*"
  validate = cmd("sshd", "-t", "-f", staged)

service "ssh"
  on root -> reload
```

Without `replaces`, the file is as declared when any of its lines is the line, compared whole and
byte for byte (a carriage return at a line's end set aside, so a CRLF file is matched); otherwise
the line is added at the end, ending as the file's last line does. `present = false` removes every
line that is the line. The changed file is staged beside the file with its owner, group and mode,
checked by `validate`, and moved into place.

A `lineInFile` never creates or removes its file. A line for a file that is not there cannot be
planned (``there is no file `…` on the host, and a `lineInFile` does not create one``), unless
something applied before the line may still make it in the same run: a `file` of that path, or a
`package`, `command` or `archive` the plan finds still to apply, before the line in the order apply
follows (declared before it, or put before it by `after` or a reference). Then the line plans as
`1 line added (no such file yet)` and fails at apply if the file is still not there, in the same
words or naming the resource that failed to make it. `present = false` with no file is as declared. A symlink is not edited through, and a
directory or special file at the path cannot be planned.

`replaces` is a POSIX extended regular expression for the lines the line takes the place of, read
by the host's `awk` and matched against whole lines (fettle writes it as `^(…)$`), with no capture
groups put back. With it, a line counts when it matches the pattern or is the line: the first such
line becomes the line and the others are removed; with none, the line is added at the end; the line
there once and nothing else matching is no change. With `present = false`, every line that is the
line or matches the pattern is removed. `fettle check` refuses a pattern that is empty or whose
parentheses, brackets or backslashes are not complete (`E0256`); one the host's `awk` refuses cannot
be planned, saying what `awk` said.

A line that is added goes after the last line matching `insertAfter`, before the last line matching
`insertBefore`, at the start with `atStart = true`, and otherwise, or when no line matches, at the
end. One of them at most is given (`E0262`), and the patterns are `replaces`' kind. A line already
in the file, or one `replaces` matches, stays where it is.

```fettle
lineInFile "/etc/default/grub"
  line = "GRUB_DISABLE_OS_PROBER=true"
  insertAfter = "GRUB_CMDLINE_LINUX=.*"
```

A `lineInFile` is its path and its line, so a path takes several with different lines; the same
line twice with different fields is an error (`E0218` in a role, `E0401` across roles). They apply
in the order declared, those with `present = false` after the rest and in the reverse of it, as
every removal runs, and the plan shows each one's changes to the file as the ones before it leave
it. One whose `replaces`, as written with no special character, is another's line is an error
(`E0404`): the two would undo each other on every run. A `lineInFile` whose path a `file` with
`content` or `source`, a `download`, a `symlink`, a `directory` or an `archive` (its kept file)
declares is an error (`E0403`); a `file` that declares only attributes may share its path, and the
line comes after it.

### blockInFile

A `blockInFile` is a block of lines between two marker lines, Ansible's `blockinfile`:

```fettle
val sftp = blockInFile "/etc/ssh/sshd_config"
  name = "sftp"
  block = "Match Group sftp\n"
    + "  ChrootDirectory %h\n"
    + "  ForceCommand internal-sftp\n"
  validate = cmd("sshd", "-t", "-f", staged)

service "ssh"
  on sftp -> reload
```

Its markers are `# BEGIN fettle sftp` and `# END fettle sftp`: `comment` (`"#"`) begins them and
`commentEnd`, when given, ends them after a space (`comment = "<!--"`, `commentEnd = "-->"` in an
XML file). A marker is a whole line, compared as a line is. `block` is a string, so `render(…)`
makes one from a template; a line break at its end ends its last line, and `""` is the markers
alone. The first block of the markers takes `block`'s lines and any later one is removed; with
none, the markers and lines go after the last line matching `insertAfter`, before the last line
matching `insertBefore`, at the start with `atStart = true`, or (by default, or when no line
matches) at the end. A block already there is never moved. The patterns are `replaces`' kind
(`E0256`), and one placement at most is given (`E0262`).

`present = false` removes every block of the markers with its markers. A file whose markers do not
pair up (a begin marker with no end marker after it, an end marker with none before it, two begin
markers in a row) cannot be planned. `name` and `comment` are not empty, and no marker part holds a
line break or carriage return (`E0261`).

A block is its path and its name, so a path holds several blocks, which apply with its
`lineInFile`s in the order declared. A `lineInFile` that would undo a present block's line or marker
on every run is `E0404`, and a block of a path declared whole `E0403`. The rest is a `lineInFile`'s:
the host compares the lines with `awk`, a missing file cannot be planned unless something before the
block may make it, the plan shows the hunks of a diff (`block added`, `block changed`,
`block removed`), and `validate` checks the staged file.

### replaceInFile

A `replaceInFile` replaces every match of a pattern in a file, Ansible's `replace`. It is also how
fettle writes `lineinfile` with `backrefs`: the replacement is a function given the pattern's groups.

```fettle
val root = replaceInFile "/etc/ssh/sshd_config"
  pattern = re"^(\s*)#?PermitRootLogin .*$"
  replacement = indent -> "${indent}PermitRootLogin no"
  validate = cmd("sshd", "-t", "-f", staged)

service "ssh"
  on root -> reload
```

`pattern` is a [regular expression](/reference/functions/) as `re"…"` and `replaceAll` read it,
run on the control machine over the whole file: `^` and `$` match at each line's edges and `.`
matches no line break, so `.*$` stops at a line's end and a pattern may span lines (`a\nb`).
`replacement` is a string, written as it is, or a function with one parameter for each group, in
order (one for the whole match when there is no group); a group that took no part is `""`. Its
parameters are put into its text and nothing else (`E0330`), and its pattern is a `re"…"`, whose
groups `fettle check` counts (`E0326`, `E0328`).

```fettle
replaceInFile "/etc/mysql/my.cnf"
  pattern = re"^bind-address\s*=.*$"
  replacement = "bind-address = 0.0.0.0"
  onlyAfter = re"^\[mysqld\]$"
  onlyBefore = re"^\["
```

`onlyAfter` limits the search to what follows its first match, and `onlyBefore` to what precedes
its first match after that. A file where the pattern or a bound matches nothing is left as it is,
and a match whose replacement is its own text is no change, so the pattern may match the text it
writes. The plan says `2 matches replaced` and shows the lines they touch. The file's text travels
to the control machine and back: a file over 16 MiB, or one that is not UTF-8 text, cannot be
planned, and the step writes only while the file's `cksum` is the one the plan read, so what it
writes is what the plan showed. A `replaceInFile` is its path and its pattern. It never creates its
file, `validate` checks the staged file, and a path declared whole is `E0403`, as for a line. It
comes after the `lineInFile`s and `blockInFile`s of its path, which the host's `awk` edits first,
so one of those declared after it is an error (`E0331`).

### iniSetting

An `iniSetting` is one option of one section of an INI file, Ansible's `ini_file`: `my.cnf`,
`php.ini`, `dnf.conf`, a systemd unit's drop-in, a `.gitconfig`. The rest of the file is left as
it is.

```fettle
iniSetting "/etc/mysql/my.cnf"
  section = "mysqld"
  option = "bind-address"
  value = "127.0.0.1"

iniSetting "/etc/mysql/my.cnf"
  section = "mysqld"
  option = "skip-name-resolve"

iniSetting "/etc/dnf/dnf.conf"
  section = "main"
  option = "max_parallel_downloads"
  value = "10"
```

| Field | Default | Meaning |
|---|---|---|
| `option` | (required) | The option's name |
| `section` | none | The section; none for the options before the first `[section]` header |
| `value` | none | The value; none writes the option bare, as `skip-name-resolve` |
| `separator` | the line's own | How the line joins option and value: `"="`, `" = "` |
| `validate` | none | A command that checks the staged file, as a `file`'s does |
| `present` | `true` | `false` removes the option from its section |

The first line of the option in its section is the setting's. A different value is replaced in
place, and the line keeps its indent and its spacing (`user=mysql` stays without spaces) unless
`separator` is set; any later line of the same option in that section is removed. An option the
section lacks is added after the section's last option, with that option's indent (after the
header and the comments right below it in a section with none); a section the file lacks is added
at the end, after a blank line. A line added uses `" = "` unless `separator` says otherwise. With
`present = false` every line of the option in its section is removed, and the section header stays
even when nothing is left under it.

Comment lines, starting with `;` or `#`, are never edited: a commented-out `# port = 3306` stays a
comment, and the setting's line is added beside it. Section and option names are compared
exactly, case included. An option's name ends at the line's first `=`, so a value may hold `=`.
Values are compared without the spaces and tabs around them. A file with CRLF line ends gets CRLF
lines, and a last line with no line break keeps having none. `fettle check` refuses a section,
option or value that would not read back as written, such as an option holding `=` or a value with
a line break (`E0391` to `E0393`), and a separator that is not `=` with spaces or tabs around it
(`E0390`).

An `iniSetting` is its path, its section and its option, so one option in two sections is two
settings, and the plan names it `iniSetting /etc/mysql/my.cnf "[mysqld] bind-address"` and says
`1 line changed`, `1 line added` or `section and line added`. It edits as a `replaceInFile` does,
on the control machine, and the step writes only while the file's `cksum` is the one the plan read.
The settings and replacements of a path apply in the order declared, each planned on the text the
ones before it leave, after its `lineInFile`s and `blockInFile`s (`E0331`). A setting never
creates its file: a `file` with only a `mode` before it makes an empty one for it to fill.

### groupMember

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

### authorizedKey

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

### knownHost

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

### sysctl

A `sysctl` is a kernel setting, set now and at every boot, as Ansible's `sysctl` with
`sysctl_set=yes` sets it:

```fettle
sysctl "net.ipv4.ip_forward"
  value = "1"

sysctl "net.ipv4.tcp_rmem"
  value = "4096 87380 6291456"
```

The key is written with dots, as `sysctl -a` lists it. The running value is the setting's file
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

### hostname and timezone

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

`timezone` makes `/etc/localtime` a link to the zone's file under `/usr/share/zoneinfo`, with
`timedatectl set-timezone` on systemd (Debian, Ubuntu, the RHEL family) and `ln -sf` elsewhere
(Alpine), and writes Debian's `/etc/timezone` where the host has one. A copy of the zone's file at
`/etc/localtime` is in sync. A zone the host's zone data does not hold cannot be planned. Alpine's
images have no zone data at all: declare `package "tzdata"` before the zone, which then plans
`(tzdata is not installed yet)` and is set in the same run. A zone's name that is not one is
`E0301`.

### mount

A `mount` is a mount point's line in `/etc/fstab`, and the file system mounted there:

```fettle
mount "/data"
  src = "/dev/vdb"
  fstype = "ext4"
  options = "noatime,nofail"
  passno = 2
```

The line is `src path fstype options dump passno`, with `options` `defaults`, and `dump` and
`passno` `0` when not given. Every uncommented line mounting at the path is replaced by it and the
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

### locale

A `locale` makes a locale available on the host; with `default = true` it is also the host's
`LANG`:

```fettle
package "locales"

locale "en_CA.UTF-8"
  default = true

locale "fr_CA.UTF-8"
```

A locale is there when `locale -a` lists it, which writes the character set in lower case without
punctuation (`en_CA.utf8`); a `LANG` written either way is in sync. How it is made depends on the
family:

| Family | The locale | Its data |
|---|---|---|
| Debian, Ubuntu | a line of `/etc/locale.gen`, then `locale-gen` | the package `locales` |
| RHEL, Fedora, Rocky, Alma | checked only: it comes with its language's package | `glibc-langpack-en` for every `en_*` |
| Alpine | nothing to make: musl takes every name | none |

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

### kernelModule

A `kernelModule` is a kernel module loaded now and at every boot, as Ansible's
`community.general.modprobe` with `persistent: present` loads it:

```fettle
kernelModule "br_netfilter"

kernelModule "loop"
  params = {"max_loop": "64"}

sysctl "net.bridge.bridge-nf-call-iptables"
  value = "1"
```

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

### SELinux: selinux, seboolean and sefcontext

On the RHEL family and Fedora, SELinux's mode, the booleans of its policy and its file context
rules are three kinds, Ansible's `selinux`, `seboolean` and `sefcontext`:

```fettle
package "policycoreutils-python-utils"

selinux "enforcing"

seboolean "httpd_can_network_connect"

sefcontext "/srv/web(/.*)?"
  type = "httpd_sys_content_t"
```

**`selinux`** writes the mode to `/etc/selinux/config`, keeping its comments, and sets the running
mode with `setenforce`; `policy = "targeted"` sets `SELINUXTYPE` as well. A change to or from
`disabled` takes effect at the next boot, which the plan says (`enforcing -> disabled (from the
next boot; permissive until then)`); a host being disabled runs permissive until then.

```
  ~ selinux enforcing                               permissive -> enforcing
```

Until the host restarts, every apply's report notes `a reboot is required (SELinux is disabled
from the next boot, and permissive until then)`, and a [`reboot "if needed"`](#reboot) after it
restarts the host for it.

**`seboolean`** sets a boolean with `setsebool`: on unless `value = false`, and kept for every
boot (`setsebool -P`) unless `persistent = false`. A boolean the policy does not have cannot be
planned. With SELinux disabled, a boolean waits for a `selinux` that enables it and a
`reboot "if needed"` before it.

**`sefcontext`** adds the rule with `semanage fcontext`, or changes or deletes it, then labels the
files it covers again with `restorecon -R`. The path labelled is `restore` where given, else the
root of the paths the expression covers: what it spells before its first part that matches more
than itself, so `/srv/web(/.*)?` and `/srv/web/.*` label `/srv/web`, and `/srv/a.*` labels `/srv`.
An expression covering paths from `/` needs `restore`, as fettle never relabels the whole file
system unasked. A path not there yet is labelled by the rule when it is made.

```
  + sefcontext /srv/web(/.*)?                        httpd_sys_content_t
```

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
