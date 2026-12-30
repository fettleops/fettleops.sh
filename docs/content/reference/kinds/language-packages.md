---
title: Language packages
summary: Python environments and Node.js packages, venv, nodeModules and npmPackage.
weight: 40
---

## venv

- **Title:** path
- **Providers:** Python 3.8 or later with `venv`, and `pip`

A `venv` is a Python virtual environment at its path with what pip installs into it. List the
packages, each a name with the version you pin:

```fettle
package "python3-venv"

venv "/srv/app/venv"
  packages = ["gunicorn==23.0.0", "uvicorn[standard]", "django>=5,<6"]
  owner = "app"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `packages` | `[string]` | none | no | The packages pip installs, each a name with its extras and versions |
| `requirements` | `path` | none | no | A requirements file on the host, whose packages pip installs too |
| `python` | `string` | `"python3"` | no | The command or absolute path of the Python the environment is made with |
| `owner` | `string` | see [who runs pip](#who-runs-pip) | no | The owner of the environment, and the account pip runs as |
| `group` | `string` | as it is | no | The group of the whole environment |
| `present` | `bool` | `true` | no | `false` removes the environment |

With neither `packages` nor `requirements` the environment holds only what Python itself puts in it.

Or name the requirements file of the application, which lies on the host: in a checkout, or put
there by a `file`. The service restarts when anything in the environment changes:

```fettle
gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

val env = venv "/srv/app/venv"
  requirements = "/srv/app/requirements.txt"
  owner = "app"

service "app"
  on env -> restart
```

`packages` and `requirements` may both be set; pip resolves them together. The unit runs
`/srv/app/venv/bin/gunicorn`; nothing needs to be activated.

```text
 ~ venv /srv/app/venv gunicorn 22.0.0 -> 23.0.0, requirements.txt changed
 > service app restart (venv /srv/app/venv)
```

### What the plan compares

The environment's own Python reads what is installed, with no network.
Names, versions and extras compare as pip compares them: `Flask_Login` is `flask-login`, `1.0` is
`1.0.0`, and `uvicorn[standard]` is met once the packages of the extra are there. A requirement with
no version is met by any: pin versions, as a newer release on PyPI never shows in a plan. The plan
names at most five packages and counts the rest.

### When the requirements file changes

The environment keeps the SHA-256 of the file, and of those
it includes with `-r` and `-c`, in `.fettle`. Another hash installs again, and so does a listed
package that someone removed by hand. Lines that name a URL, a path or a git repository are
followed by that hash alone. A package no longer listed stays installed, as with
`pip install -r`; to start clean, remove the environment and apply again. When a checkout or a
file before the environment changes one of those files in the same run, the plan says the
environment changes, or `*` may change ([what a change brings along](../plan-and-apply.md#what-a-change-brings-along)).

### Who runs pip

Packages run code when they are installed, so pip runs as `owner`, to whom the
environment belongs. Without `owner` it is the account the environment belongs to already, or for
a new one the owner of the directory it is made in. Use `owner = "root"` for an environment its
service must not be able to change; pip then runs as root. The account must be able to read the
requirements file. A private index is set in that account's `~/.config/pip/pip.conf`, or for every
account in `/etc/pip.conf`; declare it as a `file`, with a password in it as a `secret`. pip's
cache is the account's, or a temporary directory for an account with no home of its own.

### The Python it is made with

`python` is the command or path of the Python to use (`python = "python3.12"`).
On Debian and Ubuntu it needs the package `python3-venv` (`python3.12-venv`), on the RHEL family and
Fedora `python3` (`python3.12`), on Alpine `python3`. A host without it cannot be planned unless a
package still to apply comes before, and the message names the package. Python 3.8 is the oldest a
`venv` takes: RHEL 8's `python3` is 3.6, so install `python3.12` there and name it.

The environment is made anew, with all its packages, when its Python is gone or is another version
than it was made with (after a release upgrade, say), or when `python` names another version:

```text
 ~ venv /srv/app/venv rebuild: its Python 3.11 is gone
```

An install that fails leaves the environment as pip left it. The next plan shows
`finish an interrupted install`, though the packages may look right.

A `venv` comes after the `package` of its Python, its `user` and `group`, the directory or
`gitCheckout` it lies in, and every resource that makes or edits the requirements file. The
directory above it must be there. A path that holds other files cannot be planned.
`present = false` removes the environment.

In `packages`, anything but a name with extras and versions is `E0550`; the same package twice is
`E0551`. URLs, paths, options and conditions belong in a requirements file.

### Where to put it under SELinux

On Fedora and the RHEL family, SELinux does not let systemd start
a program that lies under `/srv`: the service fails with `status=203/EXEC` and `Permission denied`.
Make the environment of a service under `/opt`, where programs may run. The application itself can
stay in `/srv`:

```fettle
val env = venv "/opt/app"
  requirements = "/srv/app/requirements.txt"
  owner = "app"
```

The unit then runs `/opt/app/bin/gunicorn`, with `WorkingDirectory=/srv/app`.

The host needs the package `findutils`, by which what pip installs is
[labelled](files.md#labels-under-selinux).

### Not into the system's Python

fettle has no field for that: pip would change the packages that
the system's own programs use. Debian 12, Ubuntu 23.04, Alpine 3.19 and later refuse it themselves
(`externally-managed-environment`). Install the distribution's package (`package "python3-requests"`), or
make a `venv`; a tool gets one of its own, with a `symlink` to its command:

```fettle
venv "/opt/httpie"
  packages = ["httpie==3.2.4"]

symlink "/usr/local/bin/http"
  target = "/opt/httpie/bin/http"
```

### Other Python tools

A `command` installs with Poetry or uv. This one runs when the checkout
changes:

```fettle
val app = gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

command "uv sync"
  run = cmd"runuser -u app -- uv sync --frozen --directory /srv/app"
  on app -> run
```

## nodeModules

- **Title:** the project's directory
- **Providers:** `npm ci`

`nodeModules` installs the dependencies of a Node.js project from its lock file, with `npm ci`. Its
title is the directory of the project:

```fettle
package "npm"

gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

val deps = nodeModules "/srv/app"
  dev = false
  owner = "app"

service "app"
  on deps -> restart
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `dev` | `bool` | `true` | no | Whether the development dependencies are installed too |
| `owner` | `string` | the owner of the project's directory | no | The owner of `node_modules`, and the account npm runs as |
| `present` | `bool` | `true` | no | `false` removes `node_modules` |

The lock file is `npm-shrinkwrap.json` if there is one, else `package-lock.json`. A project without
either cannot be planned: `npm install` writes the lock file, and you commit it. `dev = false`
leaves out the development dependencies.

npm runs when the lock file changes, when `dev` changes, when Node.js has another major version
(compiled packages are built for one), and when a direct dependency is missing or has another
version than the lock file's. The plan needs no network:

```text
 ~ nodeModules /srv/app express 4.21.2 -> 5.1.0, package-lock.json changed
```

A lock file or `package.json` that a checkout or a file before it changes in the same run shows the
install as a change, or `*` one that may happen
([what a change brings along](../plan-and-apply.md#what-a-change-brings-along)).

`npm ci` empties `node_modules` first and installs everything again, so an application that is
running may miss files meanwhile. What it installed is recorded in `node_modules/.fettle`. The
record is gone while npm works, so an install that failed is found by the next plan.

npm runs the install scripts of the packages, so it runs as `owner`, or without one as the account
the project's directory belongs to. That account must be able to write to the directory. Its
`~/.npmrc` and the project's `.npmrc` name a private registry and its token.

A `nodeModules` comes after the `gitCheckout`, `archive` or `directory` of its project, any resource
that makes `package.json`, the lock file or `.npmrc`, its `user`, and the package that brings npm.
`present = false` removes `node_modules`.

Build the application with a `command` that the install starts:

```fettle
command "build the app"
  run = cmd"runuser -u app -- npm --prefix /srv/app run build"
  on deps -> run
```

### Yarn and pnpm

A `command` installs with them when the checkout changes:

```fettle
val app = gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

command "pnpm install"
  run = cmd"runuser -u app -- pnpm --dir /srv/app install --frozen-lockfile"
  on app -> run
```

## npmPackage

- **Title:** name
- **Providers:** `npm install --global`

An `npmPackage` is a command that npm installs for the whole host:

```fettle
package "npm"

npmPackage "pm2"
  version = "5.4.2"

npmPackage "@angular/cli"
  version = "latest"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `version` | `string` | none | no | One exact version, or `"latest"` for the newest in the registry |
| `present` | `bool` | `true` | no | `false` removes the package |

Without `version`, any version installed will do, and no network is needed to plan. An exact version
is compared with the one installed. For `latest` the plan asks the registry, so the plan shows the
version the apply installs; a registry that does not answer makes it one that cannot be planned. A
range or a tag (`^5.4.0`, `next`) is `E0554`, and a name npm does not take, or one with its version
in it (`pm2@5.4.2`), is `E0553`.

```text
 ~ npmPackage pm2 5.4.1 -> 5.4.2
```

It is installed under npm's global prefix (`/usr/local` on Debian, Ubuntu, the RHEL family and
Alpine) by the account fettle applies as, which is root with `become`. Install scripts of a global
package run on behalf of root: install only those you trust with the host. An npm that a version
manager such as nvm put in a user's home is not used, as it is not on the host's `PATH`.

An `npmPackage` comes after `package "npm"` and any package whose name begins with `nodejs`. An
install that was cut short is found by the next plan. `present = false` removes the package.

### Gems, Composer and others

A `command` with a guard installs what has no kind:

```fettle
command "bundler"
  run = cmd"gem install --no-document bundler -v 2.5.22"
  unless = cmd"gem list --installed --exact bundler --version 2.5.22"
```
