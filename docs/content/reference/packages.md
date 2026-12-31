---
title: Packages
summary: Using roles and kinds from other git repositories, fettle.hocon and fettle.sum, and the get, update and vendor commands.
weight: 60
---

A package is a git repository of fettle source, its versions its tags (`v1.2.0`); there is no
registry server. A project names the packages it uses in `fettle.hocon` at its root:

```hocon
dependencies {
  ufw { git = "github.com/fettleops/ufw", version = "0.1.1" }
  pg {
    git = "github.com/fettleops/postgresql"
    version = "0.2.0"
    name = "postgresql"
  }
}
```

A package is a top-level module, and its directories are modules under it:

```fettle
import ufw.{allow, firewall}
import postgresql.kinds.{pgRole}
```

Its name is the first of these that is given:

1. the `name` of its entry in `dependencies`;
2. the `name` the package gives itself, in the [`package` block](#the-package-block) of its own
   `fettle.hocon`;
3. the last segment of its URL.

`fettle get` prints the name each package is imported by, before its URL and version. A name is
letters, digits and `_`, does not start with a digit, and is not a reserved word. A package has one
name in a project, and no two packages share one.

## Packages by fettle's authors {#our-packages}

Each has a README and an example project, and needs fettle 0.0.8 or later:

| Package | Version | What it manages |
|---|---|---|
| [`caddy`](https://github.com/fettleops/caddy) | 0.1.0 | The Caddy web server: sites, routes, certificates, error and maintenance pages |
| [`docker`](https://github.com/fettleops/docker) | 0.1.0 | Docker: the engine, images, containers, networks, volumes, Compose |
| [`firewalld`](https://github.com/fettleops/firewalld) | 0.1.0 | firewalld: zones, services, ports, rich rules, forwarding |
| [`mysql`](https://github.com/fettleops/mysql) | 0.1.0 | MySQL and MariaDB: the server, its settings, users, databases, grants |
| [`postgresql`](https://github.com/fettleops/postgresql) | 0.2.0 | PostgreSQL: the server, its settings and `pg_hba.conf`, roles, databases, extensions |
| [`ufw`](https://github.com/fettleops/ufw) | 0.1.1 | The ufw firewall: rules, default policies, IPv6 |

## The package block

A `package` block says what a project or a package is, and which fettle it needs. The block and each
of its fields are optional:

```hocon
package {
  name = "postgresql"
  description = "PostgreSQL server, roles and databases"
  license = "ISC"
  fettle = "0.0.8"
}
```

| Field | Meaning |
|---|---|
| `name` | The module name the package is imported by, when a dependency gives none |
| `description` | One line on what it is, for a package index |
| `license` | The license, such as an [SPDX identifier](https://spdx.org/licenses/) |
| `fettle` | The oldest fettle that can load it |

There is no `version` field: a package's version is its git tag. Any other field is an error.

### The oldest fettle

`fettle` is a minimum: that version and every later one will do, and there are no ranges or upper
limits. Set it when you use something a release added, so that an older fettle says to upgrade
instead of reporting the new syntax as a mistake:

```text
fettle: fettle.hocon:5: this project needs fettle 0.0.8 or later, and this is fe
ttle 0.0.7; upgrade fettle (`brew upgrade fettle`)
```

The project and every package it uses are checked, before any `.fettle` file is read. For a package
the message names it and what asked for it:

```text
fettle: the package `github.com/fettleops/postgresql` v0.2.0, needed by the proj
ect, needs fettle 0.0.8 or later, and this is fettle 0.0.7; upgrade fettle (`bre
w upgrade fettle`)
```

To stay on the older fettle, ask for an earlier version of the package with
`fettle get <url>@<version>`.

A fettle built from source between two releases counts as the last release. fettle 0.0.6 and earlier
do not know the `package` block and refuse a `fettle.hocon` that has one.

## Commands

```
fettle get [<url>[@<version>]] [--dir d]
fettle update [<package>] [--dir d]
fettle vendor [--dir d]
```

- `fettle get <url>[@<version>]` adds a dependency, or sets its version (the newest tag when none is
  given), then records the chosen packages in `fettle.sum`. `fettle get` alone records what
  `fettle.hocon` names. The rest of `fettle.hocon`, comments included, stays as you wrote it.
- `fettle update [<package>]` moves the dependencies, or the one named (by its name or URL), to
  their newest tags.
- `fettle vendor` copies the recorded packages into `vendor/`, each in a directory of its name.

Each works on the project in `--dir`, the current directory by default.

## Versions

Versions are chosen by minimum version selection, as Go chooses them: a package's own
`fettle.hocon` names what it needs, and of each package the latest version anything asks for is
used, never a newer one. A project holds one version of each package.

`fettle.sum` records each package's version, commit and the SHA-256 of its tree, and every load
checks the tree against it: a changed tree is an error, and so is a dependency the sum does not
record (run `fettle get`). Commit both files.

## Fetching and vendoring

Packages are fetched with the system's `git` into `~/Library/Caches/fettle/pkg` on macOS
(`$XDG_CACHE_HOME/fettle/pkg` elsewhere) and kept read-only. With a `vendor/`, loads read the
packages from there and fetch nothing, for offline machines and CI; each is still checked against
`fettle.sum`.

## A package on this disk: `path`

A dependency can name a package by its directory instead of its repository:

```hocon
dependencies {
  ufw { path = "../.." }
  tools { path = "/srv/fettle/tools", name = "kit" }
}
```

The path is relative to the directory of the `fettle.hocon` that names it, or absolute, and the
directory is the package's root, holding its own `fettle.hocon`. A path dependency takes an optional
`name` and nothing else: no `git`, and no `version`, as it is the directory as it stands.

- It is read where it is, on every load, so an edit to it shows at once. It is not in
  `fettle.sum`, and diagnostics name its files `ufw@path/…`.
- The packages its own `fettle.hocon` names by `git` are chosen with the project's and recorded in
  the project's `fettle.sum`; run `fettle get` after changing them.
- `fettle get` lists it as `ufw /home/me/ufw (path)`. `fettle update` passes it by, and naming it
  is an error, as it has no version. `fettle vendor` does not copy it.
- The dependency's label is the package's own name: its `package.name`, or else its directory's
  name. A path that leads to another package is an error saying which package it found. Give a
  `name` to import it by another name.
- A package that others fetch by `git` cannot name anything by `path`, as the directory is on its
  author's disk and not on theirs. A project that reaches such a package is told which one.

A path that does not exist, a directory without a `fettle.hocon`, a path back to the project
itself, and packages that name each other by path in a circle are errors naming the line.

## A package's example

A directory below a project's root that holds a `fettle.hocon` is a project of its own, and the
project around it does not read it, as it does not read its `vendor/`. So a package can carry a
working example of itself, hosts and all:

```
ufw/
  fettle.hocon          package { name = "ufw" }
  main.fettle
  kinds/
  examples/web/
    fettle.hocon        dependencies { ufw { path = "../.." } }
    inventory.fettle    group web, apply web -> …
```

`fettle check` in `ufw/` [checks the package](#checking-a-package); `fettle check` in `examples/web/` checks the example
against the package as it stands. A project that fetches `ufw` by `git` reads the package's files
and not the example. `fettle fmt` on a directory formats the projects below it too, but no
project's `vendor/`.

## What a package may do

A package's templates, `local(…)` files and `source` paths are read inside it, relative to the
package whatever program uses it, and a path or a link that leaves it is refused; `private` declarations stay in their module. A
package declares no hosts: those are the project's. A package is checked by the same checker as the
project.

A package reads none of your secrets either. `secret.vault`, `secret.command`, `secret.file` and
`secret.env` in a package's files are an error at `fettle check` (`E0283`); `secret.literal` and
`secret.concat` are allowed. A role that needs a secret takes a parameter of type `secret`, and the
program that uses the package fills it:

```fettle
import app.{app}

apply web -> app(secret.vault("secrets.vault", "appToken"))
```

The program in a package's `examples/` is a project of its own and may use them all.

### Checking a package {#checking-a-package}

`fettle check` in a package's own directory holds it to these rules, as a project that uses it does.
It takes the directory for a package when its `fettle.hocon` has a `package` block with a field in it
and none of its files declares a `group`; an error then says so in a note. A project that has a
`package` block and no hosts yet is taken for a package until you write its first `group`.

With a `name` in the block and a `group`, the directory may be either. It is checked as a project,
with a warning (`E0158`): move a package's hosts to a project of its own, such as `examples/web/`, or
remove a project's `name`.

On your hosts a package can do anything a program can. Read it before you use it; see
[trusting a package](../security-model/_index.md#packages).
