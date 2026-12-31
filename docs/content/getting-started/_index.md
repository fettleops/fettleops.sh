---
title: Getting started
summary: Install fettle, write a program for one host, check it, plan it, apply it.
weight: 10
icon: rocket
---

## Install

On macOS with Apple silicon, install fettle with Homebrew:

```sh
brew install fettleops/tap/fettle
fettle --version
```

The binary links only the system libraries.

When you upgrade, [Versions](../reference/versions.md) says what is new and what may need a change in
your programs.

### What a host needs

Nothing is installed on the machines fettle manages. Each needs:

- `sshd`, and an account you can log in to with a key;
- a POSIX shell;
- `sudo` without a password for that account, for changes that need root. With a password, or with
  doas or su, see [running as root](../reference/reaching-a-host.md#running-as-root-become).

[Supported systems](../reference/supported-systems.md) lists the distributions fettle is tested on.

### Building from source

fettle is written in [Avin](https://avinlang.dev/), so building needs the Avin compiler, and it
links libssh2 and libsodium statically, so building needs those too (running the binary needs
neither):

```sh
brew install avin-lang/tap/avin
brew install libssh2 libsodium
git clone https://github.com/fettleops/fettle
cd fettle
avin build . -o fettle
./fettle --version
```

`avin build . -o fettle` writes the binary `fettle` into the clone (without `-o` it goes to
`.avin/bin/fettle`); put it on your `PATH`.

## A first program

A project is a directory of `.fettle` files. Make one with a single file, `site.fettle`:

```fettle
connect all
  user = "deploy"
  become = Sudo

group web
  host web1 at "203.0.113.10"

apply web -> motd("Managed by fettle. Local changes are overwritten.")

role motd(message: string)
  file "/etc/motd"
    content = "$message\n"
    mode = 0o644
```

- `connect all` says how every host is reached: log in as `deploy` over SSH, and run as root
  through `sudo -n`.
- `group web` holds one host, `web1`, at an address. `host` lines always sit in a group.
- `apply web -> motd(…)` binds the role `motd` to every host of `web`.
- The role declares one resource: the file `/etc/motd`, with its content and mode.

The address and the user are yours to change; the login uses your SSH agent or your usual keys
(see [reaching a host](/reference/reaching-a-host/)).

## Check

```sh
fettle check
```

`check` parses and type-checks every file of the project in the current directory, without
connecting to anything. A clean check prints one line and exits 0:

```
checked .: 1 file, 1 host
```

A mistake is reported at its line, with what was expected. Writing the mode as a string,
`mode = "0644"`, gives:

```
error[E0207]: the field `mode` of `file` is a `mode`, but this is a `string`
  --> site.fettle:13:12
   |
13 |     mode = "0644"
   |            ^^^^^^ a string
   |
help: a mode is written as an octal literal: `mode = 0o600`
```

## Trust the host's key

Host keys are checked strictly against `~/.ssh/known_hosts`. If you have not logged in to the host
before, record its key first:

```sh
fettle trust web1
```

It shows the key's fingerprint and records it once you confirm. A host you have already reached
with `ssh` is in the file, and fettle checks the key `ssh` recorded, so it needs no `fettle trust`.

## Plan

```sh
fettle plan web
```

`plan` connects to each host of `web`, gathers its facts, evaluates the program for it, probes
every resource, and prints what would change:

```
web1 (debian 12, arm64)
  ~ file /etc/motd
      @@ -1,7 +1 @@
      -
      -The programs included with the Debian GNU/Linux system are free software;
      -the exact distribution terms for each program are described in the
      -individual files in /usr/share/doc/*/copyright.
      -
      -Debian GNU/Linux comes with ABSOLUTELY NO WARRANTY, to the extent
      -permitted by applicable law.
      +Managed by fettle. Local changes are overwritten.

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 0 actions.
```

`~` marks a change, with the lines that differ; a file that is not there yet is marked `+`. The
command exits 2 because something would change; once the host matches, it exits 0. Nothing on the host
is changed by a plan.

## Apply

```sh
fettle apply web
```

`apply` prints the same plan, asks once whether to go ahead (`--yes` answers for you, and is
required away from a terminal), then changes each resource, probing it again before and after to
verify it:

```
web1  changed file /etc/motd
web1  [1/1]  changed 1
web1: done in 0 s. 1 changed, 0 failed, 0 unreachable.
```

Run `fettle plan web` again and it reports nothing to change:

```
web1 (debian 12, arm64)
  no changes

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions.
```

If a step gives an error instead, look for its message in
[troubleshooting](../troubleshooting/_index.md).

[= tip =]
`fettle plan --local` tries a program on your own machine without SSH. It plans the one host of the
inventory against this machine's facts.
[= /tip =]

## Editor support

fettle's repository holds TextMate grammars for syntax highlighting in
[`grammars/`](https://github.com/fettleops/fettle/tree/dev/grammars):
`fettle.tmLanguage.json` (scope `source.fettle`) for `.fettle` files, and
`fettle-template.tmLanguage.json` (scope `text.fettle-template`) for templates, whose `${…}` holes
and directive lines embed `source.fettle`. Any editor or highlighter that reads TextMate grammars
takes them as they are; this site highlights its examples with them.

## Next

[How fettle works](../how-fettle-works/_index.md) explains what happens in a plan and an apply, and
the [security model](../security-model/_index.md) what fettle does with your access. The
[examples](../examples/_index.md) are whole programs for a real server. If you know Ansible,
[coming from Ansible](../coming-from-ansible/_index.md) maps its terms to fettle's.

The [command line](/reference/command-line/) lists every command. [Resource
kinds](/reference/kinds/) says what each kind manages, and [plan and apply](/reference/plan-and-apply/)
how a run orders and applies resources.
