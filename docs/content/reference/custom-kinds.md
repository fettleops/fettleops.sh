---
title: Custom kinds
summary: Declaring a resource kind of your own with kind, its probe, ok, apply and show, exists and remove, actions, and the values it works out.
weight: 35
---

A program declares a resource kind of its own with `kind` where no
[built-in kind](/reference/kinds/) covers the thing to manage:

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
required unless they have a default. Every resource of the kind also takes the fields
[every kind takes](/reference/kinds/#fields-every-kind-takes) (`timeout`, `retries`, `delay`,
`unless`, `onlyIf` and `mayFail`) and `after`, and may be the source of another resource's `on … -> action`. A reference to one
(`val g = gitConfig "…"`) reads its parameters as fields (`g.value`). As on every resource, `unless` and
`onlyIf` take no `.stdin(…)` ([E0432](/reference/errors/#e0432)).

A parameter may share a kind's name, as the built-in `user`'s `group` field shares the kind
`group`'s: a kind is named only before a resource's title, where no value stands, so
`kind container(name: string, image: string)` beside `kind image(name: string)` is clear. The same
holds for a role's parameter and any `val`. Every other top-level name, a role's, a function's, a
type's or a module's `val`, still cannot be taken ([E0246](errors.md#e0246)).

### Parameters that identify a resource

A resource of a kind is identified by its title, so declaring one title twice on a host is one
resource, and an error where the two declarations differ. Where one title stands for several
things, write `key` before the parameters that tell them apart:

```fettle
kind pgExtension(name: string, key database: string)
  val query = "SELECT 1 FROM pg_extension WHERE extname = '$name'"
  probe = cmd("psql", "-d", database, "-tAc", query)
  ok = probe.stdout.trim() == "1"
  apply = cmd("psql", "-d", database, "-c", "CREATE EXTENSION \"$name\"")
  show = "create the extension"

role db()
  pgExtension "pgcrypto"
    database = "app"
  pgExtension "pgcrypto"
    database = "reports"
```

These are two resources, each named by its title and its `key` parameters:

```text
  ~ pgExtension pgcrypto database=app               create the extension
  ~ pgExtension pgcrypto database=reports           create the extension
```

Two declarations are one resource only when the title and every `key` parameter match. A `key`
parameter is a `string`, a `path` or an `int`, and may have a default, which a resource that leaves
it unset is identified by. The value is quoted in the name where it is empty or holds a space or a
quote (`database="my db"`). `on … -> action` and `after …` name such a resource by the `val` bound
to it (`val app = pgExtension "pgcrypto"`), which is that resource and no other of its title;
`--only "pgExtension pgcrypto"` selects every database's, and
`--only "pgExtension pgcrypto database=app"` one. A parameter may still be called `key`:
`key` marks a parameter only where its name follows.

### Parameters that name another resource

A parameter whose type is `ref` and a kind names a resource of that kind by its title. fettle
then orders the two resources as it orders a file and its directory:

```fettle
kind network(name: string)
  probe = cmd"docker network inspect $name"
  ok = probe.exit == 0
  exists = probe.exit == 0
  apply = cmd"docker network create $name"
  remove = cmd"docker network rm $name"
  show = "docker network create"

kind container(name: string, image: string, networks: [ref network] = [])
  probe = cmd"docker container inspect $name"
  ok = probe.exit == 0
  exists = probe.exit == 0
  apply = sh"""
    docker create --name $name $image &&
    for n in $networks; do docker network connect "$$n" $name; done &&
    docker start $name
    """
  remove = cmd"docker rm -f $name"
  show = "run $image"

role apps()
  container "c2"
    image = "nginx:1.27-alpine"
    networks = ["n2"]
  network "n2"
```

The value is the named resource's title, `networks = ["n2"]`, and inside the kind the parameter
is that title, a `string`, or a `[string]` for a list, so `sh"…"`, `cmd"…"` and `$name` use it
as any other string. The type may be `ref network`, a list `[ref network]` or optional
`ref network?`; the kind may be a built-in one (`ref user`, `ref directory`) or one the module
declares or imports.

The resource comes after every resource of the named kind and title on the host, whichever is
declared first: above, `network n2` is created before `container c2`. When both are declared
`present = false`, the order turns round as every removal's does: the container is removed
first, then the network it was on, so one `fettle apply` removes both. `fettle graph` shows the
edge:

```text
edges:
  network n2 -> container c2: its `networks` names it
```

A title the host does not declare is no error: the resource may exist outside the program, as
Docker's own `bridge` network does, and nothing is ordered. Where the named kind has `key`
parameters and several of its resources share the title, the resource comes after each of them.

`ref` is a type only in a kind's parameter ([E0336](errors.md#e0336); elsewhere write `string`), and must name a
resource kind ([E0335](errors.md#e0335)). A parameter may still be called `ref`.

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

Two more parts are optional, and read `probe` too:

| Part | What it is |
|---|---|
| `exists` | A `bool`: whether the resource is there at all, as declared or not |
| `remove` | The one `Command` that removes the resource; it needs `exists` |

`exists` lets the plan tell making from changing. `remove` lets a resource be declared
`present = false`, which every kind's resource may be, as a built-in's may:

```fettle
kind pgDatabase(name: string, owner: string)
  probe = cmd("psql", "-tAc", "SELECT datname FROM pg_database")
  val found = probe.stdout.split("\n").contains(name)
  ok = found
  exists = found
  apply = cmd"createdb --owner $owner $name"
  remove = cmd"dropdb $name"
  show = "owned by $owner"

role cleanup()
  pgDatabase "staging"
    owner = "app"
    present = false
```

A kind does not declare `present` itself ([E0370](errors.md#e0370): every kind's resource has it). `remove`
without `exists` is [E0371](errors.md#e0371), and `present = false` on a resource of a kind without `remove` is
[E0372](errors.md#e0372).

A kind whose `apply` makes directories may say which with a fifth part, `makes`, a `[path]` over the
parameters (`makes = [dir]`, `makes = ["/etc/$name"]`). A path the program creates in a missing
directory may then be left to a resource of the kind that comes before it, when an entry of its
`makes` is that directory or one below it (`mkdir -p` makes every directory on the way); see
[a path's directory](/reference/plan-and-apply/#a-paths-directory). A kind without `makes` is never
taken to make a directory.

### A service the probe needs

A kind whose probe can tell nothing until a service runs, as Docker's objects cannot while the
daemon is down, names that service with `needs`:

```fettle
kind dockerVolume(name: string)
  needs = service "docker"
  probe = cmd"docker volume inspect $name"
  ok = probe.exit == 0
  exists = probe.exit == 0
  apply = cmd"docker volume create $name"
  remove = cmd"docker volume rm $name"
  show = "create"
```

Each resource of the kind then comes after the host's `service "docker"`, wherever that is
declared. Where the plan starts the service, the resource waits for it instead of reading a
probe that could not answer:

```
web1 (ubuntu 26.04, amd64)
  ~ service docker                     start
  ~ dockerVolume data                  (waits for service docker to start)
```

At apply the resource is probed again once the service has started, and planned for real: one
run starts the daemon and makes the volume, and a second plans nothing. If the start fails, the
resource is skipped. A resource declared `present = false` waits the same way.

Where the service is already running, the resource plans from its probe as usual. Where the
program does not start it (no `running = true`, `running = false`, or a service the host does
not declare at all), the probe's own answer stands, a failure included; naming an undeclared
service is not an error. A restart a trigger fires does not make the resources wait: the
service is running when they are planned, and one restarted before a resource's turn has its
resource probed again then.

`needs` may name several services (`needs = service "docker", service "containerd"`). The
service's name is a string over the parameters, as `makes` is; it may not read `probe`.

## Planning and applying

Planning runs `probe` with every other probe, in one round trip, and marks the resource by what
its parts say:

| Declared | `exists` | `ok` | Plan | Applying runs |
|---|---|---|---|---|
| present | false | false | `+ kind title show`, to create | `apply` |
| present | true, or no `exists` | false | `~ kind title show`, to change | `apply` |
| present | — | true | nothing | nothing |
| `present = false` | true | — | `- kind title`, to remove | `remove` |
| `present = false` | false | — | nothing | nothing |

A resource declared `present = false` reads `exists` alone: `ok`, `apply` and `show` are not
worked out for it. After `apply` or `remove`, fettle probes again and fails the resource
(`did not converge: …`) if it is still not as declared, so `apply` must bring about what `ok` tests. A removed resource is ordered as a
built-in's removal is: after the resources kept, and before a resource it names with `ref`
when both go.

A probe that cannot run at all (status 126 or 127), or a part that stops (`fail`), leaves the
resource unplanned with that reason. The exception is a probe whose program a `package`, `command`
or `archive` before it, and still to apply, may install: it plans as
`~ ufwAllow OpenSSH (ufw is not installed yet)` and is probed again at apply, failing in the same
words if it still cannot run, or with ``ufw is not installed, and `package ufw` failed`` when the
package did. So `package "ufw"` declared above the resources of a kind that runs
`ufw` lets one run install it and use it. Write the probe as the program itself
(`cmd"ufw status"`), not as a pipe, whose status is its last program's and hides a missing first
one. A probe that runs a program by its path also waits for the `gitCheckout`, `file` or other
resource that brings that path. A `command`'s `unless` and `onlyIf` wait the same way.

## Users and secrets

`as "user"` runs `probe` and `apply` as that user through `su`, as it does a `command`'s, which needs
a root login.

A parameter may be a `secret`. It reaches `probe` and `apply` only on their standard input
(`.stdin(…)`), never an argument, `show` (a string) or the plan, and an `apply` handling one keeps
its error output out of reports. A probe given a secret can check it, so a kind need not run its
`apply` on every change of the vault:

```fettle
kind pgRole(name: string, password: secret)
  probe = cmd("pgcheck", name).stdin(password)
  ok = probe.exit == 0
  apply = cmd("pgsetpw", name).stdin(password)
  show = "set the password of $name"
```

Here `pgcheck` is a script on the host that logs in as `name` with the password it reads; the
resource is in sync when it can, and a replan after applying shows no change. The host's probe
script never holds the secret: it reads it from its own standard input, after the script, and
pipes it to the probe with the shell's built-in `printf`, so no process's arguments or environment
show it. Whatever the probe prints of it is written `(secret)` in the plan and in reports, and the
error output of a probe given a secret that cannot run is not shown.

## Declaring and importing

A kind is declared in a module and imported like a role (`import kinds.{gitConfig}`), `private`
keeping it in its module. Its name may not be a built-in kind's ([E0276](errors.md#e0276)) nor any other declaration's
in its module ([E0230](errors.md#e0230)). Two modules may each declare a kind of one name: each use gets its own
module's, and plans and `--only` name them with the module (`a.mark x`, `b.mark x`).

`fettle check` also refuses:

| Code | Mistake |
|---|---|
| [E0277](errors.md#e0277) | a part missing |
| [E0278](errors.md#e0278) | no such part |
| [E0279](errors.md#e0279) | no title, or one that is not a `string` or a `path` |
| [E0280](errors.md#e0280) | a parameter named `probe` or `timeout` |
| [E0332](errors.md#e0332) | a `key` parameter that is not a `string`, a `path` or an `int` |
| [E0333](errors.md#e0333) | `key` on the title, which identifies a resource already |
| [E0370](errors.md#e0370) | a parameter named `present`, which every kind's resource has |
| [E0371](errors.md#e0371) | `remove` without `exists` |
| [E0372](errors.md#e0372) | `present = false` on a resource of a kind without `remove` |
| [E0395](errors.md#e0395) | `needs` naming something other than a `service` |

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
declare is [E0214](errors.md#e0214), which lists those it does; one declared twice is [E0235](errors.md#e0235).

## Values in a kind

A `val` in the block names a value for the parts and actions after it, worked out for each resource
as the parts are. One may read `probe`'s result, directly or through another `val`; `ok`, `apply`
and `show` may then read it, but `probe`, `makes` and the actions, which run without a result, may
not ([E0304](errors.md#e0304)):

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

A `val` is seen only by the lines after it ([E0305](errors.md#e0305) names one used above it), shadows nothing (a
parameter, `probe`, another `val` or a module's name other than a kind's is [E0246](errors.md#e0246)), and takes no
part's name (`ok`,
`show`, `exists`, `remove`, `makes`, `needs`: [E0303](errors.md#e0303)). One never used is a warning ([W0216](errors.md#w0216)).
