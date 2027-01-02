---
title: Troubleshooting
summary: What fettle prints when a host, a plan or an apply goes wrong, why, and what to do about it.
weight: 30
icon: help
---

Find the message you see below. Names, addresses and paths in the messages are examples, `…` stands
for text left out, and long lines are broken to fit the page.

A message that begins `error[E0…]` is about the program, and its code has an entry in
[error codes](../reference/errors.md). `fettle check` finds most of those without reaching a host.

After any fix, run the same command again. Resources that already match are passed over, and
[actions a failed run left behind](../how-fettle-works/_index.md#triggers-and-pending-actions) are
still in the plan.

## Reaching a host {#reaching}

A host that cannot be used is reported under its name, and the run goes on with the others.
[Reaching a host](../reference/reaching-a-host.md) describes how fettle connects and logs in.

### `unreachable` {#unreachable}

```
web1
  unreachable: ssh deploy@203.0.113.10:22: cannot connect: cannot connect to
  203.0.113.10:22: connection refused
```

No SSH connection was made. The line shows the account, address and port fettle used, after
`~/.ssh/config` filled in what the inventory leaves out.

| The message ends | Cause | Fix |
|---|---|---|
| `connection refused` | Nothing listens on that port. | Start `sshd`, or set the host's `port`. |
| `cannot resolve …: no address found for the name` | The name is not in DNS, nor a `Host` of your SSH configuration. | Correct the name after `at`, or add a `HostName` for it. |
| `nothing came from the host in 3 keepalive intervals …` | The host took the connection and then said nothing until the [limit](../reference/reaching-a-host.md#silent) was over. | Look at the host's console: it may be starting, overloaded or hung. If its logins are slow and your SSH configuration has a short `ServerAliveInterval`, raise it. |

If the address or port is not the one you expect, look for a `Host` block in `~/.ssh/config` that
matches it. `--ssh-config` reads another file.

### `its host key is not trusted` {#host-key}

The host answered, and fettle stopped before logging in because of its key. There are three cases.

#### The key is not known {#unknown-key}

The host is not in your known-hosts file:

```
  its host key is not trusted: ssh deploy@203.0.113.10:22: the host key of
  203.0.113.10 is not known (SHA256:…); if that is its key, record it with
  `fettle trust`
```

Compare the fingerprint with one from a source you trust, such as the host's console
(`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`), then record it:

```sh
fettle trust web1
```

#### The key changed {#changed-key}

The known-hosts file lists another key for the host:

```
  its host key is not trusted: ssh deploy@203.0.113.10:22: the host key of
  203.0.113.10 is not the one known for it (SHA256:…): it changed, or
  something is in between
```

A reinstalled host has a new key, and so does another machine answering at the address. Find out
which it is before going on. `fettle trust` and `--accept-new` both refuse a changed key, so if the
change is expected, remove the old one first:

```sh
ssh-keygen -R 203.0.113.10
fettle trust web1
```

For a port other than 22, the name to remove is `"[203.0.113.10]:2222"`, in quotes.

#### The key is not the pinned one {#pinned-key}

The message ends `the host key is SHA256:…, not the pinned
SHA256:…`. The inventory's `hostKey` decides here and no file is read, so `fettle trust` changes
nothing. If the new key is right, put its fingerprint in `hostKey`.

See [host keys](../reference/reaching-a-host.md#host-keys).

### `the login was refused` {#login}

```
  the login was refused: ssh deploy@203.0.113.10:22: the server refused
  publickey authentication (it offers: publickey)
```

fettle tried each way to log in that it had, and none worked. The message is about the last one
tried, except that a key file the inventory names and that cannot be used (it is missing, cannot be
read or is not opened) is always the one reported.

`the server refused publickey authentication`
: The key is not in the account's `authorized_keys`, or the account is the wrong one. Check the account in the message; set `user` or `key`, or add the key on the host.

`cannot use the private key …: there is no such file`
: `key` names a file that is not on this machine. Correct the path. A relative one is read from the project's directory.

`cannot use the private key …: it needs a passphrase and none was given, or it is not a private key`
: Set `FETTLE_SSH_PASSPHRASE`, or load the key into your SSH agent with `ssh-add`. `the one given is empty` in the message means that `FETTLE_SSH_PASSPHRASE` is set to nothing, as when a CI secret is missing.

`cannot use the private key …: the passphrase given is wrong, or the file is not a private key`
: Correct `FETTLE_SSH_PASSPHRASE`, or type the passphrase again. `ssh-keygen -y -f <key>` asks for it and prints the public key if it is right. If that fails with the right one, the file is damaged or is not a private key.

``cannot use the private key …: it needs a passphrase, which a login through a `ProxyJump` cannot give``
: Load the key into your SSH agent. `FETTLE_SSH_PASSPHRASE` is not used through a jump host.

The key named may be one of your default keys, such as `~/.ssh/id_ed25519`: they are tried after the
inventory's. In that case the server refused the inventory's key as well. See
[logging in](../reference/reaching-a-host.md#logging-in).

### `its scripts cannot run as root` {#become}

The login worked, and `sudo`, `doas` or `su` on the host refused:

```
  its scripts cannot run as root: become root: sudo needs a password to run as
  `root`, and `become = Sudo` gives none: use `SudoPassword(…)` or let the login
  user run sudo without one (NOPASSWD) (sudo: a password is required)
```

The text in the last brackets is what the host printed.

| The message says | Fix |
|---|---|
| `sudo needs a password to run as …` | Use `become = SudoPassword(…)`, or give the login user a `NOPASSWD` rule in sudoers. |
| `sudo refused the password …` | Correct the password `SudoPassword` reads. By default sudo asks for the login user's own, not root's. On openSUSE it [asks for root's](../reference/reaching-a-host.md#targetpw). |
| `doas needs a password to run as …` | Permit the login user `nopass` in `doas.conf`. fettle gives doas no password. |
| `the login user may not use sudo to run as …` | Give the login user a rule in sudoers, or log in as another `user`. |
| `sudo is not installed on the host` | Set `become = Doas` where the host has doas. Where it has neither, as a fresh FreeBSD, become root [by `su`](../reference/reaching-a-host.md#su) and install sudo with fettle. Or log in as `root` with `become = NoBecome`. |
| ``su does not run as `root` without a password …`` | Use `become = SuPassword(…)`, with root's password. |
| `su refused the password …` | Correct the password `SuPassword` reads: it is root's own. A locked root account, usual on Ubuntu and on cloud images, refuses every password; use sudo there. |
| `the login user may not use su to run as …` | Add the login user to the group `wheel` on the host. |

See [running as root](../reference/reaching-a-host.md#running-as-root-become).

### ``the host has no `awk`, which fettle's scripts need`` {#missing-programs}

The host lacks one of [the utilities](../reference/supported-systems.md#utilities) every script of
fettle's uses, and the message names each that is missing. Install them by hand, as fettle cannot work
there without them. They are in the packages `coreutils`, `gawk` or `mawk`, `grep` and `sed` on most
Linux systems.

### `needs a root login` {#root-login}

```
  x command migrate                                 cannot be planned: running
    as `postgres` needs a root login
```

A resource names another account to run as, and only root may switch to it. The host has
`become = NoBecome`, or no `become`. Set `become` in the host's
[`connect` settings](../reference/reaching-a-host.md#the-inventory).

## Planning {#planning}

A resource marked `x` cannot be planned. `apply` then changes nothing on that host, and the other
hosts go on.

### `does not exist on the host and is not declared` {#no-directory}

```
  x file /etc/cady/Caddyfile                        cannot be planned: its
    directory /etc/cady does not exist on the host and is not declared
    (site.fettle:6:3); declare it with `directory "/etc/cady"`
```

fettle makes a path and nothing above it, and nothing earlier in the program may make this
directory. Check the path for a slip. If it is right, declare the directory. If a package makes it,
declare that `package` before the file. See
[a path's directory](../reference/plan-and-apply.md#a-paths-directory).

### `the login cannot read the file` {#unreadable}

```
  x file /etc/sudoers                               cannot be planned: the login
    cannot read the file `/etc/sudoers`, so what it holds cannot be compared,
    nor its access control list and attributes be kept: let the login read it,
    or become a user who may (`become`)
```

fettle does not replace a file it cannot read. Set `become` in the host's
[`connect` settings](../reference/reaching-a-host.md#the-inventory), so that it reads the file as root.
See [what a replaced file keeps](../reference/kinds/files.md#what-a-replaced-file-keeps).

### `there is no package … in the host's repositories` {#no-package}

```
  x package htop                                    cannot be planned: there is
    no package `htop` in the host's repositories
```

The name differs between distributions, or the package is in a repository the host does not have.

- Look for the name the host's distribution uses.
- If the package needs another repository, declare it before the package, with
  [`aptRepository` or `rpmRepository`](../reference/kinds/system-packages.md#aptrepository-and-rpmrepository).
- On Arch Linux only `upgrade "full"` refreshes the index: declare one
  [before the package](../reference/kinds/system-packages.md#packages-on-arch-linux).

``there is no version `2.6.0` of package `caddy` in the host's repositories`` is the same for an exact
`version`. Name one the repositories hold.

### `command could not be run (status 127)` {#guard}

```
  x command join                                    cannot be planned: the
    `unless` command could not be run (status 127): /bin/sh: 1: consul: not
    found
```

The program a guard runs is not on the host, and nothing earlier in the order may install it. Declare
the `package` that has it before this resource. The plan then shows `(consul is not installed yet)`,
and the guard runs at its turn in the apply. See
[guards](../reference/kinds/_index.md#guards-on-every-resource).

### `the vault … cannot be opened` {#vault}

```
error[E0252]: the vault `secrets.vault` cannot be opened: the passphrase is
wrong, or the file was changed
```

`the passphrase is wrong, or the file was changed`
: The passphrase is not this vault's, or the file was edited or damaged. Try `fettle vault view` with the same options. If the passphrase is right, restore the file from git.

`the vault passphrase command … failed`
: The command given with `--vault-password-command` exited with an error. Run it by itself in the same shell.

`cannot read the terminal: there is no terminal`
: No passphrase was given, and there is no one to ask, as in cron or CI. Pass `--vault-password-file` or `--vault-password-command`, or set `FETTLE_VAULT_PASSWORD`.

The first source given is the one used, in the order
[the passphrase](../reference/vault.md#the-passphrase) lists. The codes are
[E0252](../reference/errors.md#e0252) and, when a host is planned,
[E0323](../reference/errors.md#e0323). A vault that opens but lacks the name is
[E0251](../reference/errors.md#e0251).

### `the program cannot be evaluated for it` {#not-evaluated}

The program is correct as written, and has an error with this host's facts, such as an `assert` that
does not hold. The error is printed above the plan with its code: look that up in
[error codes](../reference/errors.md).

### A command is in every plan {#every-plan}

A `command` marked `!` runs on every apply, because it says `always = true`. fettle cannot see what a
script does, so say when it is done instead, with `creates`, `removes`, `unless` or `onlyIf`.
See [command](../reference/kinds/commands.md#command).

One that has a guard and still comes back as `>` has not met it: the file `creates` names is not made,
or the `unless` command still fails after a run. Try the guard on the host with
[`fettle run`](../reference/command-line.md#run).

## Applying {#applying}

The end of an apply lists each failure with where the resource is declared, the command, how it
ended and its error output.

### `a command failed` {#command-failed}

```
failed: web1 command migrate (site.fettle:8:3): a command failed
  command: /srv/app/bin/migrate
  exited with status 3
  | no such table: users
```

The lines after `|` are the command's own, and the cause is there. For a `file` the command reads
`write /etc/…`, and the lines may be those of its `validate`: the new content was refused, and the
file on the host is as it was. A command that handles a secret shows none of its output, so run it by
hand on the host to see why it fails.

A command that succeeds with a status other than 0 is listed in `okStatus`; see
[command](../reference/kinds/commands.md#command). One that fails for a passing reason can be tried
again with [`retries`](../reference/kinds/_index.md#retries-and-delay).

### `skipped` {#skipped}

```
skipped: web1 service nginx: reload: `file /etc/nginx/nginx.conf` did not
apply; it stays pending
```

What is skipped depends on something that failed. Fix that resource and apply again. An action that
`stays pending` is recorded on the host and runs on the next apply. See
[when something fails](../how-fettle-works/_index.md#failure).

### `it did not converge` {#converge}

```
failed: web1 replaceInFile /etc/app.ini (site.fettle:9:3): it did not converge:
1 match replaced
```

The change ran without an error, and the resource still differs from the program. The text after the
colon is what still differs.

- **Two resources undo each other**, such as an `iniSetting` and a `replaceInFile` on the same line.
  Keep one.
- **Another program on the host rewrites the setting.** Change it there, or stop declaring it.
- **For a [custom kind](../reference/custom-kinds.md#planning-and-applying)**, `apply` does not bring
  about what `ok` tests.

### `another fettle apply holds its lock` {#apply-lock}

```
fettle: waiting for another fettle apply on web1 (ctl1, pid 4242, since
2026-12-17T10:00:00Z, for web1), at most 10m…
```

Only one apply works on a host at a time, and the second waits, for ten minutes unless
`--host-timeout` makes that shorter. The brackets name the machine, process and start of the one that
holds the lock. There is never a lock file to remove. What to do depends on what the line says:

| `waiting for …` | What to do |
|---|---|
| `another fettle apply` | Let it end, or stop it on the machine named. It may be waiting at its `Apply this plan?` question. |
| `the lock on web1 of a fettle apply that no longer answers` | Nothing: that machine sleeps or is offline, and the host lets its lock go within a minute, or when its step ends. |
| `a step that another fettle apply left at work` | Wait for the step. If it is longer than the wait, apply again once it has ended. Its `timeout` ends it at the latest, unless it is a package manager's. |
| `a step on web1 whose input stopped coming` | Nothing: the host ends the step after three minutes. |
| `a step of this run …`, or `the lock on web1, which an earlier connection of this run holds` | Nothing: the run lost its connection, connected again, and waits for what it had begun itself. |
| `… for web2, the same machine` | The inventory names one machine twice, and the run waits for itself. Take one of the two out of the run. |

If the wait was not long enough, the host is not applied, and its line says the same in other words:
`did not let it go in 10m`, `was still running after 10m`, or `was still at work on it after 10m`. See
[one apply at a time](../reference/plan-and-apply.md#one-apply-at-a-time).

### `this run lost its lock on the host for a time` {#lock-lost}

Your machine slept or was offline for more than a minute in the middle of an apply, and another apply
worked on the host meanwhile. What this run planned may no longer hold, so it stopped there. Apply
again: the new plan shows what is left to do.

### `its apply lock cannot be taken` {#no-lock}

```
its apply lock cannot be taken: neither `flock` (util-linux, or busybox's
applet) nor a `lockf` that locks an open file (in the base system since FreeBSD
13.3 and 14.1) is installed on it
```

The host lacks the program that holds the lock. Install util-linux on a Linux host, and upgrade a
FreeBSD host older than the releases named.

### The package manager is locked {#package-lock}

A package fails after some minutes, and the error output is the package manager's message about its
own lock. Another process, often unattended-upgrades on a new host, held it all that time. A line
`web1  locked  …` earlier in the apply [names it](/reference/kinds/system-packages/#the-package-managers-lock),
except on Arch Linux and FreeBSD.

fettle waits for half the resource's `timeout`, which is five minutes by default. Give it longer:

```fettle
package "nginx"
  timeout = 30m
```

A pacman that was killed leaves `/var/lib/pacman/db.lck` behind. Make sure no pacman is running, then
remove the file.

### `it ran longer than its timeout` {#timeout}

```
timed out: web1 command import (site.fettle:14:3): it ran longer than its
timeout, 10m, so it was ended
  command: /srv/app/bin/import
```

A change has ten minutes by default, and an `upgrade` an hour. The step was ended on the host with
everything it started, and the rest of the host is skipped. Set a longer limit, such as
`timeout = 1h`, and apply again.

| The message goes on | What it means |
|---|---|
| `so it was ended` | Nothing of the step runs any more. |
| `and the host, which could not be reached, ends it by itself` | The network was gone as well. The host ends the step all the same. |
| `its package manager is left to finish on the host …` | A `package` or an `upgrade` is not killed half way. The next apply waits for it. |
| `and it could not be ended on the host` | Look for the process on the host before you apply again. |

`it ran longer than --host-timeout` is the limit on the whole host, waits and reboots included. Raise
the option, or leave it out. See
[a step past its timeout](../reference/plan-and-apply.md#timeouts).

### `waiting up to … for the host to come back` {#away}

```
web1  away    ssh deploy@203.0.113.10:22: cannot connect: cannot connect to
  203.0.113.10:22: connection refused; waiting up to 10m more for the host to
  come back
```

The host went away in the middle of the apply. fettle goes on by itself once it is back, and there is
nothing to do unless it stays away: then look at the host's console. `Ctrl-C` ends the wait, and the
next apply does the rest.

`the login was refused and is tried again` in this line is usual while a host starts, since it lets
nobody but root in until then. If it stays, log in by hand to see why.

If the line `restart the host restarted while fettle was at work on …` follows, the host did not only
lose its network. It is planned again, and the new plan is applied without another question. If you did
not restart it, look in its log for the reason. See
[a host that restarts during an apply](../reference/plan-and-apply.md#restarted).

### `how it ended is not known` {#unknown-end}

```
the connection was lost while it ran, so how it ended is not known, and fettle
does not run it again by itself
```

The connection was lost while a `command`, or a kind you declare, was at work, and the host could not
say afterwards how it ended. The command may have done its work, in part or whole. Look at the host,
then apply again. With `creates`, `unless` or `onlyIf` the next plan finds out by itself.

### `it did not hold within` {#wait-for}

```
failed: web1 waitFor port 5432 (site.fettle:4:1): it did not hold within 5m:
nothing took a connection on 127.0.0.1 port 5432
```

A `waitFor` gave up, and the host stops there. The end of the message is what the last try saw.

| The message ends | Look at |
|---|---|
| `nothing took a connection on …` | The service's log on the host, and the address it listens on. A `waitFor` tries `127.0.0.1` unless `address` says otherwise. |
| `status 503` or another status | The application's log. If the status is a right answer, list it in `status`. |
| `status 200, without "ok"` | The page itself: it lacks the text `contains` names. |
| `no such path` | What was to make the file. |

If the service only starts slowly, raise the `waitFor`'s `timeout`. See
[waitFor](../reference/kinds/commands.md#waitfor).

### `did not come back from its reboot` {#reboot}

```
timed out: web1 reboot if needed (site.fettle:4:3): web1 did not come back from
  its reboot within 10m: ssh deploy@web1:22: connection refused
```

The end of the message is the last try to connect. Look at the host's console. If it is only slow to
start, raise the `timeout` of the `reboot`. The next apply does not restart a host that has restarted
since. See [reboot](../reference/kinds/system.md#reboot).

### `it was not run: more hosts failed than the run allows` {#not-run}

`maxFailures` in a rollout, or `--max-failures`, stopped the run before this host. Nothing on it
changed. Fix the hosts that failed, then apply again. See
[rollouts](../reference/plan-and-apply.md#rollouts-failure-limits-and-timeouts).

### `not at a terminal; pass --yes to apply without asking` {#not-a-terminal}

`apply` asks before it changes anything, and in a script, cron or CI there is no one to answer. Pass
`--yes`. The plan is still printed.

## The command line {#command-line}

These stop a run before any host is reached.

``the inventory has no host or group `…` ``
: Targets are names from the inventory. If the word is the project's directory, give it with `--dir`.

`name the host to apply here with --host (one of …)`
: `--local` needs to know which host of the inventory this machine is: add `--host web1`.

``the program applies no role `…` ``
: `--only` and `--skip` take the names `fettle roles` prints.

See the [command line](../reference/command-line.md).
