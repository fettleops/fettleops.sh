---
title: The language
summary: Strings and interpolation, paths and strings, comments, lists and maps, functions as arguments, writing a value's type, JSON values, values over lines, optional values, naming a block's resources, modules and private, patterns and assert.
weight: 55
---

This page covers the parts of the language every program uses. The language is specified in full
in fettle's [design document](https://github.com/fettleops/fettle/blob/dev/docs/design.md).

## Strings and interpolation

Strings interpolate as Scala's do, in `"…"`, `"""…"""`, `sh"…"`, `cmd"…"` and
[templates](/reference/command-line/#templates) alike:

- `$name` interpolates a name: the longest run of letters, digits and `_` after the `$`, so
  `"$dir/app.conf"` and `"$name.service"` interpolate only `dir` and `name`.
- `${expr}` interpolates any expression: `"${site.domain}"`, `"${x}y"`.
- `$$` writes a `$`.

Any other `$` — `$1`, `$?`, `$(`, a `$` at the end — is [E0118](errors.md#e0118), whose help suggests `$$`, so a
shell's or nginx's `$` written by habit is caught rather than lost. `\$` is no escape. `fettle fmt`
writes `${name}` as `$name` wherever no name character follows it.

```fettle
role app(dir: path, name: string, domain: string)
  file "$dir/$name.conf"
    content = "server_name $domain;\nset $$upstream ${name.toLower()};\n"
```

A regex, `re"…"`, is the exception: there any other `$` is the regex's end anchor, and a backslash
is the regex's own (see [regular expressions](/reference/functions/#regular-expressions)).

In a command, `sh"…"` or `cmd"…"`, a list interpolated as a word of its own, outside any quotes,
gives each element a word, quoted as one interpolation is; anywhere else a list is [E0287](errors.md#e0287) (see
[command](/reference/plan-and-apply/#command)). In a plain string a list is [E0203](errors.md#e0203): write
`${xs.mkString(" ")}`.

### Paths and strings

A string may stand where a `path` is wanted, and a path where a `string` is: a path is its text
as a string parameter or field, beside a string in a list or with `+`, and in an interpolation, and
a `[path]` is a `[string]`. A path equals the string of its text. Where a path is wanted it stays
one, and two paths are joined with `pathJoin`, not `+`:

```fettle
role app(envFile: path, name: string)
  val args = ["--env-file", envFile]
  command "start"
    run = cmd("docker", "run", "--name", name, args, "nginx")
    always = true
```

`args` is a `[string]`.

### Text over lines

`"""…"""` text runs over lines; its closing quotes set the margin, so its lines may be indented with
the code. A quote inside it is text, and one may end it: in a run of four or more quotes the last
three close the text. So a one-line `"""…"""` is the way to write quotes without `\"`:

```fettle
val periodic = """APT::Periodic::Update-Package-Lists "1";"""
val policy = """DEFAULT_INPUT_POLICY="DROP""""
```

A command too long for one line is written the same way, as `cmd"""…"""`: line ends are white space
between its words, and a continuation line may sit further in. `sh"""…"""` is shell text over
lines, its line ends kept.

```fettle
run = cmd"""
  certbot certonly --webroot -w ${site.webroot} -d ${site.domain}
    --non-interactive --agree-tos $contact
  """
```

In both, a backslash ending a line is the shell's line continuation, so a command copied from a
shell script reads the same. `sh"""…"""` passes it to the shell as written; `cmd"""…"""`, which
runs no shell, does what the shell would, taking out the backslash and the line end so the line
meets the next. A backslash ending the last line, before the closing quotes, has no line to
continue onto and is [E0112](errors.md#e0112), as is one ending a line of any other text.

```fettle
run = sh"""
  docker run -d --name $name \
    --restart unless-stopped \
    $args nginx
  """
```

The ways of writing a command are listed with the
[built-in functions](/reference/functions/#strings-lists-maps-and-paths).

## Comments

Comments are `//` to the end of the line and `/* … */`, which runs over lines and nests
(`/* a /* b */ c */` is one comment), so a region holding a block comment can be commented out. A
block comment is white space: a line's indentation is the blanks before it, a line of only comments
counts for nothing, and code after a `*/` carries on the line the comment began. One never closed
is [E0115](errors.md#e0115); a `*/` outside one is [E0116](errors.md#e0116).

A path or a glob that holds `/*`, such as `/api/*`, opens a comment inside a block comment, which
then needs a `*/` of its own; [E0115](errors.md#e0115) points at it. In a `//` comment the same path is text:

```fettle
// Requests under /api/* go to the application.
val upstream = "127.0.0.1:3000"
```

## Lists and maps

A list type is written `[T]` and a map type `{K: V}`, as their literals are (`["a"]`,
`{ "a": 1 }`): `[string]`, `[[string]]`, `{string: [int]}`. A `?` after either makes it optional
(`[string]?`), and one inside makes its elements optional (`[string?]`). `List[T]` and `Map[K, V]`
are not types: each is [E0159](errors.md#e0159), whose help writes the type in the form it takes. Sets and hosts keep
their brackets (`Set[string]`, `Host[WebVars]`), and messages write types the same way.

A list's element is read as a map's value is, with `get`, which gives an
[optional value](#optional-values): `xs.get(0)` is the first, `xs.get(-1)` the last, and either is
`none` on an empty list, as `xs.get(i)` is wherever `i` is past either end. So reading an element
can never stop a plan, and `orElse` or `match` says what an empty list means. There is no `xs[0]`,
which is [E0600](errors.md#e0600) with help writing it as `get`, and no `first` or `last`. `+` joins two lists, the
left one's elements first:

```fettle
val first = hosts.get(0).orElse("localhost")
val rules = ["OpenSSH"] + allowed
```

The other functions of lists and maps are listed with the
[built-in functions](/reference/functions/#strings-lists-maps-and-paths).

## Functions as arguments

`map`, `filter`, `sortBy`, `groupBy` and the other functions of a list take a function written in
place, which they give each element: `x -> …` takes the element whole. Where the elements are
tuples, as a map's `entries()` and a list's `zip` are, parameters in parentheses take each one
apart, as `for (k, v) in` does, and a parameter may itself be a tuple; `_` is a part not read:

```fettle
role app(env: {string: string}, backends: [(string, int)], weights: [int])
  file "/etc/app/env"
    content = env.entries()
      .filter((_, v) -> v != "")
      .map((k, v) -> "$k=$v\n")
      .mkString("")
  file "/etc/app/upstreams"
    content = backends.zip(weights)
      .map(((host, port), weight) -> "server $host:$port weight=$weight;\n")
      .mkString("")
```

One parameter is always the element whole, a tuple too: `(k, v) -> …` takes a pair apart and
`p -> …` is the pair. Parameters that do not fit the element are [E0203](errors.md#e0203), as a `for` pattern is
(`a pattern of 3 values cannot match a `(string, int)``). A parameter is a name, `_` or a tuple of
them: it cannot test the element, as every element is given to it; `filter` or `match` does that.

## Writing a value's type

A `val` may have its type written after its name, at the top of a file, in a role or a function, or
in a kind's block. It is what gives an empty list, an empty map or `none` a type, and what makes a
map literal a [`json`](#json-values):

```fettle
val extraPackages: [string] = []
val proxy: string? = none
val daemon: {string: json} = { "live-restore": true, "log-level": "warn" }

role base()
  for name in ["curl", "git"] + extraPackages
    package name
  file "/etc/docker/daemon.json"
    content = daemon.toPrettyJson()
```

The value must be one the type accepts, by the rule a function's result follows: a value of
another type is [E0203](errors.md#e0203) (``extraPackages` is a `[string]`, but this is a `[int]``). A list given where
a `Set[T]` is written becomes that set.

Inside an expression, `(e: T)` writes `e`'s type the same way, where nothing else gives one:
`([]: [int]).sum()`, `(none: string?)`, `({ "debug": false }: json)`. The parentheses are part of
it, so it never reads as a map literal's `key: value`, and `(x)`, `(a, b)` and `(k, v) -> …` keep
their meaning. A type that does not accept the value is [E0380](errors.md#e0380), naming both
(`a `string` cannot be given the type `int``).

A tuple's type is written as its value is, its elements' types in parentheses: `(string, int)`.
It stands wherever a type does — a `val`, a parameter of a function, a role, a kind or a `data`, a
function's result, an ascription — and inside another type, so a list of pairs is
`[(string, int)]` and an optional pair `(string, int)?`. A map's `entries()` and a list's `zip`
fit a list of pairs exactly, and a `val` that takes a tuple apart may say what it takes apart:

```fettle
data Listener(addr: (string, int), tls: bool = false)

val backends: [(string, int)] = [("10.0.0.5", 8080), ("10.0.0.6", 8080)]

upstreams(bs: [(string, int)]) -> string =
  bs.map((host, port) -> "server $host:$port;\n").mkString("")

role proxy()
  val (adminHost, adminPort): (string, int) = ("127.0.0.1", 9000)
  file "/etc/proxy/upstreams"
    content = upstreams(backends) + "admin $adminHost:$adminPort;\n"
```

A tuple of a different number of elements, or with an element of another type, is [E0203](errors.md#e0203)
(``backends` is a `[(string, int)]`, but this is a `[(string, string)]``). `(T)` is just `T` in
parentheses, as `(x)` is just `x`; a tuple of one is `(T,)`, as its value is `(x,)`.

A `val` at the top of a file takes a value apart as a role's does. Each name it binds is a
top-level value of the module, read from every file of it and imported by name; `private` makes
every name private, and `_` skips an element:

```fettle
val (dbHost, dbPort): (string, int) = ("db.example.com", 5432)

private val (appUser, _) = ("app", 1000)

role app()
  file "/etc/app/database"
    content = "$appUser@$dbHost:$dbPort\n"
```

Where this file's module is `db`, another module reads the public names with
`import db.{dbHost, dbPort}`.

A tuple is never a command's argument or text in a string whole: take it apart first, with
`val (host, port) = addr` or a function's `(host, port) -> …`, and pass its elements.

## JSON values

A `json` holds any JSON value: a string, an int, a bool, `none` (JSON's `null`), or a list or map
of them, nested to any depth. It is for configuration whose values mix types, as Docker's
`daemon.json` and Caddy's config do, which a map cannot hold, since a map's values are one type:

```fettle
dockerDaemon(settings: {string: json} = {}) -> string = settings.toPrettyJson()

role docker()
  file "/etc/docker/daemon.json"
    content = dockerDaemon({
      "storage-driver": "overlay2",
      "live-restore": true,
      "log-opts": { "max-size": "10m", "max-file": 3 },
    })
```

A literal is a `json` where one is expected — a `json` or `{string: json}` parameter, a record's
field, a function's result — and there each item of a list literal and each value of a map literal
may be of its own type, as may the branches of an `if` and the arms of a `match`. Elsewhere a
literal is typed as it always is, so `{ "a": "x", "b": true }` given to no `json` is [E0203](errors.md#e0203).

A value converts to a `json` where one is wanted when it is a `string`, `int`, `bool`, `path` (its
text) or `none`, an optional one (`none` is `null`), or a list of them or a map of them by `string`
keys. Anything else is [E0203](errors.md#e0203): a `mode`, `duration`, `size` or `version` (write it as a string,
`"30s"`), a record, a set, a tuple, a map by `int` keys, a `Command`. A `secret` is [E0210](errors.md#e0210) at any
depth, as a `json` is written as plain text: give it to a field that takes a secret.

A `json` is passed on, compared with `==` and `!=` (to another `json` or to any value that
converts), and written by `toJson`, `toPrettyJson` and `toYaml`; `toToml` and `toIni` write one that
is a table, and stop the plan ([E0272](errors.md#e0272)) on one that is not. It is not interpolated ([E0203](errors.md#e0203); write
`${x.toJson()}`), not ordered, and not read into: it has no `get`. A map is written in its own
order, the order its literal is written in, so the same program writes the same text and a replan
shows no change.

## References to resources: ref

A custom kind's parameter may name another resource by its title: its type is `ref` and a kind,
alone, in a list or optional (`ref network`, `[ref network]`, `ref network?`). The value is a
`string`, the title, and the resource is ordered after the one it names. See
[parameters that name another resource](/reference/custom-kinds/#parameters-that-name-another-resource).
`ref` is a type only there ([E0336](errors.md#e0336)).

## Values over lines

Any value after `=` may start on the line under it, alone in the block indented below: a resource's
field, a kind's part or action, a `val`, a function's body, a group's, host's or `connect`'s
setting. An `if` there may run over lines, `else` lined up under its `if`, or each branch in a block
of its own; a call chain breaks before a `.`, a level in:

```fettle
val banner =
  if host.distro is Ubuntu(_) then "managed by fettle on Ubuntu: do not edit"
  else "managed by fettle: do not edit"

apply =
  if allowed
    sh"""
      firewall-cmd --add-service=$name
      """
  else
    sh"""
      firewall-cmd --remove-service=$name
      """

state(report: string) -> string = report.split("\n")
  .filter(l -> l.startsWith("Status: "))
  .mkString("")
  .replace("Status: ", "")
```

A `match` arm's value may start under its `->` in the same way, alone in the block indented below
the arm:

```fettle
role backup(name: string, init: string)
  val unit = match init
    "systemd" ->
      "/etc/systemd/system/$name-backup-and-rotate-nightly-archive.service"
    _ -> "/etc/init.d/$name-backup"
  file unit
    content = name
```

`val`s may stand in such a block before its value, wherever the block is: a function's body, an
`if`'s branch, an arm, a field. Each names a part of the value for the lines after it, and is seen
nowhere else:

```fettle
data Site(domains: [string], port: int = 443)

confPath(site: Site) -> string =
  val first = site.domains.get(0).orElse("default")
  val name = first.replaceAll(re"[^A-Za-z0-9.-]+", "_")
  "/etc/nginx/conf.d/$name-${site.port}.conf"
```

The block holds `val`s and then one value, and nothing else. A `val` nothing reads is the warning
[W0216](errors.md#w0216), and one that takes a name already in use is [E0246](errors.md#e0246), as in a role.

A line ending at `=` or at an arm's `->` with no value under it is [E0150](errors.md#e0150). `fettle fmt` puts
a value back after its `=` or `->` where it fits, and lays out in these forms an `if` that does not
fit (a branch goes in a block where it does not fit on its line or holds `"""…"""` text over lines),
a call chain that does not, one call a line, and a function's body or an arm's value that does not
fit after its header or its `->` but does on the line under it. A `match` too long for the line of
its `=` or `->` goes under it too. In a list, a call's arguments or any other brackets a line may
end anywhere, and an `if` too long for its line is written there with its `else` under it:

```fettle
private sslLines(modern: bool, stapling: bool) -> [string] = [
  if modern then "ssl_protocols TLSv1.3;"
  else "ssl_protocols TLSv1.2 TLSv1.3; ssl_prefer_server_ciphers off;",
  if stapling then "ssl_stapling on;" else "ssl_stapling off;",
]
```

## Optional values

A `T?` is a `T` or `none`. Besides `x.orElse(d)`, an optional value is taken apart with `match`.
After a `none` arm, a binding arm binds the present value, a `T` rather than the `T?`; `Some(x)`
matches a present value in any position. A `match` on a `T?` covers `none` and the present values,
or `fettle check` says which it misses ([E0204](errors.md#e0204)):

```fettle
run = match site.email
  none -> cmd("certbot", "renew")
  email -> cmd("certbot", "renew", "--email", email)
```

`Some(x)` on a value that is never `none` is [E0290](errors.md#e0290), and no variant may be named `Some` ([E0291](errors.md#e0291)).

The branches of an `if` and the arms of a `match` give one type, in whatever order they come. An
empty list or map takes the type of a list or map beside it; `none` beside a `string` makes a
`string?`; a `path` beside a `string` makes a `string`; and an arm that is a `fail(…)` gives no
value, so the others give the type. Two types neither of which stands for the other are [E0203](errors.md#e0203):

```fettle
role app(envFile: string?)
  val extra = match envFile
    none -> []
    f -> ["--env-file", f]
  val label = if envFile is none then none else "custom"
```

`extra` is a `[string]` and `label` a `string?`.

## Naming a block's resources {#block-names}

`val conf = file …` names one resource, for `on` and `after`. `val` before a `for` names every
resource the loop declares:

```fettle
role sites(names: [string])
  val confs = for name in names
    file "/etc/nginx/conf.d/$name.conf"
      content = "server { server_name $name.example.com; }\n"
  service "nginx"
    running = true
    on confs -> reload
```

`on confs` reloads nginx once when any of the files changed, however many did, and not when none
did. `after confs` waits for all of them. If one fails, whatever comes after `confs` is skipped, and
the reload stays pending for the next run. The plan of a host that has neither file:

```
web1 (debian 12, arm64)
  + file /etc/nginx/conf.d/api.conf                 1 line
  + file /etc/nginx/conf.d/app.conf                 1 line
  > service nginx                                   reload (file /etc/nginx/conf
.d/api.conf, file /etc/nginx/conf.d/app.conf)

Plan: 1 host; 2 to create, 0 to change, 0 to remove, 1 action.
```

An `if`, with its `else`, a `match`, an `as` and a [`once`](plan-and-apply.md) block are named the
same way, and so is a role call (`val db = database("app")`):

```fettle
role proxy(tls: bool)
  val conf = if tls
    file "/etc/nginx/conf.d/tls.conf"
      content = "ssl_protocols TLSv1.3;\n"
  else
    file "/etc/nginx/conf.d/tls.conf"
      present = false
  service "nginx"
    on conf -> reload
```

The name stands for everything the block declares, in the blocks inside it and the roles it calls
too. Where it declares nothing, as a loop over an empty list or an `if` whose condition is false,
`on` never runs its action and `after` waits for nothing. A name bound inside the block is seen only
there, so an `on` after the loop names the loop ([E0201](errors.md#e0201) says so). The value is not a list: it goes
only in `on` and `after`, and under one name ([E0555](errors.md#e0555)).

With `yield`, `for` makes a list instead, and an `if` or `match` whose branches are values is a
value.

## Modules and private

The `.fettle` files of a directory are one module, which a `module` line at the top of a file names
(`module firewall`), and another module's declarations are imported by name:
`import postgres.{Config, server}`. `private` before a role, a kind, a function, a type or a
top-level `val` keeps it inside its module: every file of the module uses it, and an import of it
from anywhere else is [E0232](errors.md#e0232). A package's helpers are written so, and are not part of what it
offers:

```fettle
module firewall

private val profiles = "/etc/ufw/applications.d"

private profileOf(name: string, port: int) -> string =
  "[$name]\ntitle=$name\ndescription=$name\nports=$port/tcp\n"

role appProfile(name: string, port: int)
  file "$profiles/$name"
    content = profileOf(name, port)
```

`private` before `data` keeps a type inside its module the same way: its own files build it and
match its variants, an import of it is [E0232](errors.md#e0232), and its variants are not found by name elsewhere. A
declaration that is not private may not show a private type, since its users could not name it: a
function's parameter or result, a role's or a kind's parameter, a public type's field or a public
`val` whose type holds one, `[Mode]` and `Mode?` too, is [E0334](errors.md#e0334), whose help says to make the
declaration private as well or the type public:

```fettle
module proxy

private data Engine
  Nginx
  Caddy

private engineOf(name: string) -> Engine =
  if name == "caddy" then Caddy else Nginx

role proxy(name: string)
  match engineOf(name)
    Nginx ->
      package "nginx"
    Caddy ->
      package "caddy"
```

`private` before anything else, a group, an `apply` or a `val` inside a block, is an error.

## Testing a pattern: is

`x is pattern` is true where the pattern matches `x`: `host.distro is Debian(_)`,
`host.init is Systemd`, `site.email is none`, `port is 80 | 443`. It binds more tightly than `==`,
`&&` and `||`, so `host.distro is Ubuntu(_) && host.arch is Amd64` needs no parentheses. Its pattern
binds no names ([E0238](errors.md#e0238)): write `_` for a part it does not test, or use `match` to take a value out.

## assert

`assert` stops a host whose facts a role was not written for, as Ansible's `assert` does:

```fettle
assert host.distro is Ubuntu(_) else "written for Ubuntu, not ${host.distro}"
assert host.memory >= 1GiB
```

It stands on a line of its own wherever a resource or a `val` may in a role, inside `if`, `for`,
`as` and `match` blocks too, but not in a resource's block ([E0234](errors.md#e0234)) or at the top of a module. When
the host is planned and its condition is false, that host's plan stops with the message, exactly as
`fail` stops it: [E0315](errors.md#e0315) at the `assert`, the host not planned, the other hosts planned, exit status 1.
Without `else` the message is `assertion failed: ` followed by the condition as `fettle fmt` writes
it.

An arm of a `match` among a role's lines may be `fail` and its message, on the arm's own line or
alone on the line under its `->`, in any place among the arms; where the host takes that arm its
plan stops in the same way. `fettle fmt` puts it on the arm's line where it fits there:

```fettle
role proxy(engine: string)
  match engine
    "nginx" ->
      package "nginx"
    "caddy" ->
      package "caddy"
    _ -> fail "no proxy named $engine"
```

An arm with nothing under its `->` declares nothing. A `match` covers every value, so an arm is
written where there is nothing to do as well:

```fettle
role monitoring(agent: string?)
  match agent
    none ->
    name ->
      package name
      service name
        running = true
        enabled = true
```

Only an arm may be empty. An `if` needs no `else`, and an `if`, `for`, `as` or role with nothing
under it is [E0150](errors.md#e0150).
