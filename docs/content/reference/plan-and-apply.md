---
title: Plan and apply
summary: What a plan shows, how a run orders and applies them, rollouts, failure limits and timeouts.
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

Whatever else a resource may lack is left to an earlier one in the same way: a program, a user, a key
that signs a package, a package's repository. Still to apply is a resource the plan changes, one marked
`*`, which may change, and one an action runs on, such as a `command` that only a trigger starts. A
command whose trigger does not fire brings nothing, and a resource that lacks what it would have
brought cannot be planned.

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
An apply in which nothing failed ends at the whole. An action of the plan that had nothing left to do
at its turn was got to, such as the restart of a service first started in the same run, after its
configuration; so was a `*` action that was not wanted. Only a failure, a stop or a lost host that
kept a resource or an action from its turn leaves the count below the whole, and the count never
shows more done than the whole.

`apply` exits 0 when everything applied, and 1 when anything failed or a host was not reached, not
applied, timed out or not run.

#### Notes at the end {#notes}

What an apply leaves for you to know stands last, each on a line that begins `note:`, such as
[a reboot that is required](kinds/system-packages.md#upgrade) or an access control list that
[could not be kept](kinds/files.md#what-a-replaced-file-keeps). Every resource the apply dealt with
has its notes there, one in a section of a [`try`](#recovery) or in an [`at` block](at-blocks.md)
too, whether or not it changed. A note that a reboot is required, an `upgrade`'s or a `selinux`'s, is
left out once the run has restarted the host, or the target of the `at` block it is from.

A run with nothing to apply prints the notes too, after `Nothing to apply.`, so a host that waits for a
reboot is named at every apply. `fettle plan` prints no notes. An apply of `upgrade "safe"` to a host
that is up to date and has not been restarted ends:

```
web1 (ubuntu 24.04, amd64)
  no changes

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions.
Nothing to apply.

note: web1 upgrade safe: a reboot is required (/var/run/reboot-required, for dbu
s, libc6)
```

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
  [`reboot`](kinds/system.md#reboot), and no directory is [purged](kinds/files.md#directory-with-a-source).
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
- To do something once at another host, write an [`at` block](at-blocks.md) inside the `once`.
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
- A `command` in them needs no guard and no `always = true`, as the block says when it runs. With
  `always = false` alone it is refused ([E0222](errors.md#e0222)).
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
- A [purge](kinds/files.md#directory-with-a-source) of a directory declared in `try` still runs last on the host,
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
`always` run. [`retries`](kinds/_index.md#retries-and-delay) are all spent before a rescue starts.

**`always` is owed until it has run.** Before the block's first step, its `always` is written to the
host's pending record, and it is cleared once it has run without a failure. An apply that is killed,
loses the host or runs past `--host-timeout` leaves it there; the next plan shows it as `pending from
an earlier run` and exits 2, and the next apply runs it, whether or not `try` has anything left to do.
Ctrl-C ends fettle at once, so it too runs no `rescue` and leaves `always` owed. A `rescue` is never
owed: the next apply works on `try` itself.

**A lost connection is no failure of the block.** fettle
[connects again](#a-lost-connection) and goes on where it was, in `try` or in a section, and `rescue`
does not run for it. If it cannot connect again, no section can run: the host has failed and `always`
stays owed. A change that ran past its `timeout` is a failure: it has been
[ended on the host](#timeouts), or a package manager waited for, before `rescue` starts.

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
[purged](kinds/files.md#directory-with-a-source) in that run, as the failed resource may still need what the purge
would remove.

### One apply at a time

Two applies on one host at once would each rewrite its pending record and lose the other's actions,
so an apply holds a lock on the host, `/var/lib/fettle/lock` beside the record (or
`~/.local/state/fettle/lock` for a non-root login), from before its plan reads the record until it
is done with the host, the confirmation included. `plan` takes no lock. A second apply waits for the
lock, and says so on standard error, with the machine, process and start of the run that holds it and
the longest it will wait:

```
fettle: waiting for another fettle apply on web1 (ctl1, pid 4242,
  since 2026-12-17T10:00:00Z, for web1), at most 10m…
```

(the long line broken here). It waits ten minutes, or half of `--host-timeout` where that is shorter.
Where the lock is still held then, the host's plan says why in place of its resources, `another fettle
apply holds its lock (…), and did not let it go in 10m`; the host is not applied, and the run goes on
with the others.

#### An apply that stops answering {#lease}

The lock is a lease. The apply renews it every 15 seconds, over a connection of its own, so a long
step or a question left open does not cost it the lock.

- **An apply that ends**, `Ctrl-C` and `kill` included, lets the lock go at once.
- **An apply that falls silent**, because its machine sleeps or its network is gone, loses the lock a
  minute after the host last heard from it.
- **A step still at work on the host keeps the lock** in both cases, until it ends. The next apply
  waits for it, since two runs of one command side by side would be worse than the wait.

The waiting line says which of these it is. A new one is printed when the reason changes:

| `waiting for …` | The lock goes |
|---|---|
| `another fettle apply` | when that apply is done |
| `the lock on web1 of a fettle apply that no longer answers` | within a minute, or with the step it left at work |
| `a step that another fettle apply left at work` | when the step ends, at its `timeout` at the latest unless it is a [package manager's](#timeouts) |
| `a step on web1 whose input stopped coming` | three minutes after the last of its input came |
| `a step of this run that is still at work` | when the step ends, as above |
| `a step of this run on web1 whose input stopped coming` | three minutes after the last of its input came |
| `the lock on web1, which an earlier connection of this run holds` | when the host lets that connection go, within a minute, or with the step at work under it |

The last three are the run's own: it [lost its connection](#a-lost-connection), connected again, and
waits for what it had begun. Where the inventory has one machine under two names, a run may wait for
itself too, and the line then names the other host: `the lock on web1, which this run holds for web2,
the same machine`. Take one of the two out of the run.

#### A run that lost its lock {#lost-lock}

A laptop that wakes after its lease ran out does not go on where it was. The host checks before each
step that the lock is still this run's, and a step without it does not begin. fettle then takes the
lock again, waiting for it as at first. If no other apply had it in between, the run goes on. If one
had, this run stops on that host, since what it planned may no longer hold:

> this run lost its lock on the host for a time, and another fettle apply (…) held it meanwhile, so
> what this run planned may no longer hold; run apply again

#### What holds the lock

A process on the host holds it, with `flock` (util-linux, or BusyBox's on Alpine) or with a `lockf`
that locks an open file, which FreeBSD has in its base system since 13.3 and 14.1. Nothing has to be
installed for it on a [tested system](supported-systems.md#tested), and a host with neither cannot be
applied to. A host without the program `timeout` cannot count the lease's minute: there the lock of a
silent apply stays until the connection ends. With `--local` the lock is fettle's own and goes with
its process.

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
  interrupted apply owed is run by the next one. The record is written to the disk before the change
  that asks for the action, so a power cut does not lose it.
- **A step still running on the host** when fettle was stopped goes on to its end, or to its
  [`timeout`](#timeouts). The next apply [waits for it](#lease) and does not start it a second time
  beside itself. Scratch files it left are removed.

The next apply also says how that step ended, on standard error, with the last lines it printed:

```
fettle: web1: an earlier apply was cut off while it ran `/srv/app/bin/migrate`;
  it went on, and exited with status 7
    no such table: users
```

(the long line broken here). It is told and nothing more: the plan goes by what the host is like.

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
| The connection to the host is lost | connected again, for up to ten minutes ([a lost connection](#a-lost-connection)) |
| A connection refused, reset or timed out, a name that does not resolve, a status 408, 429, 500, 502, 503 or 504 | after 2, 8 and 30 seconds |
| Another program holds the package manager's or the account files' lock | every 5 to 15 seconds, until half of the resource's `timeout` |
| `dpkg` was interrupted earlier | once, after `dpkg --configure -a` and a reinstall of what was half unpacked |

The end of the apply counts them, and the connections made again as `reconnected`. Every other failure
is reported at once: a 404, a package no repository has, a wrong checksum, a changed host key, a login
refused at the first connection of a run. A failure that does not pass is reported with the last error
and the number of tries.

A resource's own [`retries`](kinds/_index.md#retries-and-delay) decides alone for the network, server and
lock failures above: `retries = 0` turns them off, and `retries = 5` tries five more times, `delay`
apart. Give it to a `command` that is safe to repeat.

### A lost connection

An apply that loses a host connects to it again and goes on where it was. Here the connection broke
while a `command` was at work:

```
web1  retry   the connection was lost; connected again
web1  changed command deploy
web1  [1/1]  changed 1, reconnected 1
web1: done in 13 s. 1 changed, 0 failed, 0 unreachable.
```

**The step goes on without the connection.** The host writes down how a step ends, and what it
printed. Once connected again, fettle waits for the step, reads how it ended, and reports it as if
nothing had happened: a command that exited with 7 fails with its status and its last lines, and one
that ended well counts as changed. It is not run twice.

- A step that never began, or whose input did not come whole, has done nothing. It is sent again.
- Where the host cannot say how a step ended, the resource is probed. As declared, it counts as
  changed. A built-in kind that is not as declared is applied again, up to three times. A `command`,
  or a kind you declare, fails with `how it ended is not known`, as fettle does not run it a second
  time by itself.
- The output of a step that handles a secret is not written down, only how it ended.

**A host that is away is waited for** for ten minutes. fettle tries it after 1, 3 and 7 seconds and
then every 5 seconds, and says why it waits at the first try that fails and then every minute:

```
web1  away    ssh deploy@203.0.113.10:22: cannot connect: cannot connect to
  203.0.113.10:22: connection refused; waiting up to 10m more for the host to
  come back
```

(the long line broken here).

- The wait does not count in a step's `timeout`. `--host-timeout` ends it sooner.
- A host that is not back in time has failed. A host waited for in vain is tried only once more by
  whatever needs it later in the run.
- **A refused login is tried again** if this run was logged in to the host before, since a host that
  starts refuses every login but root's for a while. The next try is 20 seconds later and then every
  100 seconds, at most four in ten minutes, so that fail2ban, as it is configured by default, does not
  ban you.
- A changed host key, or a lock that another apply took meanwhile, ends the wait at once.

How long it takes to notice that a host is gone is told in
[a host that says nothing](reaching-a-host.md#silent).

### A host that restarts during an apply {#restarted}

A power cut, a crash, an operator or a package's script may restart a host while fettle is at work on
it. What was planned for it may no longer hold, so fettle waits for the host as above, gives its
services up to two minutes to start, gathers its facts, plans it again and applies the new plan. It
does not ask a second time:

```
web1  changed file /etc/web.conf
web1  retry   the connection was lost; connected again
web1  restart the host restarted while fettle was at work on command work; plann
ing it again (1 of at most 3)
web1  plan    0 to create, 0 to change, 0 to remove, 2 actions.
web1  changed command work
web1  changed command reload: run
web1  [3/3]  changed 3, reconnected 1, planned again 1
web1: done in 25 s. 3 changed, 0 failed, 0 unreachable.
```

- **It is one apply.** The changes of every plan are counted, and the failures of the last. A rollout,
  `--stop-on-failure` and `--host-timeout` see one run of the host.
- **What was owed is done**: actions still pending run, and a `reboot` that was asked for is done by
  the restart that came. A `try` that had begun runs its `always` after its work, and no `rescue`.
- **A `command` without a guard runs again**, even if it had ended well before the restart. Give it
  `creates`, `unless` or `onlyIf` if that matters. One in a `once` block that had ended well is not run
  again.
- **Three new plans at most.** Another restart is a failure, since something in the apply may be what
  restarts the host.
- A host that cannot be planned again has failed, with the reason.

A restart that a [`reboot`](kinds/system.md#reboot) resource makes is part of the plan and causes none
of this.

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

- Every resource has a `timeout` field (`timeout = 30m`) bounding its change and each action on it:
  [below](#timeouts).
- A resource's `retries` tries a failed change or action again, `delay` apart; `timeout` bounds
  each try (see [retries and delay](kinds/_index.md#retries-and-delay)).

`--max-failures` and `--stop-on-failure` are `apply`'s alone: a plan applies nothing, so `plan`
refuses them (exit status 2).

### A step past its timeout {#timeouts}

A resource's `timeout` is ten minutes unless you set it, and an hour for an `upgrade`. A step that
runs longer is ended on the host, with everything it started, and the rest of the host is skipped:

```
web1  timed out command import
web1  skipped file /etc/late.conf
web1  [1/2]  changed 0, failed 1, skipped 1
web1: done in 4 s. 0 changed, 1 failed, 0 unreachable.

timed out: web1 command import (main.fettle:11:3): it ran longer than its timeou
t, 3s, so it was ended
  command: /bin/sh -c 'sleep 100'
```

- **The host ends it by itself**, so it is ended where fettle was stopped or the network is gone, too.
  If fettle cannot reach the host to see it done, the message ends `and the host, which could not be
  reached, ends it by itself`.
- **All of it ends**: the step's processes are stopped, asked to end (`SIGTERM`), and killed five
  seconds later. As root on Linux they are known by a cgroup of the step's own. Elsewhere, and for a
  login that is not root, they are known by their parents and by a variable in their environment, so a
  program that forks twice and clears its environment is not found.
- **What systemd starts for a step** is systemd's, and is not ended. A step that ends in time keeps what
  it left running.
- **A package manager is not ended**: a `package` or an `upgrade` past its `timeout` is `timed out`
  and left to finish, as one killed half way leaves packages half installed. A `rescue`, or the next
  apply, waits for it for up to ten minutes, and then ends it. A `command` that runs `apt-get` itself
  is ended as any other.

## Resource kinds

What each kind of resource manages and takes is in [resource kinds](kinds/_index.md).
