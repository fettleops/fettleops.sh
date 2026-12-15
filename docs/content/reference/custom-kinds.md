---
title: Custom kinds
summary: Declaring a resource kind of your own with kind, its probe, ok, apply and show, actions, and the values it works out.
weight: 35
---

A program declares a resource kind of its own with `kind` where no
[built-in kind](/reference/plan-and-apply/#resource-kinds) covers the thing to manage:

```fettle
kind gitConfig(key: string, value: string)
  probe = cmd"git config --system --get $key"
  ok = probe.stdout.trim() == value
  apply = cmd"git config --system $key $value"
  show = "$key = ${probe.stdout.trim()} -> $value"

role tools()
  gitConfig "init.defaultBranch"
    value = "main"
```

## Parameters

The first parameter is the title, a `string` or a `path`; the others are the resource's fields,
required unless they have a default. Every resource of the kind also takes `timeout` and `after`,
and may be the source of another resource's `on … -> action`. A reference to one
(`val g = gitConfig "…"`) reads its parameters as fields (`g.value`).

## The parts

The block sets four parts, each once:

| Part | What it is |
|---|---|
| `probe` | The `Command` that reads the current state |
| `ok` | A `bool`: whether the resource is as declared |
| `apply` | The one `Command` that makes the change |
| `show` | The plan's line for the change, a string |

`ok` reads `probe`, what it printed (`probe.stdout`, `probe.stderr`, both strings) and its exit
status (`probe.exit`, an `int`, the kind's own to read). `ok`, `apply` and `show` read `probe`;
`probe` reads only the parameters, `host` and the module's values.

A kind whose `apply` makes directories may say which with a fifth part, `makes`, a `[path]` over the
parameters (`makes = [dir]`, `makes = ["/etc/$name"]`). A path the program creates in a missing
directory may then be left to a resource of the kind that comes before it, when an entry of its
`makes` is that directory or one below it (`mkdir -p` makes every directory on the way); see
[a path's directory](/reference/plan-and-apply/#a-path-s-directory). A kind without `makes` is never
taken to make a directory.

## Planning and applying

Planning runs `probe` with every other probe, in one round trip. Where `ok` holds, the resource is
in sync. Where it does not, the plan shows `~ kind title show`, and applying runs `apply`, probes
again, and fails the resource (`did not converge: …`) if `ok` is still false.

A probe that cannot run at all (status 126 or 127), or a part that stops (`fail`), leaves the
resource unplanned with that reason. The exception is a probe whose program a `package`, `command`
or `archive` before it, and still to apply, may install: it plans as
`~ ufwAllow OpenSSH (ufw is not installed yet)` and is probed again at apply, failing in the same
words if it still cannot run, or with ``ufw is not installed, and `package ufw` failed`` when the
package did. So `package "ufw"` declared above the resources of a kind that runs
`ufw` lets one run install it and use it. Write the probe as the program itself
(`cmd"ufw status"`), not as a pipe, whose status is its last program's and hides a missing first
one. A `command`'s `unless` and `onlyIf` wait the same way.

## Users and secrets

`as "user"` runs `probe` and `apply` as that user through `su`, as it does a `command`'s, which needs
a root login.

A parameter may be a `secret`. It reaches `apply` only on its standard input (`.stdin(…)`), never
`show` (a string) or the plan, and an `apply` handling one keeps its error output out of reports.
`probe` takes a string on standard input but never a secret, as its text becomes part of the host's
probe script.

## Declaring and importing

A kind is declared in a module and imported like a role (`import kinds.{gitConfig}`), `private`
keeping it in its module. Its name may not be a built-in kind's (E0276) nor any other declaration's
in its module (E0230). Two modules may each declare a kind of one name: each use gets its own
module's, and plans and `--only` name them with the module (`a.mark x`, `b.mark x`).

`fettle check` also refuses:

| Code | Mistake |
|---|---|
| E0277 | a part missing |
| E0278 | no such part |
| E0279 | no title, or one that is not a `string` or a `path` |
| E0280 | a parameter named `probe` or `timeout` |
| E0281 | a secret on `probe`'s standard input |

## Actions

A kind may declare actions that only a trigger runs, each `action name = command` over its
parameters, a secret only on standard input. `probe` is not in an action's scope, as an action runs
whatever the probe found. A resource of the kind names one as a built-in's action is named:

```fettle
kind appUser(name: string, password: secret)
  probe = cmd("appctl", "has-user", name)
  ok = probe.exit == 0
  apply = cmd("appctl", "add-user", name).stdin(password)
  show = "add $name"
  action rotate = cmd("appctl", "set-password", name).stdin(password)

role app(password: secret)
  val vault = file "/etc/app/vault.version"
    content = "7"
  appUser "app"
    password = password
    on vault -> rotate
```

The action runs once, after its resource, when a source changed, never on a plain apply. It is kept
in the host's pending record until it has run, as a service's `restart` is, and the plan shows it
as `> appUser app rotate (file /etc/app/vault.version)`. An `on` naming an action the kind does not
declare is E0214, which lists those it does; one declared twice is E0235.

## Values in a kind

A `val` in the block names a value for the parts and actions after it, worked out for each resource
as the parts are. One may read `probe`'s result, directly or through another `val`; `ok`, `apply`
and `show` may then read it, but `probe`, `makes` and the actions, which run without a result, may
not (E0304):

```fettle
kind firewalldService(name: string, allowed: bool = true)
  probe = cmd"firewall-cmd --permanent --query-service=$name"
  ok = (probe.exit == 0) == allowed
  val change =
    if allowed then "--add-service=$name"
    else "--remove-service=$name"
  apply = sh"""
    firewall-cmd $change &&
      firewall-cmd --permanent $change
    """
  show = if allowed then "allow $name" else "close $name"
```

A `val` is seen only by the lines after it (E0305 names one used above it), shadows nothing (a
parameter, `probe`, another `val` or a module's name is E0246), and takes no part's name (`ok`,
`show`, `makes`: E0303). One never used is a warning (W0216).
