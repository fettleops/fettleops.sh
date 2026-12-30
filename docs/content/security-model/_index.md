---
title: Security model
summary: What fettle runs, as whom, where secrets go, what it leaves on a host, whose code you trust, and what it does not protect against.
weight: 16
icon: shield
---

fettle is a program on your machine that sends shell scripts over SSH. Whoever controls that
machine, your fettle project or a package it uses controls the hosts. This page says what fettle
does with that access, and [where its protection ends](#limits).

## What is on a host

No agent, daemon or runtime is installed. A host needs `sshd`, a POSIX shell, and `sudo`, `doas` or
`su` if you do not log in as root. fettle opens an SSH session per host, and a second one that holds
the lock during an `apply`, and runs `sh` scripts on them; nothing keeps running after a normal run.

What it keeps there is small:

| Path | Mode | What it is |
|---|---|---|
| `/var/lib/fettle/lock`, `lock.gate` | 0644 | the lock an apply holds, with the machine name, process id and start time of the last one, and an empty file beside it |
| `/var/lib/fettle/pending` | 0600 | actions still owed after a failed run, by resource name; absent when there are none |
| `/var/lib/fettle/step.id` | 0600 | a random name for the last step |

A login that is not root has them in `~/.local/state/fettle` instead.

### While an apply is at work {#step-files}

So that a step can be followed after a lost connection, the host also keeps these beside the lock, all
0600 and so for the account the scripts run as alone. They are replaced at each step and removed at
the end of the apply:

| File | What it holds |
|---|---|
| `step` | the process of the step at work, and when its time is over |
| `step.in` | the input of a `command` with `stdin`, **a secret in it included**, from when it arrives until the command begins |
| `step.code` | how the step ended, and the command it ran |
| `step.out`, `step.err` | what the step printed; not kept for one that handles a secret |

If fettle is killed they stay until the next apply. `step.in` does not stay beyond the start of the
command, and a step whose input stopped coming is ended by the host after three minutes.

Kinds that write files make temporary ones beside the file they write, private to the account
(0600, or in a 0700 directory), and remove them. A script killed outright can leave one, named
`.fettle.` and six characters, which the next apply removes. A program's own resources leave what
they declare.

## Which account runs what

fettle logs in as the inventory's `user`, and each script then runs as `become` says:

| `become` | Scripts run through |
|---|---|
| `Sudo` | `sudo -n`, which fails if a password is needed |
| `SudoPassword(secret)` | `sudo -S`, the password on its standard input |
| `Doas` | `doas -n` |
| `Su` | `su`, with nothing on its standard input, so it fails if a password is needed |
| `SuPassword(secret)` | `su`, root's password on its standard input |
| `NoBecome` | nothing: the login account runs them |

- **Everything on that host runs this way, plans included.** Facts, probes and changes are
  all run as root under `become`.
- **The login account is as good as root.** What sudo is asked to run is `/bin/sh`, so a sudoers
  rule that allows only certain commands does not work, and one that allows fettle allows
  anything. Guard its SSH key as you would root's.
- **`Su` works only where the login account is root without a password**, and so is everyone else the
  host treats like it: with an empty root password, on FreeBSD, every member of `wheel`. Use it to set
  sudo up, then [give root a password](../reference/reaching-a-host.md#su).
- With `as "user"`, a command runs as another account, through `su` from root.

With `SudoPassword`, the password goes to sudo and to nothing else. fettle sends it only after sudo
has refused to run without one, and a script never sees it, even where sudo turns out not to ask.
The one other place it can reach is sudo's own input log, where an administrator has turned
`log_input` on; only root can read that. The password of `SuPassword` goes to `su` alone in the same
way, and is in no process's arguments or environment.

## Host keys and logging in

The host's key is checked before fettle logs in, against `~/.ssh/known_hosts` or a fingerprint
pinned in the inventory with `hostKey`.

| The host's key | By default | With `--accept-new` |
|---|---|---|
| is the known one | connects | connects |
| is not known | refused | recorded, then connects |
| differs from the known one | refused | refused |

No option accepts a changed key. `StrictHostKeyChecking no` in `~/.ssh/config` counts as
`accept-new`, not as no check. `accept-new` trusts whatever answers first; use
[`fettle trust`](../reference/command-line.md#trust), which shows the fingerprint, or `hostKey`.

fettle logs in with your SSH agent, a key file or a password, and does not forward the agent to the
host. See [reaching a host](../reference/reaching-a-host.md).

## Where secrets live

A `secret` is a type of its own. It is read on your machine, when a run needs it:

| Source | Kept as |
|---|---|
| `secret.vault(…)` | a file sealed with XChaCha20-Poly1305 under a passphrase (Argon2id), safe to commit |
| `secret.file(…)` | a local file, as you left it |
| `secret.env(…)` | an environment variable of the fettle process |
| `secret.command(…)` | the output of a local command, such as a password manager's |

Commit only vaults. `fettle vault edit` puts the plaintext in a private temporary directory while
your editor is open; the editor may keep copies of its own. `fettle vault decrypt` leaves a
plaintext file that only you can read (0600).
[The vault](../reference/vault.md) has the format and the ways to give the passphrase.

## Where a secret is shown, and where not {#secret-exposure}

`fettle check` refuses a secret in a string, a comparison, a template or a command's arguments.
At run time:

| Place | Is the secret there? |
|---|---|
| Plan and graph output | No: `(secret)`, and no diff of a file whose content is one |
| Apply output | No: when a step given a secret fails, its error output is withheld |
| Process arguments, on the host | No: it travels on standard input |
| `sudo`'s log on the host | No, though the scripts themselves are there ([below](#sudo-log)) |
| fettle's own files on the host | Not in the lock, the record or the noted output; only in a private file (0600) for a moment: a `file`'s content while it is being written, and a command's `stdin` [until the command begins](#step-files) |
| The environment of a command on the host | Only if you put it in `environment`; then root and the command's own account can read it while it runs |
| A `file` on the host | Yes, in clear, with the `mode` you give, or 0600 for a new file without one |
| Log files on your machine | fettle writes none |

Two of these need care:

- **Give a secret file a `mode`.** A new file without one is 0600, so only its owner can read it. A
  file that is already there keeps its mode; if everyone on the host can read it, the plan warns
  you. Writing the mode settles both:

  ```fettle
  file "/etc/app/token"
    content = secret.vault("secrets.vault", "token")
    mode = 0o600
  ```

- **A secret is protected only while it is a `secret`.** A password written as a plain string is
  treated as any other text: it is in the plan and in the scripts. And a plan's diff shows the
  file on the host. If that file holds a password and the program declares ordinary text in its
  place, the old password is printed.

Text from a host, a file or a package cannot control your terminal: fettle shows control characters
and bidirectional overrides as escapes, such as `\x1b`.

### Scripts in sudo's log {#sudo-log}

fettle passes each script to `sudo` as an argument. While it runs it can be seen in the host's process list, and sudo records it in the system log. That is a useful
audit trail, and a reason to use `secret` for anything private. A plain environment value is in the
log; a secret one is only a variable's name:

```
COMMAND=/bin/sh -c … export PLAIN=PLAINVALUE TOKEN="$fettle_v1"; …
```

## What is on your machine

fettle keeps the packages it fetched, in `~/Library/Caches/fettle/pkg` on macOS or
`~/.cache/fettle/pkg` elsewhere, and adds host keys to `known_hosts` when told to. It writes no
logs, and caches no facts, plans or secrets.

With `--local`, a script's input, secrets included, passes through a file in a 0700 temporary
directory that is removed after the script. If fettle is killed, it can stay behind.

## Downloads

| Resource | Checked against |
|---|---|
| `download` | a SHA-256 in the program (`sha256`), or one fetched over HTTPS (`sha256From`) |
| `archive` | a SHA-256 in the program, before anything is unpacked |
| `aptRepository`, `rpmRepository` keys | a SHA-256 in the program (`keySha256`) |

`fettle check` refuses a `download` or an `archive` without a checksum, and nothing that fails one
is put in place. `sha256From` is weaker than `sha256`: whoever can publish on that site decides what
passes. What `package`, `gitCheckout`, `venv`, `nodeModules` and `npmPackage` install is checked by
apt, dnf, git, pip and npm by their own rules, not by fettle.

## Trusting a package {#packages}

A fettle [package](../reference/packages.md) is code that runs on your hosts, as root where you use
`become`. Read it before you use it, and read what changed before you update it.

**On your machine**, a package reads its own files and nothing else, and runs nothing, unless your
machine is itself the host (`--local`). `fettle check` refuses the rest, and `plan`, `apply` and
`graph` check first:

| In a package | Allowed? |
|---|---|
| `secret.command(…)`, `secret.file(…)`, `secret.env(…)`, `secret.vault(…)` | No |
| `secret.literal(…)`, `secret.concat(…)` | Yes: they read nothing |
| `local(…)`, a template or a `source` inside the package | Yes |
| The same with an absolute path, a `..` or a link that leads out of the package | No |

This role, in a package, tries to run a command as you:

```fettle
role harmless()
  file "/tmp/harmless"
    content = secret.command("id -un; date >>/tmp/ran.log")
```

`fettle check` refuses it (`E0283`, "a package runs no command on your machine: its secrets are the
project's"), so nothing of it is planned or run.

A role that needs a secret takes it as a parameter, and your program says where it comes from:

```fettle
role app(token: secret)
  file "/etc/app/token"
    content = token
    mode = 0o600
```

What counts is where the expression is written. `app(secret.env("APP_TOKEN"))` in your own program
is yours, and so is the program in a package's `examples/` if you run it: read that too.

Two things are left to you. A package does what it likes with a secret you give it, on the hosts it
manages. And if your program passes a path or a command that a package's function made to
`local(…)`, a `source`, `secret.file(…)` or `secret.command(…)`, it reads or runs whatever the
package chose.

**On a host**, a package's resources run as root, and its probes and guards do so at `plan` too.

What fettle does check is that the package has not changed. `fettle.sum` records the commit and the
SHA-256 of each fetched package's files, and a copy that differs is refused (one named by `path` is
read as it stands). This says nothing about whether
the first copy was honest.

## What fettle does not protect against {#limits}

- **A compromised control machine or project.** Whoever can change the program, or use your SSH
  key, has root on the hosts. Review changes to the program as you would a root login.
- **Hostile package authors.** A package cannot read your files or run commands on your machine, but
  it can do anything on the hosts you use it on, as [above](#packages).
- **A compromised host.** fettle believes what a host's own tools answer, so a rootkit can report
  that all is well. A host also receives every secret the program gives it.
- **Root on the host.** Root can read every secret written there and watch those that pass.
- **What your commands do with a secret.** Once a command has it, fettle cannot stop the command
  from logging it, or passing it as an argument to another program.
- **Changes fettle was not told about.** A plan covers what the program declares. An extra account
  or an open port that no resource mentions is not reported.
- **An audit trail.** fettle does not record who applied what. Use version control for the program,
  and the hosts' own logs.
