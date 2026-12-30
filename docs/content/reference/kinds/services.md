---
title: Services and scheduled jobs
summary: The service and cron resource kinds.
weight: 70
---

## service

- **Title:** the service's name, as its init system has it (`nginx`, `getty@tty1`, `backup.timer`)
- **Actions:** `start`, `stop`, `restart`, `reload`
- **Providers:** systemd, OpenRC, FreeBSD's rc

A `service` is a service of the host: whether it runs now, and whether it starts at boot.

```fettle
package "nginx"

val conf = file "/etc/nginx/conf.d/app.conf"
  source = local("files/app.conf")

service "nginx"
  running = true
  enabled = true
  on conf -> reload
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `running` | `bool` | none | no | `true` starts the service, `false` stops it |
| `enabled` | `bool` | none | no | `true` starts it at every boot, `false` does not |
| `masked` | `bool` | none | no | systemd's mask: `true` keeps anything from starting it, `false` unmasks it |
| `user` | `string` | none | no | The user whose own systemd manager runs the unit |

A field left out is left as the host has it. On systemd `running` and `enabled` are the unit's
state; a unit that cannot be enabled or disabled (a static or a generated one) is in sync with
either. On OpenRC `enabled` is the service's place in the `default` runlevel. A service the host
does not have plans as `start (not installed yet)`, and its start fails when nothing before it has
brought it. A title with a space or a `/` in it, or one that begins with `-`, is no service's name
(`E0439`).

An action runs when a trigger calls for it
([triggers and order](../plan-and-apply.md#triggers-and-order)). A `restart` does what a `reload` or
a `start` of the same service would, so those are not run beside it.

### A service that does not stay up

A start, a restart or a reload fails when the service does not stay up, and the report holds the
last lines of its journal:

```
failed: web1 service app (site.fettle:9:3): a command failed
  command: systemctl daemon-reload; systemctl start app
  exited with status 1
  | app.service does not stay up: systemd is waiting to start it again
    (exit-code)
  | the last lines of its journal:
  | Started app.service.
  | cannot open /etc/app.conf
  | app.service: Main process exited, code=exited, status=3/NOTIMPLEMENTED
  | app.service: Failed with result 'exit-code'.
```

(the long line broken here). systemd takes a service of `Type=simple`, `exec` or `idle` for started
as soon as its process runs. Where such a unit has a `Restart=`, fettle looks at it again two
seconds after the start, and for up to six while systemd keeps starting it again. A service that
first ends later than that passes the apply.

A service that keeps ending, and that systemd is waiting to start again, is not running. The next
plan shows it, and the step is a restart:

```
  ~ service app                                     start (it keeps ending, and
      systemd is waiting to start it again)
```

On OpenRC the step asks for the service's status once after the start and fails when it says
`crashed`; there is no journal to show. A crashed service plans as `start (it crashed)`.

### Services on FreeBSD

`running` is what the service's rc script answers to `status`, and `enabled` its variable in
rc.conf, wherever it is set: `/etc/rc.conf`, a file under `rc.conf.d`, or a default in the script.
The two are independent: a service that is not enabled can be started, restarted and reloaded.

After every start fettle looks again two seconds later and fails the step when the service is gone:
`nginx does not stay up: nginx is not running.` An action fails so only where the service ran before
or is declared `running = true`.

- A script with no `status` (`netif`) cannot be planned with `running`: leave the field out and call
  an action, `on conf -> restart`.
- A script that does a task and ends (`sysctl`, `newsyslog`) never counts as running: use an action
  there too.
- A script no variable turns off (`hostname`) cannot be planned with `enabled = false`.

### Unit files and masks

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
`present = false` on its `file`. OpenRC and FreeBSD's rc have no masking: `masked = true` cannot be
planned there, and `masked = false` holds as written.

### A user's own services

`user = "ana"` manages the unit in ana's systemd manager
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
(server installs have it; minimal container images may not), and cannot be planned on OpenRC or
FreeBSD.

## cron

- **Title:** the job's name: letters, digits, `_` and `-`
- **Providers:** a file in `/etc/cron.d` (Vixie cron, cronie, FreeBSD's cron), or the user's crontab
  (BusyBox crond)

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

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `schedule` | `string` | none | unless `present = false` | When the job runs |
| `command` | command | none | unless `present = false` | What it runs, one line, with no `.stdin(…)` |
| `user` | `string` | `root` | no | The account it runs as |
| `environment` | `{string: string}` | none | no | Variables of this job alone |
| `present` | `bool` | `true` | no | `false` removes the job |

`schedule` is cron's five fields (minute, hour, day of the month, month, weekday) or one of
`@reboot`, `@hourly`, `@daily`, `@midnight`, `@weekly`, `@monthly`, `@yearly`, `@annually`; one cron
could not read is an error of `fettle check`. `command` is one line of shell (`sh"…"`, or `cmd(…)`
for quoted words), without a line break (`E0436`) and without `.stdin(…)` (`E0432`); a `%` in it is
the character itself, whichever cron runs it.

Where cron reads `/etc/cron.d` (Debian, Ubuntu, the RHEL family, FreeBSD) the job is the file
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
