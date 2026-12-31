---
title: Downloads and checkouts
summary: The download, archive and gitCheckout resource kinds.
weight: 50
---

## download

- **Title:** path
- **Providers:** `curl` or `wget`; on FreeBSD also [`fetch`](#fetching-on-freebsd)

A `download` is one file fetched from `url` (`https`, `http`, `ftp` or `file`) to its path, and
checked against a SHA-256 before it takes the path's place:

```fettle
download "/usr/local/bin/caddy"
  url = "https://example.com/caddy-2.8.4-linux-amd64"
  sha256 = "…"
  mode = 0o755
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `url` | `string` | none | yes | Where the host fetches the file from: an `https`, `http`, `ftp` or `file` URL |
| `sha256` | `string` | none | this or `sha256From` | The SHA-256 the file must have, 64 hexadecimal digits in either case |
| `sha256From` | `string` | none | this or `sha256` | The `https://` URL of a checksum file to read the SHA-256 from |
| `owner` | `string` | as it is | no | The owner. A new file belongs to the account fettle applies as, root with `become` |
| `group` | `string` | as it is | no | The group. A new file has the group of the account fettle applies as |
| `mode` | `mode` | as it is | no | The permissions, in octal. A new file is 0644 |

It has no `present`: to remove the file, declare a `file` at its path with `present = false`.

The host fetches the file into a temporary one beside its path, hashes it, sets its `owner`, `group`
and `mode`, and only then moves it over the path, so a file whose hash does not match leaves the path
as it was. A file already there with the declared hash is not fetched again; one that is replaced
[keeps what the program does not declare](files.md#what-a-replaced-file-keeps). A `sha256` written
out as anything but 64 hexadecimal digits is `E0275` at `fettle check`, and a `url` of another scheme,
or with a space in it, `E0433`.

A release that publishes its checksums can be checked against them instead, with `sha256From`
naming the checksum file:

```fettle
role nodejs(version: string)
  download "/srv/dl/node-v$version-linux-x64.tar.xz"
    url = "https://nodejs.org/dist/v$version/node-v$version-linux-x64.tar.xz"
    sha256From = "https://nodejs.org/dist/v$version/SHASUMS256.txt"
```

fettle fetches the checksum file on the machine it runs on and reads the line for the download's
file name, the last segment of `url`'s path: `<hash>  <name>` or `<hash> *<name>`, as `sha256sum`
and `shasum` write them, the name matched by its last segment (`./dist/app.tar.gz` lists
`app.tar.gz`); a file holding only one hash is that hash. The host then checks the download against
it as against `sha256`, and the plan shows its first twelve digits and where it came from, `+
download /srv/dl/node-v22.12.0-linux-x64.tar.xz from https://…/node-v22.12.0-linux-x64.tar.xz
(sha256 9c4a8fd8a5f2 from https://…/SHASUMS256.txt)`.

A checksum file that cannot be fetched, has no line for the name, or lists the name with two
different hashes (`linux/amd64/app` and `linux/arm64/app`) stops the host's plan, naming the file:
a download is never fetched unchecked. Each checksum file is fetched once a run, and every host
reads the same copy. It is fetched at every plan, since a new release changes its line.

`sha256From` is an `https://` URL (`E0443` otherwise): it trusts the checksum site's TLS
certificate, and whoever can publish there, to say what the file must be. A `sha256` written in the
program pins the file itself and is the stronger form; `sha256From` suits a version that moves with
a variable. A download declares one of the two: neither is `E0245`, both `E0442`.

### A host without `curl` and `wget` {#no-fetcher}

A new Debian or Ubuntu host may have neither. Declare the package before the `download`, or before an
`archive` with a `url`:

```fettle
package "curl"

download "/usr/local/bin/caddy"
  url = "https://example.com/caddy-2.8.4-linux-amd64"
  sha256 = "48f60f55b0e40d678fbef87702f1319283b428ab7e317bc6e7e965a1fcb9c170"
```

While that package, or a `command` or an `archive` before the resource, is still to come, the resource
plans with `(curl or wget is not installed yet)` and is fetched at its turn in the same run. With
nothing before it that may bring one of the two, it cannot be planned: ``the host has neither `curl` nor
`wget` to fetch with``.

### Fetching on FreeBSD

A FreeBSD host with neither `curl` nor `wget` fetches a `download` or an `archive` with `fetch` from the
base system, so nothing needs to be installed first. A URL that `fetch` cannot take as the other two do
cannot be planned, and the plan says why:

- a user name or a password in the URL, which `fetch` would show in the process list;
- a `%` or `#` in an `ftp://` or `file://` URL;
- a host in letters other than ASCII, or an IPv6 address with a zone.

Install `curl` for those. Certificates are checked against the roots that `certctl` keeps in `/etc/ssl`.

## archive

- **Title:** path (the kept archive)
- **Providers:** `tar` with `gzip`, `xzcat` or `bzip2`, or `unzip`; `curl` or `wget` for a `url`, on
  FreeBSD also [`fetch`](#fetching-on-freebsd)

An `archive` is titled by where the archive is kept on the host; its format is that path's suffix
(`.tar.gz`/`.tgz`, `.tar.xz`/`.txz`, `.tar.bz2`/`.tbz2`/`.tbz`, `.tar`, `.zip`):

```fettle
archive "/srv/dl/app-1.2.tar.gz"
  url = "https://example.com/app-1.2.tar.gz"
  sha256 = "…"
  into = "/opt/app"
  creates = "/opt/app/bin/app"
  owner = "app"
  group = "app"
  stripComponents = 1
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `url` | `string` | none | this or `source` | Where the host fetches the archive from: an `https`, `http`, `ftp` or `file` URL |
| `source` | path | none | this or `url` | The archive as a [file of the project](files.md#files-of-the-project), uploaded to the host |
| `sha256` | `string` | none | yes | The SHA-256 the archive must have, 64 hexadecimal digits in either case |
| `into` | `path` | none | yes | The directory on the host it is unpacked into, made when it is missing |
| `creates` | `path` | none | no | A path the archive makes: while it is missing, the archive is unpacked again |
| `owner` | `string` | the archive's | no | The owner of everything unpacked |
| `group` | `string` | the archive's | no | The group of everything unpacked |
| `stripComponents` | `int` | `0` | no | How many leading path components to drop from each entry, 0 or more (`E0257`) |

The owners the archive records are kept only when fettle applies as root. Modes are the archive's; there
is no field for them. A kept archive that is new has mode 0644. An `archive` has no `present`.

`fettle check` refuses a title with another suffix (`E0434`), `url` beside `source` (`E0430`), and a
`url` or a `sha256` that a [`download`](#download) could not have.

The archive is fetched (or, with `source = "files/app-1.2.tar.gz"` in place of `url`, uploaded from
[the project](files.md#files-of-the-project)) beside its path, checked
against `sha256` before anything is unpacked, unpacked into `into` (made if missing), and only then
kept at its path, which is how a second apply knows there is nothing to do. A `source` whose SHA-256
is another cannot be planned. When `into` is empty or `creates` is missing it is unpacked again from
the kept archive, without fetching; a new `sha256` unpacks over the tree, and files the old archive left
stay. A host without the tool a format needs plans the archive with `(unzip is not installed yet)`,
and the apply stops naming the package. One without a program to fetch a `url` with waits for the
package [as a `download` does](#no-fetcher). A host with SELinux also needs
[`findutils`](files.md#labels-under-selinux).

`stripComponents` drops that many leading path components from every entry, as tar's
`--strip-components` does, for zip archives too: above, `app-1.2/bin/app` lands at
`/opt/app/bin/app`. `owner` and `group` are given to everything the archive unpacks, never to `into`
itself (a `directory` declares its owner) or to other files in it, and the archive comes after the
`user` and `group` they name. Either field, or a strip, unpacks through a scratch directory beside
`into`, so an account the host lacks, or a strip deeper than the archive, fails before `into` is
touched. Changing `owner`, `group` or `stripComponents` unpacks the kept archive again without
fetching it; a strip other than 0 is recorded in a file beside the kept archive, `<path>.unpacked`.

## gitCheckout

- **Title:** path
- **Providers:** `git`

A `gitCheckout` is a git working tree at one commit, pinned or followed:

```fettle
package "git"

gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  revision = "9fceb02d0ae598e95dc970b74767f19372d61af8"
  owner = "app"
  depth = 1
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `repo` | `string` | none | yes | The repository's URL, or its address for SSH (`git@github.com:example/app.git`) |
| `revision` | `string` | none | one of three | The commit to check out, by its full SHA-1 |
| `branch` | `string` | none | one of three | The branch to follow |
| `tag` | `string` | none | one of three | The tag to follow |
| `update` | `bool` | `true` | no | `false` leaves a checkout that is there at its commit |
| `owner` | `string` | as it is | no | The owner of the tree, and the account git runs as. Without it git runs as the account fettle applies as, root with `become` |
| `group` | `string` | as it is | no | The group of the whole tree |
| `depth` | `int` | none | no | How many commits of the history to fetch, 1 or more; without it, all of them |
| `present` | `bool` | `true` | no | `false` removes the checkout, when it holds no work of its own |

`revision` is the commit's full 40-digit SHA-1, so every run checks out the same tree; anything
else is `E0265` at `fettle check`. To follow a branch, write `branch` instead; a tag, `tag`.
Exactly one of the three is set (`E0245` for none, `E0440` for two), and a name git would not take
is `E0441`. A `repo` that is empty, holds a space or begins with `-` is `E0433`:

```fettle
val app = gitCheckout "/srv/app"
  repo = "https://github.com/example/app.git"
  branch = "main"
  owner = "app"

service "app"
  on app -> restart
```

The plan reads the branch or tag on the host, with `git ls-remote` run as the account git runs as,
so the host's network and deploy key answer it, and shows the commit it names (an annotated tag
peeled to its commit):

```text
 ~ gitCheckout /srv/app revision 9fceb02d0ae5 -> 4f2a8c1e7b3d (branch main)
 > service app restart (gitCheckout /srv/app)
```

The apply checks out that commit, never a newer one pushed after the plan read it; the next run
moves to that. A move is a change, so the checkout's triggers fire, and with the branch where it
was a second plan shows no change. A branch or tag the repository does not hold (one deleted
upstream), or a repository that cannot be read, cannot be planned, and the checkout stays as it
is. `update = false`, Ansible's `update: no`, makes a missing checkout and then leaves it at its
commit: the repository is not read again, and the checkout's files are its own; only `owner` and
`group` are still kept.

The plan shows a move as `revision <old> -> <new>`, followed by `(branch main)` or `(tag v1.4)` for
one followed.

A new checkout is fetched beside its path and moved there once checked out; an empty directory at
the path is used where it stands. The commit is checked out detached, recorded as
`refs/fettle/revision`, and fetched by its SHA-1, `depth` commits deep when declared (1 or more,
`E0266`); a server that will not give a commit by its SHA-1 is fetched from whole. A changed `repo`
sets `origin`'s URL.

fettle never discards work in a checkout: changed tracked files, or commits on HEAD that no
remote-tracking ref, tag or fettle's record holds, cannot be planned; untracked files stay.
`present = false` removes a checkout only when it holds no changed or untracked file, no commit of
its own on any branch and no stash. A path holding anything else — files, a file, a symlink —
cannot be planned.

With `owner` (and a root login), git runs as the owner, and `group` is given to the whole tree
after every change. A host without `git` cannot be planned unless a package still to apply comes
before the checkout; a checkout comes after a `package "git"` by itself, and after the directory of
its path or above it.

On a new host the owner is often made by the same run. The checkout comes after its `user`, and the
plan shows the commit as `?` and adds `(user not created yet)`, since the branch or tag is read as
that user; the apply reads it once the user is there.

An owner the host does not have, with nothing before the checkout still to apply that may make it (a
`user` of that name, another package than `git`, a `command`), cannot be planned.

When the checkout is at the new user's own home (`home = "/srv/app"`), that
home is made empty, without the files of `/etc/skel`, because fettle never checks out over files. A
home made earlier keeps its files, and the checkout is refused.

git never prompts, and fettle forwards no agent: a private repository is read with the owner's own
SSH key and `known_hosts`. Declare them as `file`s, the key a `secret`:

```fettle
user "app"
  home = "/var/lib/app"

directory "/var/lib/app/.ssh"
  owner = "app"
  mode = 0o700

file "/var/lib/app/.ssh/id_ed25519"
  content = secret.vault("secrets.vault", "deployKey")
  owner = "app"
  mode = 0o600

file "/var/lib/app/.ssh/known_hosts"
  source = "files/known_hosts"
  owner = "app"

gitCheckout "/srv/app"
  repo = "git@github.com:example/app.git"
  branch = "main"
  owner = "app"
```

A checkout comes after such files by itself: anything in the owner's `~/.ssh` but `authorized_keys`,
its `~/.gitconfig`, `~/.config/git/config`, `~/.git-credentials`, `~/.config/git/credentials` and
`~/.netrc`, and `/etc/ssh/ssh_known_hosts`. While one of them is still to apply and the repository
cannot be read without it, the plan shows `?` and names what it waits for (`is
not applied yet`). Keep them out of the checkout's own directory: a checkout whose path something
before it puts files in cannot be planned.
