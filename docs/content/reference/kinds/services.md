---
title: Services and scheduled jobs
summary: The service and cron resource kinds.
weight: 70
---

## service

- **Title:** name (and `user`)
- **Fields:** `running`, `enabled`, `masked` (systemd), `user` (the user's own systemd manager); actions `start`, `stop`, `restart`, `reload`
- **Providers:** systemd, OpenRC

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

## cron

- **Title:** name
- **Fields:** `schedule`, `command` (both needed unless `present = false`), `user` (`root`), `environment` (`{string: string}`), `present`
- **Providers:** a file in `/etc/cron.d` (Vixie cron, cronie), or the user's crontab (BusyBox crond)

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
