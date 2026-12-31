---
title: Built-in functions
summary: The methods on strings, lists, maps and paths, regular expressions, and the encoders that write data as a config file.
weight: 50
---

The functions Ansible users reach for in Jinja filters are methods of their value, called with
`()`; `pathJoin` and `version` are the free functions among them. Each is total, and `fettle check` refuses a
wrong argument ([E0267](errors.md#e0267)) or a function the type does not have, naming fettle's name for a Jinja
filter's (`"A".lower()`: fettle calls it `toLower`).

They work wherever an expression does: a resource's fields, `render(…)`'s arguments, and a
template's `${…}`, `@for` and `@if` lines. An optional value is taken apart with `orElse` or with
`match` ([optional values](/reference/language/#optional-values)).

```fettle
data App(name: string, port: int, tags: [string])

role app(a: App, env: {string: string})
  val name = a.name.toLower()
  val root = pathJoin("/srv", name, "current")
  val settings = env.merge({ "PORT": a.port.toString() })

  file "/etc/$name/config.yaml"
    content = a.toYaml()

  file "/etc/$name/env.json"
    content = settings.toPrettyJson()

  file "/etc/$name/tags"
    content = a.tags.unique().sort().mkString(",") + "\n"

  directory root.dirname()
```

For `App("Billing", 8080, ["b", "a", "b"])` and `{ "LOG": "info" }`, the files hold:

```
# /etc/billing/config.yaml
name: Billing
port: 8080
tags:
  - b
  - a
  - b

# /etc/billing/env.json
{
  "LOG": "info",
  "PORT": "8080"
}

# /etc/billing/tags
a,b
```

and the directory is `/srv/billing`.

## Strings, lists, maps and paths

| Function | What it does |
|---|---|
| `cmd(program, args…)` | A command of quoted words; an argument is a string, a path, or a list of them, whose elements are spliced in as separate words (`cmd("certbot", "certonly", if mail then ["--email", addr] else [])`); an empty list adds nothing |
| `cmd"program args…"` | The same command written as one string, with no shell: the text splits into words at white space, each `$x` or `${x}` is one word (spaces and all), `--dir=$d` joins into one word, a `$list` standing alone splices its elements, and `'a b'` is one word of literal text (`'$$HOME'` passes `$HOME`). A shell character (`\|`, `>`, `;`, `&`, `$$`, …) is refused: that is what `sh"…"` is for |
| `cmd"""program args…"""` | The same over several lines, for a command too long for one: line ends are white space between words, and the layout is that of `"""…"""` text, so a continuation line may sit further in. `sh"""…"""` is shell text over lines, its line ends kept ([text over lines](/reference/language/#text-over-lines)) |
| `s.split(sep)` | The pieces between each `sep`, empty ones kept; `""` splits into characters |
| `s.replace(old, new)` | Every occurrence of the literal `old`; an empty `old` changes nothing |
| `s.startsWith(p)`, `s.endsWith(p)`, `s.contains(t)` | Literal text tests |
| `s.matches(re)` | Whether the regex matches anywhere in `s` (Jinja's `search` test); see below |
| `s.find(re)`, `s.findAll(re)` | The first match or `none` (`regex_search`); every match (`regex_findall`) |
| `s.groups(re)` | The first match's group, or a tuple of its groups; `none` without a match |
| `s.replaceAll(re, with)` | Jinja's `regex_replace`: every match replaced by a string or a function's answer |
| `s.trim()`, `s.toLower()`, `s.toUpper()`, `s.length()` | Jinja's `trim`, `lower`, `upper`, `length` |
| `s.splitLines()` | Python's `splitlines`: the lines between `\n`, `\r\n` or `\r`, a final line end making no empty line |
| `s.indent(n)` | Jinja's `indent`: `n` spaces before each line after the first, empty lines left empty (see [templates](/reference/command-line/#indentation)) |
| `s.comment()`, `s.comment(open)`, `s.comment(open, close)` | Ansible's `comment`: each line after `# `, or after `open` and a space; with `close`, a block with `open` and `close` on lines of their own and the text indented two spaces. A blank line is the marker alone, empty text stays empty, and no empty comment lines are added around it ([the managed-file header](/reference/command-line/#the-managed-file-header)) |
| `managed` | Ansible's `ansible_managed`: two lines saying the file is managed by fettle and local changes are overwritten, the same on every run; `${managed.comment()}` heads a template |
| `s.shellQuote()` | Jinja's `quote`: one word for a POSIX shell, single-quoted unless it holds only safe characters (`sh"…"` quotes its interpolations itself) |
| `s.urlEncode()`, `m.urlEncode()` | Jinja's `urlencode`: a string percent-encoded with `/` kept; a map of text as `k=v&…`, a space written `+` |
| `s.toInt()` | Sign and decimal digits in 64 bits; anything else is an error (at `check` for a literal) |
| `s.toBool()` | Ansible's `bool`: `true`, `yes`, `on`, `1` or `false`, `no`, `off`, `0` in any case; anything else is [E0349](errors.md#e0349), never a quiet false |
| `s.fromJson()` | Ansible's `from_json`: the document as a [`json`](/reference/language/), written out again by the encoders; malformed text or a number with a fraction is [E0353](errors.md#e0353) |
| `x.toString()` | A scalar as `${x}` writes it |
| `x.orElse(d)` | An optional value's default where it is `none` (Jinja's `default`) |
| `m.get(k)`, `m.contains(k)`, `m.keys()`, `m.values()` | A map's lookup (`none` when missing), key test, keys and values |
| `m.merge(other)` | Jinja's `combine`, one level: `other`'s values win |
| `m.mergeDeep(other)` | `combine(recursive=true)`: maps under one key merged the same way, at any depth |
| `m.entries()`, `xs.toMap()` | `dict2items` as `(key, value)` pairs, and `items2dict` of pairs, a later key winning; `m.entries().map((k, v) -> "$k=$v")` takes each pair apart ([functions as arguments](/reference/language/#functions-as-arguments)), and `for (k, v) in m` walks a map directly |
| `xs.min()`, `xs.max()` | The least and greatest of ordered elements, as `xs.sort()` orders them; `none` for an empty list |
| `xs.sum()` | The ints added; `0` for an empty list |
| `xs.zip(ys)` | Pairs of elements in order, as many as the shorter list has |
| `xs.sort()`, `xs.sortBy(x -> key)` | Stable order of strings, ints, paths, modes, durations, sizes or versions |
| `xs.groupBy(x -> key)` | A map from each key to its elements, keys in first-seen order |
| `xs.unique()`, `xs.flatten()`, `xs.mkString(sep)` | First occurrences; one level of nesting removed; Jinja's `join` |
| `xs.map(f)`, `xs.filter(f)`, `xs.contains(x)`, `xs.length()` | As in Jinja and Python; `selectattr`, `rejectattr` and `map(attribute=…)` are `users.filter(u -> u.admin)`, `users.filter(u -> !u.admin)` and `users.map(u -> u.name)` |
| `xs.get(i)` | The element at index `i` from 0, a negative `i` from the end: Jinja's `first` is `get(0)` and `last` is `get(-1)`; `none` past either end ([lists and maps](/reference/language/#lists-and-maps)) |
| `xs + ys` | The two lists joined, `xs`'s elements first |
| `pathJoin(a, b, …)` | A path joined and normalised, as Go's `path.Join` does: `pathJoin("/srv", "/etc")` is `/srv/etc` |
| `version(s)` | A Debian package version, ordered as dpkg orders versions; see below |
| `p.basename()`, `p.dirname()` | As the shell's `basename` and `dirname`: `/etc/nginx/` is `nginx` in `/etc` |

## Versions

`version(s)` reads a Debian package version, `[epoch:]upstream[-revision]`, and gives a value of
the type `version`, which `<`, `<=`, `>`, `>=`, `==` and `!=` compare exactly as
`dpkg --compare-versions` does (Debian Policy §5.6.12):

- Runs of digits compare as numbers: `version("9.0") < version("10.0")`, and `1.0` equals `1.00`.
- Letters sort before other characters, and `~` before everything, the end of the version
  included, so a pre-release comes first: `version("1.0~rc1") < version("1.0")`.
- The epoch outweighs the rest, an absent one being 0: `version("1:0.9") > version("2.0")`.
- The revision compares last, an absent one being `0`:
  `version("1.24.0-2ubuntu7") < version("1.24.0-2ubuntu10")`, and `1.0` equals `1.0-0`.

```fettle
role web()
  // Releases before 24.10 ship nginx 1.24 or older.
  val oldNginx = match host.distro
    Ubuntu(release) -> version(release) < version("24.10")
    _ -> false
```

A version compares only with another version; comparing one with a string is a check error.
`${v}` and `v.toString()` write the text it was made from. Text that is not a version, such as
`""`, `"a1.0"` or `"1.0-"`, is [E0292](errors.md#e0292): at `fettle check` for a literal, and when it is evaluated
for a computed string, which stops that host's plan as `fail` does.

## Regular expressions

A regex is written `re"…"`, its text exactly as the regex reads it: a backslash needs no doubling,
`\"` is a quote in the pattern, and a `$` that begins no interpolation is the end anchor. Its
dialect is Java's: `\d`, `\w`, `\s`, `\b`, classes, lazy repetition (`*?`), lookaround, back
references, named groups and flags such as `(?i)`. It matches characters, not bytes; `\w` and `\d`
are ASCII unless `(?U)` makes them Unicode's, and `\p{L}` is any letter.

```fettle
role app(release: string)
  // "v1.24.0-rc2" without its "v"
  val bare = release.replaceAll(re"^v", "")

  // The major number, or the plan stops
  val major = match release.groups(re"^v?(\d+)\.(\d+)")
    none -> fail "not a version: $release"
    (n, _) -> n.toInt()

  // "1.24.0-rc2" written "24.1.0-rc2"
  val swapped = bare.replaceAll(re"^(\d+)\.(\d+)", (a, b) -> "$b.$a")

  file "/etc/app/release"
    content = "$bare $major $swapped\n"

  if release.matches(re"-rc\d+$")
    file "/etc/app/prerelease"
      content = release.findAll(re"\d+").mkString(".")
```

For `app("v1.24.0-rc2")`, `/etc/app/release` holds `1.24.0-rc2 1 24.1.0-rc2`, and
`/etc/app/prerelease` holds `1.24.0.2`.

- **`s.matches(re)`** is true where the regex matches anywhere in `s`, as grep and Ansible's
  `search` test read a pattern; `re"^…$"` asks for the whole string, and Jinja's `match` test is
  a pattern beginning with `^`.
- **`s.find(re)`** answers the first match as a `string?`; **`s.findAll(re)`** every match, left
  to right and not overlapping, as a `[string]`.
- **`s.groups(re)`** answers the first match's groups: the one group's text where the pattern has
  one, a tuple of them where it has several, taken apart with `match`; `none` without a match. A
  group that took no part is `""`. A pattern with no group is [E0327](errors.md#e0327): `find` answers the whole
  match.
- **`s.replaceAll(re, with)`** replaces every match. A string is written as it is, `$` and `\`
  included: there are no `$1` references. For the groups, `with` is a function written in place,
  one parameter for each group in order, or one for the whole match where the pattern has none:
  `s.replaceAll(re"\d+", n -> "<$n>")`. Another count is [E0328](errors.md#e0328). A group the function does not
  read is `_` (`(_, minor) -> minor`); each group is a `string`, so a tuple of parameters there is
  [E0381](errors.md#e0381).

### Interpolations in a regex

An interpolation is matched literally, whatever characters its value holds: `re"^$user:"` with
the user `a.b` finds `a.b:` and not `axb:`. It adds no group.

### Computed patterns

A pattern known only when the program runs is a `string`, such as a role's parameter or a
host's var: each function takes one in place of a `re"…"`, and `check` compiles a string literal
too. `groups` and a replacement function need the groups counted before the run, so they take a
`re"…"` only ([E0326](errors.md#e0326)).

### Patterns that are refused

A pattern that is not a regex is [E0325](errors.md#e0325), naming it with the reason, `` `(ab` is not a valid
regex: Unclosed group near index 3 ``: at `fettle check` for a `re"…"` and a string literal, and
when it is evaluated for a computed pattern, which stops that host's plan. A search that
backtracks too far, such as `(a|aa)+c\1` on a long run of `a`, is [E0329](errors.md#e0329) and stops the host's plan;
it never hangs. A regex is not text: it cannot be interpolated or passed where a `string` is
wanted, so `s.contains(re"\d")` is a check error rather than a search for the text `\d`.

### `lineInFile`'s regexes {#awk-regexes}

`lineInFile`'s `replaces`, `insertAfter` and `insertBefore` are POSIX extended regexes, matched against
a [whole line](kinds/file-edits.md#patterns-of-whole-lines) on the host. The everyday core is the same
in both: literal text, `.`, `*`, `+`, `?`, `{n,m}`, `[…]`, `|`, groups, and `\d`, `\w`, `\s` and their
opposites. Lazy repetition, lookaround, `\b` and back references are `re"…"`'s only, and `[[:digit:]]`
is `replaces`' only (`\p{Digit}` in a `re"…"`).

## Encoders

The encoders write typed data as a config file — Ansible's `to_json`, `to_nice_yaml`, `b64encode`
and `hash('sha256')`. Keys keep their order (a record's fields as declared, a map's as written), so a
plan never churns; a path, mode, duration or size is written as `${…}` writes it; no encoder writes
a secret ([E0210](errors.md#e0210)).

| Function | What it does |
|---|---|
| `x.toJson()`, `x.toPrettyJson()` | Compact JSON; JSON two spaces per level with a final newline |
| `x.toYaml()` | Block YAML; a string YAML could misread (`"yes"`, `"0123"`, `"1.5"`) is double-quoted |
| `x.toToml()` | A map or record as TOML: plain keys, then `[tables]` and `[[arrays of tables]]`; `none` left out |
| `x.toIni()` | A map or record as INI: plain keys, then `[sections]` of plain keys; `none` left out |
| `s.toBase64()`, `s.fromBase64()` | UTF-8 bytes as padded base64, and back (line breaks ignored; bad input is an error) |
| `s.sha256()` | The SHA-256 digest in lower-case hex, as `sha256sum` prints it |
| `s.sha1()`, `s.sha512()`, `s.md5()` | The other digests Ansible's `hash` names, as `sha1sum`, `sha512sum` and `md5sum` print them |

## Password hashes

`p.passwordHash(salt)` is Ansible's `password_hash('sha512', salt)`: crypt(3)'s SHA-512 hash,
`$6$salt$…`, as glibc and `openssl passwd -6 -salt` write it, which is what a `user`'s `password`
takes. The salt is 1 to 16 characters of `./0-9A-Za-z` ([E0347](errors.md#e0347)). On a `secret`, such as one from a
vault, the hash is a `secret` too, made from the password's text only when a run needs it:

```fettle
role admins()
  user "deploy"
    password = secret.vault("secrets.vault", "deploy").passwordHash("q8Ld2vXr")
```

The salt is given, not drawn at random: a random one would make a new hash, and so a change, on
every run. A salt that differs between users keeps equal passwords from having equal hashes.

## Network addresses

| Function | What it does |
|---|---|
| `s.isIpv4()`, `s.isIpv6()` | Whether `s` is an address of that version (Ansible's `ipv4` and `ipv6` tests) |
| `s.network()` | A network in CIDR form with its host bits cleared: `"10.1.2.3/24"` is `10.1.2.0/24` |
| `s.inNetwork(cidr)` | Whether the address `s` is in the network; an address of the other version is in none |

```fettle
role peers(peers: [string])
  // The network eth0's first IPv4 address is in, as "10.1.2.0/24"
  val lan = match host.interface("eth0").ipv4Addresses.get(0)
    none -> fail "eth0 has no IPv4 address"
    a -> "${a.ip}/${a.prefix}".network()

  // The peers outside it, which reach the app over TLS
  file "/etc/app/remote-peers"
    content = peers.filter(p -> !p.inNetwork(lan)).mkString("\n")
```

A malformed address or network is [E0348](errors.md#e0348): at `fettle check` for a literal, and when evaluated for a
computed one, which stops that host's plan.

## Not provided

- **`random`, `shuffle` and a random salt.** A plan says the same thing every time it is made; a
  random value would rewrite a file or reset a password on every run.
- **`float`.** fettle's one number type is the 64-bit int; `fromJson` refuses a number with a
  fraction rather than round it.
- **`from_yaml`.** fettle writes YAML (`toYaml`) and does not read it.
