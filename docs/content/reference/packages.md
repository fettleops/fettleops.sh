---
title: Packages
summary: Using roles and kinds from other git repositories, fettle.hocon and fettle.sum, and the get, update and vendor commands.
weight: 60
---

A package is a git repository of fettle source, its versions its tags (`v1.2.0`); there is no
registry server. A project names the packages it uses in `fettle.hocon` at its root:

```hocon
dependencies {
  ufw { git = "github.com/fettleops/ufw", version = "1.2.0" }
  pg {
    git = "github.com/fettleops/postgresql"
    version = "2.0.1"
    name = "postgresql"
  }
}
```

A package is a top-level module named by its URL's last segment, or its `name`, and its directories
are modules under it:

```fettle
import ufw.{allow, firewall}
import postgresql.kinds.{pgRole}
```

## Commands

```
fettle get [<url>[@<version>]] [--dir d]
fettle update [<package>] [--dir d]
fettle vendor [--dir d]
```

- `fettle get <url>[@<version>]` adds a dependency, or sets its version (the newest tag when none is
  given), then records the chosen packages in `fettle.sum`. `fettle get` alone records what
  `fettle.hocon` names.
- `fettle update [<package>]` moves the dependencies, or the one named (by its name or URL), to
  their newest tags.
- `fettle vendor` copies the recorded packages into `vendor/`.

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

## What a package may do

A package's templates, `local(…)` files and `source` paths (relative to the package) are read inside
it, and a path that leaves it is refused; `private` declarations stay in their module. A package
declares no hosts and reads no vault: those are the project's, and secrets reach its roles as
parameters. A package is checked by the same checker as the project, and nothing in it runs on the
operator's machine.
