---
title: Reaching a host
summary: The inventory, SSH, host keys, logging in, and running as root.
weight: 20
---

fettle installs nothing on a host: nothing runs there but `sshd`. fettle logs in over SSH from your
own machine and sends plain `sh` scripts.

## The inventory

Hosts are declared in groups; `connect` gives connection settings for a group (`all` is every
host), and a group or host overrides them:

```fettle
connect all
  user = "deploy"
  become = Sudo
  key = "~/.ssh/deploy_ed25519"

group web
  host web1 at "10.0.0.11"
  host web2 at "10.0.0.12"
    port = 2222
  rollout = Batches(size = 1, maxFailures = 0)

group db
  host db1 at "10.0.0.21"
    hostKey = "SHA256:Xo4kJtq1nE0b6yJ1p0hRk4n9Wq3rZt7yU2vB8cD5eF0"
    become = SudoPassword(secret.vault("secrets.vault", "dbSudo"))

group legacy
  host old1 at "10.0.0.31"
    become = Doas
  host old2 at "10.0.0.32"
    user = "root"
    become = NoBecome
```

The connection settings are `user`, `port`, `key`, `password`, `hostKey`, `become` and `rollout`
([rollouts](/reference/plan-and-apply/#rollouts-failure-limits-and-timeouts)). A `key` that is a
relative path is read relative to the project, wherever fettle is run from; an absolute path and a
path starting with `~/` are used as they are.

A group may also declare the type of its hosts' variables. The group gives defaults and each host
the rest; a host missing a field is an error of `fettle check` at the host's line:

```fettle
data WebVars(domain: string, workers: int = 4, canary: bool = false)

group web: WebVars
  workers = 8
  host web1 at "10.0.0.11"
    domain = "a.example.com"
  host web2 at "10.0.0.12"
    domain = "b.example.com"
    canary = true

apply web as h -> webServer(Site(h.vars.domain))
```

`apply <group> [as h] -> <roles>` binds roles to the group's hosts. Inside, `h.vars` has the group's
variable type, so `h.vars.domain` is checked. A host may be in several groups; each `apply` sees that
group's variables.

## The session

The SSH transport is [avin-lang/ssh](https://github.com/avin-lang/ssh) (libssh2), linked into
`fettle` statically with its OpenSSL.

- **One session per host**, every script an exec on it of `exec /bin/sh -c '<script>'`, never the
  login shell. A file reaches the host as bytes on the script's standard input. A script whose
  command would be over 32000 bytes (a plan of many resources probes them all in one script) is
  sent ahead of its input on standard input instead, read to its last byte before any of it runs.
- **`~/.ssh/config`** fills in what the inventory leaves out: `HostName`, `Port`, `User`,
  `IdentityFile`, `ProxyJump`, `ConnectTimeout` (else ten seconds), `ServerAliveInterval` (else
  30 s). `--ssh-config f` reads another file.

## Host keys

Host keys are strict, against `~/.ssh/known_hosts` (or the configuration's `UserKnownHostsFile`, or
`--known-hosts`). An inventory `hostKey = "SHA256:…"` pins the key and reads no file.
`fettle trust <host>` records a key the file does not list, after you confirm its fingerprint.
`--accept-new`, or `StrictHostKeyChecking accept-new` in the configuration, records a new host's key
during a run and still refuses a changed one.

[= warning =]
A changed key means that the host was reinstalled or that something else is answering at its address.
Find out which before removing the old key.
[= /warning =]

A host with several keys shows the one of the first type the client asks for. As `ssh` does,
fettle asks first for the types the file records for the host, so a host you reached with `ssh`,
which recorded its Ed25519 key, is checked by that key and needs no `fettle trust`. For a host the
file does not list, fettle asks for Ed25519, then ECDSA, then RSA, so `fettle trust` and
`--accept-new` record the key `ssh` would.

## Logging in

The SSH agent is tried first (unless `IdentitiesOnly yes`), then the inventory's `key`, then the
configuration's `IdentityFile`s (else `~/.ssh/id_ed25519`, `id_ecdsa`, `id_rsa`). A key under a
passphrase is tried again with `FETTLE_SSH_PASSPHRASE`, or one typed at the terminal. Then
`password`. If the inventory's `key` cannot be used, that is the error reported, and it says whether
no passphrase, an empty one or a wrong one was given. Through a `ProxyJump` the login is the
configuration's own: the agent, then key files without a passphrase.

## Running as root: become

| `become` | Runs scripts as root with |
|---|---|
| `Sudo` | `sudo -n` |
| `SudoPassword(secret)` | `sudo -k -S -p ''`, the password on standard input once sudo has refused to run without one; the script gets its own input, byte for byte, and never the password; the password is checked once first, alone |
| `Doas` | `doas -n` |
| `NoBecome` | nothing: scripts run as the login user |

A sudo or doas that refuses, wants a password, refuses the password, or wants a terminal
(`requiretty`) is an error saying which, never a failed script.

A connection's secrets (`password`, `SudoPassword`'s) are read as a run reads any secret. One from a
vault is read by `plan` and `apply`, which take the vault options, and refused by `facts` and
`trust`, which take none.

## login and user

In a program, `host.login` is the account fettle logs in as (the inventory's `user`, else the
configuration's `User`, else the local user), and `host.user` the account resources are applied as:
`root` under `become`. A role managing the login user's own keys takes `host.login`. With `--local`,
or with `NoBecome`, the two are the same. `fettle graph --facts` reads `login` from the inventory and
`~/.ssh/config` without connecting.

## When a host cannot be reached

A host that cannot be used does not stop the others. The line under its name begins with one of:

| Message | What happened |
|---|---|
| [`unreachable`](../troubleshooting/_index.md#unreachable) | No SSH connection was made: the name was not found, the connection was refused or timed out, or what answered is not SSH |
| [`its host key is not trusted`](../troubleshooting/_index.md#host-key) | The host's key is not known, changed, or is not the pinned one |
| [`the login was refused`](../troubleshooting/_index.md#login) | No key or password was accepted |
| [`its scripts cannot run as root`](../troubleshooting/_index.md#become) | sudo or doas refused |
| `the connection failed` | The session was lost after the login. [Run the command again](../how-fettle-works/_index.md#interrupted) |

[Troubleshooting](../troubleshooting/_index.md#reaching) says what to do about each.
