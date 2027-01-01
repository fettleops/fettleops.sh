---
title: Error codes
summary: What each code in a fettle error or warning means, and how to put it right.
weight: 70
---

Every error and warning of the language begins with a code, as `error[E0207]`. Each has an entry
here, which `https://fettleops.sh/reference/errors/#e0207` opens. Codes beginning with `E` are
errors; those beginning with `W` are warnings, which do not make a command fail.

`fettle check` finds what can be told from the program alone. What depends on a host's facts, or on
all the resources a host gets, is found by `fettle graph`, `fettle plan` and `fettle apply`, before
anything on the host is changed.

An example shows the shortest text that gives the error, and the first line of the message. A mistake
in brackets, quotes or indentation often brings other errors after it: put the first right, and run
the command again.

## Layout, brackets and comments {#layout}

How lines are indented, and what opens and closes.

### E0101: indentation uses a tab {#e0101}

A program is indented with spaces, two for each level. Replace the tab; `fettle fmt` cannot do it,
since the file does not parse.

### E0102: a block is indented too far {#e0102}

A block's lines are two spaces further in than the line that opens it.

```fettle
directory "/srv/app"
    mode = 0o755
```

```
error[E0102]: this line is indented 4 spaces past the line above, and a block is
indented 2
```

### E0103: indentation lines up with no block {#e0103}

A line that ends a block goes back to the indentation of a block still open. This one stops part of
the way.

```fettle
role web()
  directory "/srv/app"
    mode = 0o755
   file "/srv/app/robots.txt"
```

```
error[E0103]: this line's indentation, 3 spaces, lines up with no enclosing
block
```

### E0104: a bracket is never closed {#e0104}

A `(`, `[` or `{` has no partner before the file ends. The message points at the one that was
opened.

```fettle
val ports = [80, 443
```

```
error[E0104]: `[` is never closed
```

### E0105: a bracket closes nothing {#e0105}

A `)`, `]` or `}` stands where no bracket is open. Remove it, or add the one that should open it.

```fettle
val ports = 80, 443]
```

```
error[E0105]: `]` closes nothing
```

### E0106: a bracket closes one of another shape {#e0106}

The innermost open bracket needs its own closer: `(` and `)`, `[` and `]`, `{` and `}`.

```fettle
val ports = [80, 443)
```

```
error[E0106]: `)` does not close `[`
```

### E0107: a character that cannot appear in a program {#e0107}

Outside strings and comments, a program uses only the characters of its names, numbers and
operators. Such a character often comes in with pasted text: a curly quote, or a `#` meant as a
comment, which is `//`.

```fettle
val port = 80 # http
```

```
error[E0107]: `#` cannot appear in a program
```

### E0115: a block comment is never closed {#e0115}

A `/*` needs a `*/`, and comments nest: a `/*` inside one needs a `*/` of its own. A path such as
`/etc/*` in a comment opens one too; write that comment with `//`. In a template, a comment inside
an interpolation ends on its own line.

```fettle
/* Everything in /etc/app/*.conf */
role web()
  directory "/srv/app"
```

```
error[E0115]: this block comment is never closed
```

### E0116: a comment is closed that was never opened {#e0116}

A `*/` stands outside a block comment. Remove it.

```fettle
directory "/srv/app" */
```

```
error[E0116]: `*/` closes no block comment
```

## Numbers, strings and interpolation {#strings}

How values are written out in a program, and what `$` and `\` mean in a string.

### E0108: a mode has a digit that is not octal {#e0108}

A mode is `0o` and the octal digits 0 to 7, as `0o644`.

```fettle
file "/etc/motd"
  mode = 0o689
```

```
error[E0108]: `8` is not an octal digit
```

### E0109: a number is too large {#e0109}

A number, and a duration in milliseconds or a size in bytes, fits a signed 64-bit integer: at most
9223372036854775807.

```fettle
val limit = 99999999999999999999
```

```
error[E0109]: this number is too large
```

### E0110: an unknown unit {#e0110}

A duration ends in `ms`, `s`, `m`, `h` or `d`; a size in `B`, `kB`, `MB`, `GB`, `TB`, `KiB`, `MiB`,
`GiB` or `TiB`.

```fettle
val wait = 30sec
```

```
error[E0110]: `sec` is not a unit
```

### E0111: a string is not closed {#e0111}

A string in single `"` ends on the line it begins. For text over several lines, use `"""`; one of
those that is never closed is this error too, as is an unclosed regex.

```fettle
val name = "app
```

```
error[E0111]: this string is not closed on its line
```

### E0112: a backslash begins no known escape {#e0112}

The escapes are `\n`, `\t`, `\r`, `\0`, `\\`, `\"` and `\u{…}`. Write `\\` for a backslash that is
text, and `$$` for a dollar sign.

```fettle
val pattern = "\d+"
```

```
error[E0112]: `\d` is not an escape
```

### E0113: an interpolation is never closed {#e0113}

A `${` needs its `}`. Write `$$` for a `$` that is text.

```fettle
val url = "https://${host.name/"
```

```
error[E0113]: `${` is never closed
```

### E0114: an interpolation holds nothing {#e0114}

`${}` has no expression to put into the text. Put one in, or remove it.

```fettle
val url = "https://${}/"
```

```
error[E0114]: `${}` holds no expression
```

### E0118: a `$` interpolates nothing {#e0118}

In a string `$` begins `$name` or `${…}`. Write `$$` for a dollar sign that is text, as in a shell
or nginx variable.

```fettle
val price = "$5"
```

```
error[E0118]: a `$` must begin `$name` or `${…}`
```

### E0119: a regex over several lines {#e0119}

A regex is written on one line, as `re"…"`; there is no `re"""…"""`.

```fettle
val version = re"""v(\d+)"""
```

```
error[E0119]: a regex is written on one line, as `re"…"`
```

### E0220: a path that is not absolute {#e0220}

Where a path on a host is wanted, it begins with `/`.

```fettle
directory "srv/app"
```

```
error[E0220]: `srv/app` is not an absolute path
```

### E0221: a mode out of range {#e0221}

A file mode is at most `0o7777`: the set-id and sticky bits, then the owner, the group and everyone
else.

```fettle
file "/etc/motd"
  mode = 0o10644
```

```
error[E0221]: `0o10644` is not a file mode: a mode is at most `0o7777`
```

### E0313: a computed path is not absolute {#e0313}

[E0220](#e0220) for a path whose text is known only when the host is planned. Look at what the path
is made from: an empty or relative first part is the usual cause.

```fettle
val base = "srv"
directory "$base/app"
```

```
error[E0313]: `srv/app` is not an absolute path
```

## Syntax, names and modules {#names}

What a line may hold, and which name stands for what.

### E0150: a line is not a sentence of the language {#e0150}

The message says what was expected at the place it points to. A line ending at `=` or `->` with
nothing under it is the most common case.

```fettle
val port =
```

```
error[E0150]: expected an indented block, found the end of the block
```

### E0151: a module line does not fit its directory {#e0151}

A file's module is its directory's path from the project's root, with dots: files in `roles/` say
`module roles`. A file at the root has no module line. Correct the line, or move the file.

```fettle
module roles
role web()
  directory "/srv/app"
```

```
error[E0151]: this file is in the project's root, so its module is the root
module, not `roles`
```

### E0152: a name holds a `-` {#e0152}

Names are letters, digits and `_`, beginning with a letter or `_`. Put a space on each side of a `-`
that subtracts.

```fettle
val app-port = 8000
```

```
error[E0152]: a name cannot contain `-`: `app-port`
```

### E0201: an unknown name {#e0201}

Nothing in sight has this name: no value, role, function, type, group or module member. The help
suggests a near name. A name from another module needs an `import`. A name bound inside a `for` or an
`if` ends with that block; for `on` and `after`,
[name the whole block](language.md#naming-a-blocks-resources).

```fettle
directory root
```

```
error[E0201]: there is no value `root`
```

### E0230: a name is declared twice {#e0230}

The two declarations are in one module, which may be spread over several files, or one of them is an
import. Rename one.

```fettle
val port = 8000
val port = 8080
```

```
error[E0230]: `port` is already a value (line 1)
```

### E0231: an unknown module {#e0231}

An `import` names a module by its directory's path from the project's root, with dots. Check the
spelling, and that the directory holds a `.fettle` file.

```fettle
import rolls.web
```

```
error[E0231]: there is no module `rolls.web`
```

### E0232: a private name used from another module {#e0232}

A declaration marked `private` is seen only in its own module. Import what that module offers in its
place, or remove `private`.

```fettle
import roles.{port}
```

```
error[E0232]: `port` is private to module `roles`
```

### E0246: a name is bound twice in one role {#e0246}

A `val`, parameter or loop variable cannot take a name already in use there, so that a name means
one thing. Give it another.

```fettle
role web(port: int)
  val port = 8000
```

```
error[E0246]: `port` is already bound here (line 1)
```

### E0334: a private type shows through a public declaration {#e0334}

A role, function, `data` or `val` that other modules can use has a private type in its parameters,
fields or result, which those modules could not name. Make both private, or neither.

```fettle
private data Mode
  Fast
  Safe

role web(mode: Mode)
  if mode == Fast
    directory "/srv/fast"
```

```
error[E0334]: the role `web` is not private, but its parameter `mode` is of the
private type `Mode`
```

### E0394: a top-level `val` takes a built-in name {#e0394}

A `val` outside a role cannot be named as a value fettle provides, such as `host`. Give it another
name.

```fettle
val host = "web1"
```

```
error[E0394]: a top-level `val` cannot be named `host`, which names a built-in
value
```

### E0500: a variant's name is of more than one type {#e0500}

Two types in sight have a variant of this name, and nothing says which is meant. Import only the
type wanted, or rename a variant.

```fettle
data Disk
  Fast
  Slow

data Link
  Fast
  Down

role web()
  val speed = Fast
```

```
error[E0500]: `Fast` is a variant of `Disk` and `Link`, and nothing here says
which is meant
```

### W0216: a value is never used {#w0216}

A warning; it does not fail `fettle check`. Remove the `val` or parameter, or name it `_`.

```fettle
val port = 8000
```

```
warning[W0216]: `port` is never used
```

### W0217: an import is never used {#w0217}

A warning. Remove the name from the `import`.

```fettle
import roles.{port}
```

```
warning[W0217]: `port` is imported and never used
```

## Types and calls {#types}

A value of one type where another is wanted, and arguments that do not fit.

### E0159: a type written as `List` or `Map` {#e0159}

A list type is `[string]` and a map type `{string: int}`, as the values are written.

```fettle
role web(ports: List[int])
  for p in ports
    file "/etc/ports/$p"
```

```
error[E0159]: `List[int]` is not a type: a list type is written `[T]`
```

### E0203: a value of the wrong type {#e0203}

The message names the type wanted and the type given. Convert the value (`port.toString()`), or
correct the declaration.

```fettle
val ports: [int] = [80, "443"]
```

```
error[E0203]: a list's items are all one type: this is a `string` in a list of
`int`
```

### E0206: a call leaves out an argument {#e0206}

Every parameter without a default needs an argument.

```fettle
data Site(domain: string, root: path)
val site = Site("app.example.com")
```

```
error[E0206]: `Site` is missing `root`
```

### E0215: calls that form a cycle {#e0215}

A function or role calls itself, by way of others or directly. Programs do not recurse, so every one
ends: go over a list with `map` or `for`, or do the work in a command on the host.

```fettle
depth(n: int) -> int = depth(n - 1)
```

```
error[E0215]: these calls form a cycle, and fettle programs do not recurse:
depth -> depth
```

### E0233: a type with the wrong type arguments {#e0233}

A type takes the number of types in brackets that it declares: `Set[string]` takes one.

```fettle
role web(names: Set[string, int])
  for n in names
    file "/etc/names/$n"
```

```
error[E0233]: `Set` takes 1 type argument, not 2
```

### E0235: something is given twice {#e0235}

A field, argument or part of a block is set a second time. Keep one.

```fettle
file "/etc/motd"
  mode = 0o644
  mode = 0o600
```

```
error[E0235]: `mode` is set twice
```

### E0239: a function and a value are confused {#e0239}

A function is named without being called, or a value is called as though it were a function. Write
the parentheses, or remove them.

```fettle
role web()
  val port = 8000
  val next = port(1)
```

```
error[E0239]: `port` is a value, not a function
```

### E0241: a positional argument after a named one {#e0241}

Arguments given by position come first.

```fettle
data Site(domain: string, root: path = "/srv/www")
val site = Site(domain = "app.example.com", "/srv/app")
```

```
error[E0241]: an argument by position cannot follow one by name
```

### E0242: too many arguments {#e0242}

The call gives more arguments than there are parameters.

```fettle
data Site(domain: string)
val site = Site("app.example.com", "/srv/www")
```

```
error[E0242]: `Site` takes 1 arguments, and this is one more
```

### E0316: arithmetic overflows {#e0316}

An `int` is a signed 64-bit number, and the result does not fit one.

```fettle
val most = 9223372036854775807
file "/etc/limit"
  content = "${most + 1}"
```

```
error[E0316]: this arithmetic overflows a 64-bit int
```

### E0317: a division by zero {#e0317}

The right side of a `/` or `%` came to 0. Test for it first with `if`.

```fettle
val workers = 0
file "/etc/share"
  content = "${100 / workers}"
```

```
error[E0317]: division by zero
```

### E0380: a value does not have the type written for it {#e0380}

A type can be written after any value, `([]: [int])`, and this one does not accept its value.
Correct one of them; to convert, call a method such as `toInt()`.

```fettle
val port = ("8000": int)
```

```
error[E0380]: a `string` cannot be given the type `int`
```

### E0600: a list or map indexed with brackets {#e0600}

Write `.get(i)`, which gives the element, or `none` where there is none: `xs.get(0)`, `xs.get(-1)`
for the last, `m.get(key)`.

```fettle
val names = ["web1", "web2"]
val first = names[0]
```

```
error[E0600]: a list or a map is not indexed with `[…]`
```

## Patterns and match {#patterns}

`match`, `is`, optional values and what a pattern may bind.

### E0204: a match leaves cases out {#e0204}

A `match` covers every value it may be given. The message lists the missing cases: add an arm for
each, or `other -> …` for the rest.

```fettle
data Tier
  Web
  Db

port(t: Tier) -> int = match t
  Web -> 443
```

```
error[E0204]: this `match` does not cover `Db`
```

### E0205: a match arm is never reached {#e0205}

The arms before it take every value it would. Remove it, or move it above the one that takes them.

```fettle
port(name: string) -> int = match name
  _ -> 443
  "db" -> 5432
```

```
error[E0205]: this arm is never reached: the arms before it cover every value
```

### E0237: the wrong number of fields for a variant {#e0237}

A variant is built and matched with the fields it declares.

```fettle
data Source
  Url(address: string)
  Local

text(s: Source) -> string = match s
  Url(a, b) -> a
  Local -> ""
```

```
error[E0237]: `Url` has 1 fields, and this pattern gives 2
```

### E0238: a pattern binds a name where it cannot {#e0238}

A pattern with `|`, or after `is`, only tests. Write `_` for a part that is not tested, or use a
`match` arm of its own to take the value out.

```fettle
known(port: int?) -> bool = port is Some(p)
```

```
error[E0238]: a pattern after `is` cannot bind names, and this binds `p`
```

### E0290: `Some(…)` on a value that is never `none` {#e0290}

Only an [optional value](language.md#optional-values), of a type such as `int?`, is matched with
`Some(…)`. Use the value itself.

```fettle
text(port: int) -> string = match port
  Some(p) -> "$p"
  _ -> ""
```

```
error[E0290]: `Some(…)` matches a present optional value, and this matches an
`int`
```

### E0291: a variant named `Some` {#e0291}

`Some(x)` is the pattern of a present optional value. Give the variant another name.

```fettle
data Choice
  Some(name: string)
  Nothing
```

```
error[E0291]: a variant cannot be named `Some`: `Some(x)` is the pattern of a
present optional value
```

### E0312: no pattern matches the value {#e0312}

A `val` takes a value apart with a pattern that names a value of its own, and the value met when the
host is planned is another. Give that part a name or `_`, or use a `match` with an arm for the rest.

```fettle
val (address, 443) = ("203.0.113.10", 80)
role sample()
  directory "/srv/$address"
group g
  host web1 at "203.0.113.10"
apply all -> sample()
```

```
error[E0312]: this value does not match the pattern: ("203.0.113.10", 80)
```

## Built-in functions {#functions}

What the [built-in functions](functions.md) accept. A value written out in the program is checked by
`fettle check`; a computed one is checked, in the same words, when the host is planned.

### E0267: a wrong argument to a built-in method {#e0267}

Methods such as `split` and `zip` take their arguments by position, each of the type the message
names.

```fettle
val names = "web1,web2".split(sep = ",")
```

```
error[E0267]: `split` takes its arguments by position, not by name
```

### E0268: text that is not an int {#e0268}

`toInt()` reads decimal digits with an optional `-`, and nothing else: no spaces, no unit. `trim()`
the text first where it may end in a line break.

```fettle
val port = "80a".toInt()
```

```
error[E0268]: `toInt` reads `80a`, which is not an int: an optional sign, then
decimal digits
```

### E0269: values with no order, or that cannot be keys {#e0269}

Sorting takes strings, numbers and other values with an order; sort records by a field with
`sortBy(x -> x.field)`. The keys of `toMap` and `groupBy` are strings or ints.

```fettle
val flags = [true, false].sort()
```

```
error[E0269]: `sort` orders strings, ints, paths, modes, durations, sizes or
versions, and its elements are a `bool`
```

### E0270: a value with no text form {#e0270}

`toString()` writes single values. Join a list with `mkString(", ")`, and write a record with an
encoder such as `toJson`.

```fettle
val text = [80, 443].toString()
```

```
error[E0270]: `toString` writes a string, an int, a bool, a path, a mode, a
duration or a size, not a `[int]`
```

### E0271: a value an encoder cannot write {#e0271}

`toJson`, `toYaml`, `toToml` and `toIni` write data. A command and a reference to a resource are not
data; pass a string made from them.

```fettle
val text = cmd"ls".toJson()
```

```
error[E0271]: `toJson` writes strings, ints, bools, paths, modes, durations,
sizes, versions, lists, sets, maps, records and `none`, and this is a `Command`
```

### E0272: a shape TOML or INI has no form for {#e0272}

At its top, TOML is a table, so `toToml` takes a map or a record; `toIni` takes keys with single
values, at the top or in sections. Join a list for INI with `mkString`.

```fettle
val text = [1, 2].toToml()
```

```
error[E0272]: `toToml` writes a table, a map or a record, and this is a `[int]`
```

### E0273: text that is not base64 {#e0273}

`fromBase64()` reads standard base64, padded with `=`, whose bytes are UTF-8 text.

```fettle
val text = "not base64!".fromBase64()
```

```
error[E0273]: `fromBase64` reads `not base64!`, which is not base64: not a
character of the encoding at index 3
```

### E0274: a name or value INI cannot hold {#e0274}

A section's name has no `]`, a key no `=`, and neither they nor a value a line break. Change the
name, or write the file from a template.

```fettle
file "/etc/app.ini"
  content = { "a=b": 1 }.toIni()
```

```
error[E0274]: `toIni` cannot write the key "a=b": a key is not empty, has no
`=`, no line break and no space at either end, and does not begin with `[`, `;`
or `#`
```

### E0292: text that is not a version {#e0292}

`version(…)` reads the versions `dpkg` does: they begin with a digit, as `2.4.1-1`. Take the number
out of longer text with a regex's `find`.

```fettle
val v = version("latest")
```

```
error[E0292]: `version` reads `latest`, which is not a Debian version: its
upstream version `latest` does not begin with a digit
```

### E0314: a host's program takes too long {#e0314}

Working out one host's resources took more steps than fettle allows, or a range has too many
numbers. Look for a very large range, or loops inside loops.

```fettle
for n in 1..100000000
  file "/srv/$n"
```

```
error[E0314]: this range has more than 1000000 ints
```

### E0346: a negative indent {#e0346}

The width given to `indent` is a number of spaces, 0 or more.

```fettle
val text = "a".indent(-2)
```

```
error[E0346]: `indent` takes how many spaces to put before each line, 0 or more
```

### E0347: a salt that cannot be used {#e0347}

A password hash's salt has the characters and length the message names. Use a fixed salt of that
form, so that every run gives the same hash.

```fettle
val hash = "password".passwordHash("a salt")
```

```
error[E0347]: `passwordHash`'s salt is written in `./0-9A-Za-z`, and `a salt` is
not
```

### E0348: text that is not a network or an address {#e0348}

A network is written in CIDR form, `203.0.113.0/24`, and an address with no `/`.

```fettle
val inside = "203.0.113.10".inNetwork("203.0.113.0/99")
```

```
error[E0348]: `203.0.113.0/99` is not a network: its prefix length is 0 to 32
```

### E0349: text that is not a bool {#e0349}

The message lists the words that are read as true and false.

```fettle
val enabled = "maybe".toBool()
```

```
error[E0349]: `toBool` reads `maybe`, which is not a bool: `true`, `yes`, `on`
or `1`, or `false`, `no`, `off` or `0`
```

### E0353: text that is not JSON {#e0353}

The message says where the text stops being JSON.

```fettle
val config = "{ port: 80 }".fromJson()
```

```
error[E0353]: `fromJson` reads text that is not JSON: unexpected 'p' where an
object's key was expected at line 1, column 3
```

### E0470: an empty comment marker {#e0470}

`comment` puts a marker before each line, or around the text, and an empty one makes no comment.

```fettle
val text = "managed by fettle".comment("")
```

```
error[E0470]: `comment`'s marker is empty, so the lines would not be a comment:
give the file's comment marker, such as "#" or "//"
```

### E0471: text that would end its comment {#e0471}

The text holds the marker that closes the comment around it, so the rest would be read as
configuration. Change the text or the marker.

```fettle
val text = "a */ b".comment("/*", "*/")
```

```
error[E0471]: the text holds `*/`, which would end the comment early
```

## Regexes {#regexes}

Patterns written as `re"…"` or in a string, and functions given their groups.

### E0325: a pattern that is not a regex {#e0325}

The message says what is wrong and where. In `re"…"` a backslash is the regex's own; in a string it
is written `\\`.

```fettle
val m = "v1".find(re"v(\d+")
```

```
error[E0325]: `v(\d+` is not a valid regex: Unclosed group near index 5
```

### E0326: a function of groups needs a regex literal {#e0326}

`fettle check` counts the pattern's groups to check the function given them, which it can only do
for `re"…"`.

```fettle
replaceInFile "/etc/app.conf"
  pattern = "^port=(.*)$$"
  replacement = (port) -> "port = $port"
```

```
error[E0326]: a `replacement` function needs the groups of `pattern`, and a
pattern in a `string` has them only at evaluation
```

### E0327: `groups` on a pattern with none {#e0327}

`groups` answers what the pattern's `(…)` took. Put parentheses around the part wanted, or use
`find` for the whole match.

```fettle
val m = "v1".groups(re"v\d+")
```

```
error[E0327]: `groups` answers a pattern's groups, and this pattern has none
```

### E0328: a function with the wrong number of groups {#e0328}

The function takes one parameter for each group of the pattern, in order.

```fettle
replaceInFile "/etc/app.conf"
  pattern = re"^(\w+)=(\w+)$"
  replacement = (key) -> "$key = on"
```

```
error[E0328]: `pattern` gives the function two strings, its two groups, and the
function takes one
```

### E0329: a regex backtracks too much {#e0329}

The pattern has too many ways to match this text, usually a repetition inside a repetition. Make one
possessive (`a++`) or a group atomic (`(?>…)`).

```fettle
val text = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaab"
if text.matches(re"(a|aa)+c\1")
  directory "/srv/app"
```

```
error[E0329]: pattern `(a|aa)+c\1` backtracked too far on a 44-character input,
past its budget of 10000000 steps; make a repetition possessive (`a++`) or a
group atomic (`(?>…)`)
```

### E0330: a group used as a value {#e0330}

A `replacement` function's text is made before the file is read, so its groups can only be put into
it, with `$name` or `+`. It cannot compare or change them.

```fettle
replaceInFile "/etc/app.conf"
  pattern = re"^name=(\w+)$"
  replacement = (name) -> name.toUpper()
```

```
error[E0330]: `name` is a group of `pattern`, and a `replacement` function only
puts its groups into its text
```

### E0381: a tuple pattern for a regex's groups {#e0381}

Each group is one string. Write a name for each: `(key, value) -> …`, not `((key, value)) -> …`.

```fettle
val text = "ab".replaceAll(re"(a)(b)", ((p, q), w) -> p)
```

```
error[E0381]: a pattern's groups are each a `string`, given to a name: a tuple
cannot take one apart
```

## Commands {#commands}

Command strings `cmd"…"`, shell text `sh"…"`, and what is put into them.

### E0240: `cmd` with no program {#e0240}

`cmd(…)` takes a program, then its arguments.

```fettle
command "list"
  run = cmd()
  always = true
```

```
error[E0240]: `cmd` needs a program
```

### E0244: an interpolation the shell would misread {#e0244}

In shell text, a value cannot be put inside single quotes or after a backslash, where it could not
be quoted safely. Leave the quotes out: fettle quotes the value.

```fettle
command "greet"
  run = sh"echo 'Hello ${host.name}'"
  always = true
```

```
error[E0244]: an interpolation cannot stand inside single quotes in shell text,
where no escaping is possible
```

### E0284: a command string with no program {#e0284}

`cmd"…"` begins with the program to run.

```fettle
command "list"
  run = cmd""
  always = true
```

```
error[E0284]: a command string needs a program
```

### E0285: shell syntax in a command string {#e0285}

`cmd"…"` runs one program with no shell, so there are no pipes, redirections or `&&`. Write `sh"…"`
where the shell is wanted, or put the character in single quotes.

```fettle
command "list"
  run = cmd"ls /srv | wc -l"
  always = true
```

```
error[E0285]: `|` is shell syntax, but a command string runs no shell
```

### E0286: quotes in a command string {#e0286}

A single quote needs its partner, and a double quote is not one of a command string's quotes: put a
word holding spaces in single quotes.

```fettle
command "greet"
  run = cmd"echo 'hello"
  always = true
```

```
error[E0286]: a single quote in a command string is never closed
```

### E0287: a list joined to other text in a command {#e0287}

A list becomes one word for each element, so it stands alone between spaces, outside quotes. Build a
single word with `mkString`.

```fettle
val names = ["a", "b"]
command "make"
  run = cmd"touch /srv/$names"
  always = true
```

```
error[E0287]: a list in a command string splices its elements in as words, so it
must be a whole word
```

### E0320: a value that cannot be a shell word {#e0320}

A command's word cannot hold a NUL byte. Remove it from the value.

```fettle
val name = "a\0b"
command "greet"
  run = sh"echo $name"
  always = true
```

```
error[E0320]: the word `a\0b` holds a NUL character, which no shell word can
carry
```

### E0432: standard input for a command that takes none {#e0432}

A `validate`, the guards `unless` and `onlyIf`, and the `command` of a `cron` take no `.stdin(…)`.
Have the command read a file, or write the pipe in the command itself, as `sh"… | …"`.

```fettle
cron "import"
  schedule = "@daily"
  command = cmd"/srv/app/import".stdin("all\n")
```

```
error[E0432]: a cron job's `command` takes no standard input
```

## Templates {#templates}

Errors in a `.tmpl` file point into that file.

### E0117: a template comment is never closed {#e0117}

An `@/*` needs a `*/`.

```fettle-template
@params()
@/* written by fettle
listen 443;
```

```
error[E0117]: this template comment is never closed
```

### E0153: `@end` closes nothing {#e0153}

There are more `@end`s than `@if`s and `@for`s. Remove it, or restore the block it closed.

```fettle-template
@params()
listen 443;
@end
```

```
error[E0153]: `@end` closes no block
```

### E0154: a template block is never closed {#e0154}

Every `@if` and `@for` has an `@end`; an `@else if` does not need one of its own.

```fettle-template
@params()
@if host.name == "web1"
listen 443;
```

```
error[E0154]: this `@if` is never closed
```

### E0155: a misplaced `@else` {#e0155}

An `@else` belongs to an `@if` still open, and comes last in it.

```fettle-template
@params()
listen 443;
@else
listen 80;
@end
```

```
error[E0155]: `@else` is outside an `@if`
```

### E0243: `render` finds no template {#e0243}

The first argument is the template's file name in quotes, read relative to the file that renders it.

```fettle
file "/etc/app.conf"
  content = render("app.conf.tmpl")
```

```
error[E0243]: there is no template `app.conf.tmpl`
```

### E0319: a template is gone when the host is planned {#e0319}

The template that `render` names is not among the files read. See [E0243](#e0243).

### E0345: a template renders itself {#e0345}

It does so directly or by way of another. Put the common text in a third template that renders
neither.

```fettle-template
@params()
listen 443;
${render("t.tmpl")}
```

```
error[E0345]: this template renders itself, and a template's text must come to
an end: t.tmpl -> t.tmpl
```

## Inventory: groups and hosts {#inventory}

The hosts, their settings and what is applied to them. See [reaching a host](reaching-a-host.md).

### E0156: a host outside a group {#e0156}

A `host` line stands indented under a `group`.

```fettle
host web1 at "203.0.113.10"
```

```
error[E0156]: a host must be declared inside a group
```

### E0208: a host lacks a group's setting {#e0208}

The group's type has a field with no default, and neither the host nor the group sets it.

```fettle
data WebVars(domain: string)

group web: WebVars
  host web1 at "203.0.113.10"
```

```
error[E0208]: host `web1` of group `web` sets no `domain`
```

### E0236: `apply` of something that is not a role {#e0236}

Only a call of a `role` may stand after `->` in an `apply`. Put a resource inside a role.

```fettle
port() -> int = 80

group web
  host web1 at "203.0.113.10"

apply web -> port()
```

```
error[E0236]: `port` is not a role, so it cannot be applied
```

### E0310: the host asked for is not in the inventory {#e0310}

`fettle graph --host` names a host that no group holds. Check the spelling, and the directory the
command was given.

### E0311: a name is gone when the host is planned {#e0311}

Something the program names was not found while a host's resources were worked out. `fettle check`
reports the same mistake first, as [E0201](#e0201) or [E0236](#e0236).

## Resources {#resources}

What a resource's block may hold, and how resources refer to one another. See
[resource kinds](kinds/_index.md) and
[plan and apply](plan-and-apply.md).

### E0202: an unknown field or method {#e0202}

The kind, record or value has no field, method or setting of this name. The help suggests a near
one.

```fettle
file "/etc/motd"
  contents = "Welcome"
```

```
error[E0202]: `file` has no field `contents`
```

### E0207: a field is given the wrong type {#e0207}

The message names the field's type and the type given.

```fettle
file "/etc/motd"
  mode = "0600"
```

```
error[E0207]: the field `mode` of `file` is a `mode`, but this is a `string`
```

### E0213: a reference to something that is not a resource {#e0213}

`on` and `after` take resources. Bind the resource with `val name = kind …` and use that name.

```fettle
val path = "/etc/app.conf"
service "app"
  running = true
  on path -> restart
```

```
error[E0213]: `on` names resources, and this is a `string`
```

### E0214: an unknown action {#e0214}

After `on … ->` stands an action that the kind has; the message's note lists them.

```fettle
val conf = file "/etc/app.conf"
service "app"
  on conf -> reboot
```

```
error[E0214]: `service` has no action `reboot`
```

### E0218: a resource is declared twice in one role {#e0218}

Two resources of one kind and title differ. Declare it once.

```fettle
file "/etc/motd"
  mode = 0o644
file "/etc/motd"
  mode = 0o600
```

```
error[E0218]: `file /etc/motd` is declared twice in this role with different
fields
```

### E0219: a `for` over something that cannot be gone through {#e0219}

`for` takes a list, a set, a map or a range such as `1..3`.

```fettle
for port in 80
  directory "/srv/$port"
```

```
error[E0219]: `for` ranges over a list, a set, a map or a range of ints, not an
`int`
```

### E0222: a command with no guard {#e0222}

A `command` would run on every apply. Say when it has nothing to do, with `creates`, `removes`,
`unless` or `onlyIf`; run it only on a change, with `on … -> run`; or say `always = true`.

```fettle
command "migrate"
  run = cmd"/srv/app/migrate"
```

```
error[E0222]: a `command` with no guard runs on every apply
```

With `always = false` and nothing else to say when it runs, a command would never run. Leave `always`
out and give the command a guard or a trigger, or, for one that is to run on some hosts only, put it
under an `if` with `always = true`. In a `before`, `rescue` or `always` section leave it out, as the
command runs when its section does.

```fettle
command "migrate"
  run = cmd"/srv/app/migrate"
  always = false
```

```
error[E0222]: a `command` with `always = false`, no guard and no trigger never
runs
```

An `always` that a program computes, from a role's parameter or a fact, is checked when the host is
planned.

### E0234: a line that does not belong in this block {#e0234}

A resource's block holds its fields, `on` and `after`; an inventory's holds settings. Move the line
out to where it belongs. A resource, a `val`, a `for` or an `if` inside a resource's block goes
before that resource; a field that depends on a condition is written `mode = if … then … else …`.

```fettle
val conf = file "/etc/app.conf"
on conf -> restart
```

```
error[E0234]: `on` belongs in a resource's block
```

### E0245: a resource lacks a field it needs {#e0245}

The message names the field, or the fields of which one is needed. Some are needed only by a resource
that is not `present = false`, as a `symlink` needs its `target`, or beside another field, as the
`key` of a repository needs its `keySha256`.

```fettle
cron "backup"
  command = cmd"/srv/app/backup"
```

```
error[E0245]: a `cron` needs the field `schedule`
```

### E0293: `okStatus` names no possible exit status {#e0293}

A list of one or more numbers from 0 to 255.

```fettle
command "check"
  run = cmd"/srv/app/check"
  always = true
  okStatus = [0, 256]
```

```
error[E0293]: `okStatus` lists the exit statuses, 0 to 255, a command succeeds
with, and 256 is outside 0 to 255
```

### E0294: an empty `failIfOutputHas` {#e0294}

Every output holds the empty text, so the command would always fail. Give the text that marks a
failure.

```fettle
command "check"
  run = cmd"/srv/app/check"
  always = true
  failIfOutputHas = ""
```

```
error[E0294]: `failIfOutputHas` is empty, and every output holds the empty text
```

### E0296: a `waitFor` with nothing it can wait for {#e0296}

The title is `port <n>`, a URL, or an absolute path.

```fettle
waitFor "app"
```

```
error[E0296]: a `waitFor` is titled by what it waits for, `port <number>`, an
`http://` or `https://` URL, or an absolute path, and `app` is none of them
```

### E0297: a `waitFor` field of another form {#e0297}

Waits for a port, a URL and a path each read fields of their own, and none takes `retries`: use
`timeout`.

```fettle
waitFor "/run/app.sock"
  status = 200
```

```
error[E0297]: `status` is the HTTP status a URL answers with, and this `waitFor`
waits for no URL
```

### E0298: a `retries` or `waitFor` value out of range {#e0298}

`retries` is 0 or more; a `status` is 100 to 599; `address` and `contains` are texts that can be
tested.

```fettle
command "fetch"
  run = cmd"/srv/app/fetch"
  always = true
  retries = -1
```

```
error[E0298]: `retries` is how many times a failed change is tried again, 0 or
more, and this is -1
```

### E0366: an empty `status` list {#e0366}

No status would ever do. List those that will, or leave `status` out.

```fettle
waitFor "http://localhost:8000/health"
  status = []
```

```
error[E0366]: `status` lists the HTTP statuses that will do, and this list is
empty
```

### E0401: a host gets one resource twice, with different fields {#e0401}

Two roles, or two calls of one, declare it, and the note shows the fields that differ. Declare it in
one role, or make the two alike.

```fettle
role motd(text: string)
  file "/etc/motd"
    content = text

group web
  host web1 at "203.0.113.10"

apply web -> motd("Welcome")
apply web -> motd("Keep out")
```

```
error[E0401]: `file /etc/motd` is declared twice with different fields
```

### E0402: resources that wait for each other {#e0402}

Each is to be applied after the other, by `after`, `on` by a value of one used in the other, or
because one is a directory the other is in. The message follows the cycle: remove one of its links.

```fettle
val page = file "/srv/app/index.html"
directory "/srv/app"
  after page
```

```
error[E0402]: the resources form an ordering cycle: file /srv/app/index.html ->
directory /srv/app -> file /srv/app/index.html
```

### E0405: a resource triggers its own action {#e0405}

An `on` names the resource whose block it is in, or a group holding it. Name the ones whose change
calls for the action.

### E0472: an `at` block names no host of the inventory {#e0472}

The [target](at-blocks.md) is a host or a group of the inventory, or `localhost`. A name written out is
found by `fettle check`, a computed one when the host is planned.

```fettle
at lb9
  command "drain web1"
    run = cmd"lb disable web1"
    always = true
```

```
error[E0472]: the inventory has no host or group `lb9`
```

### E0473: an `at` or `once` block inside another {#e0473}

An [`at`](at-blocks.md) block holds neither an `at` nor a `once`, and a `once` holds no `once`, not in a role
they call either. Write two `at` blocks one after the other. For something done once for the whole run at another
host, write the `at` inside the `once`. In a `once`, drop the inner one: one host already does the whole of
the outer block.

```fettle
at lb1
  once
    command "announce"
      run = cmd"/usr/local/bin/announce"
      always = true
```

```
error[E0473]: a `once` block cannot stand inside an `at` block
```

### E0474: a resource is in a `once` block and outside it {#e0474}

One host applies what a `once` block holds, and every host the rest, so a resource stands in one
place. Two `once` blocks holding it are this error too.

```fettle
directory "/srv/app"
once
  directory "/srv/app"
```

```
error[E0474]: `directory /srv/app` is declared both inside a `once` block and
outside it
```

### E0493: a recovery section waits for a resource outside it {#e0493}

In a `before`, `rescue` or `always` section, `on` and `after` name only what the section itself
declares. Declare the resource there too, or leave out the `on` or `after`: a section runs at its
own time.

```fettle
val conf = file "/etc/app.conf"
  content = "port = 80"
try
  package "app"
rescue
  service "app"
    running = true
    on conf -> restart
```

```
error[E0493]: `on` in a section names `conf`, which the section does not
declare, so it is not applied with it
```

### E0494: a `reboot` or `try` in a recovery section {#e0494}

A `before`, `rescue` or `always` section holds neither, itself or through a role it calls: a host is
never restarted after a failure. Put the `reboot` after the block, and an inner `try` in the outer
one's `try`.

```fettle
try
  package "app"
always
  reboot "if needed"
```

```
error[E0494]: a `before`, `rescue` or `always` cannot restart the host: a host
is never restarted after a failure
```

### E0495: a `once` block in a recovery section {#e0495}

These sections run on each host for itself, and only sometimes, so the other hosts could wait for a
`once` step that never runs. Put the `once` block outside them.

```fettle
try
  package "app"
always
  once
    command "report"
      run = cmd"/srv/app/report"
      always = true
```

```
error[E0495]: a `before`, `rescue` or `always` runs on each host for itself, and
only sometimes, so the other hosts could wait for a `once` block that never runs
```

### E0555: resources under a pattern that is not one name {#e0555}

A `val` names a resource, or all the resources of a [block](language.md#naming-a-blocks-resources) or
a role call together, with one name. It cannot give each a name of its own.

```fettle
val (api, web) = for name in ["api", "web"]
  file "/etc/$name.conf"
```

```
error[E0555]: a group of resources cannot be taken apart by a pattern
```

## Files and directories {#files}

### E0211: `local` or a `source` finds no file {#e0211}

`local(…)` and a `source` read a file on the machine fettle runs on, by its path from the project's
root (in a package, from the package's), wherever you run fettle. A note says where the file was
looked for. The `source` of a `directory` is a directory, and that of a `file` or an `archive` a
file; the other way round is this error too. `~` is not your home directory in these paths.

```fettle
file "/etc/app.conf"
  content = local("files/app.conf")
```

```
error[E0211]: `local` reads `files/app.conf`, which does not exist
```

### E0212: `staged` outside a `validate` {#e0212}

`staged` is the path of the new file before it is put in place, which only a `validate` command has.

```fettle
command "test"
  run = cmd"nginx -t -c $staged"
  always = true
```

```
error[E0212]: `staged` exists only inside a `validate`
```

### E0256: a pattern the hosts' `awk`s lack or read differently {#e0256}

`insertAfter` and `insertBefore`, and the `replaces` of a `lineInFile`, match whole lines on the host.
fettle reads the pattern itself, on your machine, and refuses what the hosts' `awk`s do not have or
read differently: back-references, `\b`, `\<`, lazy repetitions such as `a+?`, an unknown class, a `^`
or `$` in the middle, more than 255 repetitions, and a bracket that is not closed.
[Patterns of whole lines](kinds/file-edits.md#patterns-of-whole-lines) lists what can be written. The
message names the part to change.

```fettle
lineInFile "/etc/app.conf"
  line = "port = 80"
  insertAfter = "^port("
```

```
error[E0256]: a `(` of `insertAfter` is never closed
```

### E0261: a marker that cannot be one line {#e0261}

A `blockInFile`'s markers are each one line of the file, and `name`, `comment` and `commentEnd` are
parts of them.

```fettle
blockInFile "/etc/hosts"
  block = "203.0.113.10 web1"
  name = "web\nhosts"
```

```
error[E0261]: `name` is part of a marker line, and this holds a line break
```

### E0262: two placements for a line or block {#e0262}

One of `insertAfter`, `insertBefore` and `atStart` says where it goes.

```fettle
lineInFile "/etc/app.conf"
  line = "port = 80"
  insertAfter = "^name"
  atStart = true
```

```
error[E0262]: a `lineInFile` is placed by one of `insertAfter`, `insertBefore`
and `atStart`, and this is a second
```

### E0263: a directory's fields contradict each other {#e0263}

`fileMode` needs a `source` or `recurse`, and a directory with `present = false` takes neither
`source` nor `purge`.

```fettle
directory "/srv/app"
  fileMode = 0o644
```

```
error[E0263]: `fileMode` is the mode of the files a `source` tree copies, or
that `recurse` reaches
```

### E0264: a directory that `purge` will not empty {#e0264}

`purge` removes what the program does not declare, and is refused for a directory of the system
itself. Purge one below it that the program owns.

```fettle
directory "/etc"
  purge = true
```

```
error[E0264]: `purge` refuses `/etc`, which holds what the system or its users
need
```

### E0318: a computed `local` or `source` finds no file {#e0318}

[E0211](#e0211) for a path known only when the host is planned. The message has the path that was
made, and a note where the file was looked for. When a file `local(…)` names is there and still
cannot be read, look at its permissions.

```fettle
role page(name: string)
  file "/srv/www/index.html"
    source = "files/${name}.html"

apply web -> page("home")
```

```
error[E0318]: `source` reads `files/home.html`, which does not exist
```

### E0331: lines and replacements in the wrong order {#e0331}

A `replaceInFile` comes after the lines and blocks of its path, and those after its settings, so
that the file settles in one run. Move the one named further down.

```fettle
replaceInFile "/etc/app.conf"
  pattern = re"^port=.*$"
  replacement = "port=80"
lineInFile "/etc/app.conf"
  line = "name=app"
```

```
error[E0331]: `lineInFile /etc/app.conf "name=app"` is declared after
`replaceInFile /etc/app.conf "^port=.*$"`, and a `replaceInFile` comes after the
lines and blocks of its path
```

### E0390: an INI separator other than `=` {#e0390}

The `separator` of an `iniSetting` is `=`, with the spaces or tabs wanted around it.

```fettle
iniSetting "/etc/app.ini"
  section = "app"
  option = "port"
  value = "80"
  separator = ":"
```

```
error[E0390]: `separator` is `=` with spaces or tabs around it, such as `" = "`
or `"="`, not `:`
```

### E0391: an INI option that cannot be written {#e0391}

The message says what the option's name cannot hold.

```fettle
iniSetting "/etc/app.ini"
  section = "app"
  option = "a=b"
  value = "1"
```

```
error[E0391]: `option` holds `=`, which ends an option's name
```

### E0392: an INI section that cannot be written {#e0392}

The message says what the section's name cannot hold.

```fettle
iniSetting "/etc/app.ini"
  section = "a]"
  option = "port"
  value = "80"
```

```
error[E0392]: `section` holds `]`, which ends a section header
```

### E0393: an INI value that cannot be written {#e0393}

The message says what the value cannot hold: a line break, for one.

```fettle
iniSetting "/etc/app.ini"
  section = "app"
  option = "port"
  value = "80\n81"
```

```
error[E0393]: `value` is part of one line, and this holds a line break
```

### E0403: a file declared whole and in part {#e0403}

One resource gives the path its whole content, and another edits a line, block or setting of it. Put
the edit into the content, or leave `content` out.

```fettle
file "/etc/app.conf"
  content = "port = 80"
lineInFile "/etc/app.conf"
  line = "name = app"
```

```
error[E0403]: `lineInFile /etc/app.conf "name = app"` edits a line of a path
that `file /etc/app.conf` declares whole
```

### E0404: one resource undoes another {#e0404}

One removes or replaces a line that the other declares, so each run would change it twice. Remove
one of them.

```fettle
lineInFile "/etc/app.conf"
  line = "port = 80"
lineInFile "/etc/app.conf"
  line = "port = 443"
  replaces = "port = 80"
```

```
error[E0404]: `lineInFile /etc/app.conf "port = 443"` replaces the line
`lineInFile /etc/app.conf "port = 80"` declares, so each would undo the other on
every run
```

### E0510: `recurse` with nothing to do {#e0510}

`recurse` gives everything in the directory the `owner`, `group` or modes declared. Declare one, or
leave `recurse` out.

```fettle
directory "/srv/app"
  recurse = true
```

```
error[E0510]: `recurse` has nothing to hand down: no `owner`, `group`, `mode` or
`fileMode`
```

### E0511: a directory that `recurse` will not go into {#e0511}

It is refused for a directory of the system itself. Recurse into one below it that the program owns.

```fettle
directory "/etc"
  owner = "root"
  recurse = true
```

```
error[E0511]: `recurse` refuses `/etc`, which the system or other programs share
```

### E0512: modes that do not suit a whole tree {#e0512}

A directory that can be read needs its execute bit too, and set-id bits are not given to a whole
tree. Give `mode` an `x` for each `r`, as `0o750`, and the files a `fileMode`.

```fettle
directory "/srv/app"
  owner = "deploy"
  mode = 0o640
  recurse = true
```

```
error[E0512]: `mode` is the mode of every subdirectory, and this one lets some
users list one but not enter it
```

### E0430: two sources for one thing {#e0430}

A `file` gets its text from `content` or from `source`. In the same way an `archive` takes `url` or
`source`, and an `rpmRepository` `metalink` or `mirrorlist`. Keep one.

```fettle
file "/etc/motd"
  content = "Welcome\n"
  source = "files/motd"
```

```
error[E0430]: a file takes `content` or `source`, not both
```

### E0431: a `validate` that does not name the file {#e0431}

The new content is checked before it is at its path, in a copy beside it. Give the command that copy:
write `staged` where the command takes the file, as in `cmd("visudo", "-cf", staged)`. `%s` stands
for the same path and may be part of a word.

```fettle
file "/etc/nginx/nginx.conf"
  source = "files/nginx.conf"
  validate = cmd"nginx -t"
```

```
error[E0431]: a `validate` command names the file it checks, as `staged` or `%s`
```

### E0436: a line or block that cannot be written {#e0436}

The `line` of a `lineInFile` and the `command` of a `cron` are each one line. The `block` of a
`blockInFile` may have several, and none of them is one of its own markers.

```fettle
lineInFile "/etc/hosts"
  line = "203.0.113.10 web1\n"
```

```
error[E0436]: `line` is one line, and this holds a line break
```

## Packages and services {#packages}

### E0295: an `upgrade` that is neither safe nor full {#e0295}

The title is one of those two words.

```fettle
upgrade "all"
```

```
error[E0295]: an `upgrade` is titled by its mode, `safe` (no package is removed
unless an upgraded one replaces it) or `full` (what the upgrade needs may be
installed or removed), and `all` is neither
```

### E0400: a package held and removed {#e0400}

A package that is not there cannot be held. Leave `hold` out, or say `hold = false` to release a
hold first.

```fettle
package "nginx"
  present = false
  hold = true
```

```
error[E0400]: a package declared `present = false` is removed, so it cannot be
held (`hold = true`)
```

### E0406: a package held and kept at the latest version {#e0406}

A hold stops the upgrades `version = "latest"` asks for. Name an exact version, or leave it out.

```fettle
package "nginx"
  version = "latest"
  hold = true
```

```
error[E0406]: a held package is kept at its version, so it cannot also be
`version = "latest"`
```

### E0407: an unknown debconf type {#e0407}

`debconf-get-selections`, of the package `debconf-utils`, prints each question's type.

```fettle
debconf "postfix/mailname"
  type = "words"
  value = "app.example.com"
```

```
error[E0407]: `words` is not a debconf question's type (`boolean`, `error`,
`multiselect`, `note`, `password`, `select`, `string`, `text`, `title`)
```

### E0408: a title that names no debconf question {#e0408}

The title is `<owner>/<name>`. `debconf-show <package>` lists a package's questions.

```fettle
debconf "postfix"
  type = "string"
  value = "app.example.com"
```

```
error[E0408]: `postfix` is not a debconf question: one is named
`<owner>/<name>`, as `debconf-show <package>` lists them (`tzdata/Areas`)
```

### E0409: a value that does not answer its question {#e0409}

A `boolean` takes `true` or `false`; the message says what each other type takes.

```fettle
debconf "postfix/enabled"
  type = "boolean"
  value = "yes"
```

```
error[E0409]: a `boolean` question is answered `"true"` or `"false"`, and this
is `"yes"`
```

### E0410: a masked service that is to run {#e0410}

A masked service cannot be started or enabled. Say `masked = false`, or leave out `running` and
`enabled`.

```fettle
service "nginx"
  masked = true
  running = true
```

```
error[E0410]: a masked service is never started, so `masked = true` and `running
= true` contradict each other
```

### E0415: a package installed from more than one file {#e0415}

A package comes from one of `source` (a file of the project), `path` (on the host) and `url`
([packages from a file](kinds/package-files.md)). Keep one.

```fettle
package "acme-worker"
  path = "/srv/acme-worker_1.0_all.deb"
  url = "https://example.com/acme-worker_1.0_all.deb"
```

```
error[E0415]: a package is installed from one file, and this one names `path`
and `url`
```

### E0416: a package file fettle does not install {#e0416}

A file is installed with apt (.deb), dnf and zypper (.rpm). On Alpine, Arch Linux and FreeBSD, install
the package by name from a repository, which may be your own.

```fettle
package "acme-worker"
  path = "/srv/acme-worker-1.0-r0.apk"
```

```
error[E0416]: fettle installs a package from a .deb file (apt) or an .rpm file
(dnf, zypper), and not with apk: there, install it by name from a repository
```

### E0417: a package's URL with nothing to check it by {#e0417}

Add the file's `sha256`, or `sha256From` with the URL of its published checksum file. An .rpm may do without,
as its [signature](kinds/package-files.md#signatures) is checked, but not with `gpgcheck = false`.

```fettle
package "acme-worker"
  url = "https://example.com/acme-worker_1.0_all.deb"
```

```
error[E0417]: a package's `url` needs `sha256` or `sha256From`; only an .rpm
file, whose signature is checked, may do without
```

### E0418: a field that does not fit a package's file {#e0418}

`gpgcheck` is for an .rpm, `sha256From` for a `url`, and `sha256`, `sha256From` and `gpgcheck` for a package
that names a file. One declared `present = false` is removed by its name and takes no file. Remove the field
the message names.

```fettle
package "acme-worker"
  path = "/srv/acme-worker_1.0_all.deb"
  gpgcheck = false
```

```
error[E0418]: `gpgcheck` is for an .rpm file: a .deb file carries no signature
that apt checks
```

### E0419: a package file kept at the latest version {#e0419}

The file has one version. Leave `version` out: a file with a newer version upgrades the package, and a newer
one on the host [is kept](kinds/package-files.md#versions).

```fettle
package "acme-worker"
  path = "/srv/acme-worker_1.0_all.deb"
  version = "latest"
```

```
error[E0419]: a package installed from a file has the file's version, so it
cannot be `version = "latest"`
```

### E0435: a repository field that cannot be written {#e0435}

The title of an `aptRepository` or an `rpmRepository` names its file, and a field is a value in that
file. The message names the field, or says what the title may be. An `aptRepository` with no
`components` is one whose `suites` are paths, each ending in `/`.

```fettle
rpmRepository "my repo"
  baseurl = "https://repo.example.com/el9"
  gpgcheck = false
```

```
error[E0435]: `my repo` is not a repository id (letters, digits, `_`, `-` and
`.`)
```

### E0439: text that is not a package's or a service's name {#e0439}

A resource is one package or one service: give each its own. A package's `version` is one version, or
`"latest"`.

```fettle
package "nginx php-fpm"
```

```
error[E0439]: `nginx php-fpm` is not a package name
```

## System settings {#system}

Cron, kernel, locale, mounts, SELinux and reboots.

### E0254: a cron job's name that cannot be used {#e0254}

The title is written into a comment line of the crontab, which finds the job again, so it is one
line of text.

```fettle
cron "back\nup"
  schedule = "0 3 * * *"
  command = cmd"/srv/app/backup"
```

```
error[E0254]: `back
```

### E0255: text that is not a cron schedule {#e0255}

Five fields (minute, hour, day, month, weekday), or a word such as `@daily`.

```fettle
cron "backup"
  schedule = "0 25 * * *"
  command = cmd"/srv/app/backup"
```

```
error[E0255]: this is not a cron schedule: `25` cannot be the hour (0 to 23)
```

### E0258: a variable cron cannot hold {#e0258}

A name is letters, digits and `_`, given once, and a value is one line.

```fettle
cron "backup"
  schedule = "0 3 * * *"
  command = cmd"/srv/app/backup"
  environment = { "MAIL-TO": "ops" }
```

```
error[E0258]: `MAIL-TO` is not a variable's name: a letter or `_`, then letters,
digits and `_`
```

### E0299: a kernel setting that cannot be written {#e0299}

The title is a key as `sysctl -a` lists it, and the value is one line.

```fettle
sysctl "net ipv4"
  value = "1"
```

```
error[E0299]: `net ipv4` is not a kernel setting: a sysctl key is words joined
by dots (`net.ipv4.ip_forward`), of letters, digits and `_-:@+`
```

### E0300: text that is not a host name {#e0300}

Labels of letters, digits and `-`, joined by dots.

```fettle
hostname "web_1"
```

```
error[E0300]: `web_1` is not a host name: labels of letters, digits and `-`,
joined by dots, none beginning or ending with `-`
```

### E0301: text that is not a time zone {#e0301}

A name such as `Europe/Paris`; `timedatectl list-timezones` lists them.

```fettle
timezone "Paris time"
```

```
error[E0301]: `Paris time` is not a time zone: a zone is named as under
/usr/share/zoneinfo (`UTC`, `Europe/Paris`)
```

### E0302: a mount `/etc/fstab` cannot hold {#e0302}

The mount point is an absolute path, each other field is one word, and `dump` and `pass` are 0 or
more.

```fettle
mount "/srv/data"
  src = "/dev/disk one"
  fstype = "ext4"
```

```
error[E0302]: `src` is one word of the mount's /etc/fstab line, and `/dev/disk
one` holds white space or a `#`
```

### E0350: text that is not a locale {#e0350}

A name such as `en_US.UTF-8`; `locale -a` lists those the host has.

```fettle
locale "en US"
```

```
error[E0350]: `en US` is not a locale: a locale is named as `locale -a` and
/usr/share/i18n/SUPPORTED name it (`en_US.UTF-8`, `C.UTF-8`)
```

### E0351: a removed locale as the default {#e0351}

Declare another locale the default, and leave `default` out here.

```fettle
locale "en_US.UTF-8"
  present = false
  default = true
```

```
error[E0351]: a locale declared `present = false` is removed, so it cannot be
the host's default (`default = true`)
```

### E0352: a locale that cannot be removed {#e0352}

`C`, `POSIX` and `C.UTF-8` are part of the C library.

```fettle
locale "C.UTF-8"
  present = false
```

```
error[E0352]: `C.UTF-8` is part of the C library and cannot be removed
```

### E0411: a kernel module or option that cannot be written {#e0411}

A module's name as `lsmod` lists it, and each option once, its value one word.

```fettle
kernelModule "br netfilter"
```

```
error[E0411]: `br netfilter` is not a kernel module's name: it is letters,
digits, `_` and `-`, as `lsmod` lists it (`br_netfilter`)
```

### E0412: an SELinux mode or policy that does not exist {#e0412}

The mode is `enforcing`, `permissive` or `disabled`.

```fettle
selinux "on"
```

```
error[E0412]: `on` is not an SELinux mode: it is `enforcing`, `permissive` or
`disabled`
```

### E0413: a name that is not an SELinux boolean's {#e0413}

`getsebool -a` lists them.

```fettle
seboolean "httpd can network"
  value = true
```

```
error[E0413]: `httpd can network` is not an SELinux boolean: it is letters,
digits and `_`, as `getsebool -a` lists it
```

### E0414: an SELinux file context that cannot be used {#e0414}

The message says which part is refused: the expression, its `type`, or a path to label again that
covers `/`.

```fettle
sefcontext "/srv/app(/.*)?"
  type = "httpd content"
```

```
error[E0414]: `httpd content` is not an SELinux type: it is letters, digits and
`_`, as `httpd_sys_content_t`
```

### E0450: a name that is not an environment variable's {#e0450}

Letters, digits and `_`, not beginning with a digit.

```fettle
command "build"
  run = cmd"/srv/app/build"
  always = true
  environment = { "APP-MODE": "live" }
```

```
error[E0450]: `APP-MODE` is not a variable's name: a letter or `_`, then
letters, digits and `_`
```

### E0451: an environment variable given twice {#e0451}

Keep one.

```fettle
command "build"
  run = cmd"/srv/app/build"
  always = true
  environment = { "MODE": "live", "MODE": "test" }
```

```
error[E0451]: the variable `MODE` is given twice
```

### E0540: a `reboot` with no such condition {#e0540}

The title is `if needed` or `on change`.

```fettle
reboot "now"
```

```
error[E0540]: a `reboot` is titled by when it is made, `if needed` (the system
asks for one) or `on change` (an `on … -> restart` asks for one), and `now` is
neither
```

### E0541: `retries` on a reboot {#e0541}

A restart is not tried again. Leave `retries` out.

```fettle
reboot "if needed"
  retries = 2
```

```
error[E0541]: a `reboot` tries to reach the host again every `delay` until its
`timeout`, so it takes no `retries`: give it a longer `timeout`
```

### E0542: a reboot on a change of nothing {#e0542}

`reboot "on change"` needs an `on … -> restart` that names what it waits for.

```fettle
reboot "on change"
```

```
error[E0542]: a `reboot "on change"` with no `on` never restarts the host
```

## Users and SSH keys {#users}

### E0360: a `knownHost` that is not a host name {#e0360}

The title is the name or address as `ssh` is given it, without a port or user.

```fettle
knownHost "git@example.com"
  key = "ssh-ed25519 AAAA…"
```

```
error[E0360]: a `knownHost` is titled by the host as `ssh` is given it
(`github.com`, `203.0.113.10`), its port in `port`, and `git@example.com` is not
a host name or an address
```

### E0361: a port out of range {#e0361}

A TCP port is 1 to 65535.

```fettle
knownHost "example.com"
  port = 70000
  present = false
```

```
error[E0361]: `port` is a TCP port, 1 to 65535, and this is 70000
```

### E0362: text that is not a host's public key {#e0362}

Give the lines `ssh-keyscan` prints for the host.

```fettle
knownHost "example.com"
  key = "SHA256:abc"
```

```
error[E0362]: `key` begins with `SHA256:abc`, which is not a key type OpenSSH
reads (`ssh-ed25519`, `ssh-rsa`, `ecdsa-sha2-nistp256`, …)
```

### E0363: a private key where a host's public key goes {#e0363}

Give the public key, and treat a private key that was put in a program as disclosed.

```fettle
knownHost "example.com"
  key = "-----BEGIN OPENSSH PRIVATE KEY-----"
```

```
error[E0363]: `key` is a private key; give the host's public key, as
`ssh-keyscan` prints it
```

### E0364: a known host in a file declared whole {#e0364}

A `file` gives the known-hosts file its whole content. Put the host's line there, or leave that
file's `content` out.

```fettle
file "/etc/ssh/ssh_known_hosts"
  content = ""
knownHost "example.com"
  present = false
```

```
error[E0364]: `knownHost example.com` edits the keys of a host in
/etc/ssh/ssh_known_hosts, which `file /etc/ssh/ssh_known_hosts` declares whole
```

### E0365: keys given for a host to be forgotten {#e0365}

`present = false` removes every key of the host. Drop `key`.

```fettle
knownHost "example.com"
  key = "ssh-ed25519 AAAA…"
  present = false
```

```
error[E0365]: a `knownHost` with `present = false` removes every key of the
host, and takes no `key`
```

### E0460: text that is not a public key line {#e0460}

Give the one line of the `.pub` file: a type, the key and perhaps a comment. In the `authorizedKeys`
of a `user`, each item is one such line, and an empty one is an error too.

```fettle
authorizedKey "deploy"
  key = "AAAA"
```

```
error[E0460]: `key` begins with `AAAA`, which is not a key type OpenSSH reads
(`ssh-ed25519`, `ssh-rsa`, `ecdsa-sha2-nistp256`, …)
```

### E0461: a private key where a public key goes {#e0461}

Give the `.pub` file, and treat a private key that was put in a program as disclosed.

```fettle
authorizedKey "deploy"
  key = "-----BEGIN OPENSSH PRIVATE KEY-----"
```

```
error[E0461]: `key` is a private key; give the public key, the one line of its
`.pub` file
```

### E0462: options `authorized_keys` cannot hold {#e0462}

Options are one word, joined by commas, with spaces only inside double quotes.

```fettle
authorizedKey "deploy"
  key = "ssh-ed25519 AAAA…"
  options = "no-pty no-X11-forwarding"
```

```
error[E0462]: `options` holds a space or a tab outside double quotes; options
are separated by commas, as in `no-pty,from="10.0.0.0/8"`
```

### E0463: a path that is not a file for keys {#e0463}

The `path` of an `authorizedKey` names a file. The message says why this one cannot be one.

```fettle
authorizedKey "deploy"
  key = "ssh-ed25519 AAAA…"
  path = "/etc/ssh/keys/"
```

```
error[E0463]: `path` ends with `/`, so it names a directory, not a file
```

### E0464: a key beside a user whose keys are all declared {#e0464}

The `user` lists its `authorizedKeys`, which are then the only ones. Add the key to that list, or
drop the list.

```fettle
user "deploy"
  authorizedKeys = ["ssh-ed25519 AAAA…"]
authorizedKey "deploy"
  key = "ssh-ed25519 AAAA…"
```

```
error[E0464]: `authorizedKey deploy
SHA256:v0DicafOuZ39AQ6VGmlzEDyEKdb2nDSNH8umrCWIUTU` adds a key to the
`authorized_keys` that `user deploy` declares whole with `authorizedKeys`
```

### E0465: a membership beside a user whose groups are all declared {#e0465}

The `user` lists its `groups`, which are then the only ones. Add the group to that list, or drop the
list.

```fettle
user "deploy"
  groups = ["docker"]
groupMember "sudo"
  user = "deploy"
```

```
error[E0465]: `groupMember sudo deploy` puts `deploy` in a group, and `user
deploy` declares all its groups with `groups`
```

### E0437: a name or number no account can have {#e0437}

The name of a user or a group, as a title, in the `group` and `groups` of a `user`, or in the `user`
of a `command`, `cron` or other resource. A `uid` or `gid` is 0 to 4294967294.

```fettle
user "Jane Doe"
```

```
error[E0437]: `Jane Doe` is not a user or group name: a letter or `_`, then
letters, digits, `_`, `.` or `-`, at most 32
```

### E0438: a password that is not a hash {#e0438}

A `user` takes the hash of its password. Make one from a vault's secret with
[`passwordHash`](functions.md#password-hashes), and treat a password that was put in a program as
disclosed.

```fettle
user "deploy"
  password = "correct horse"
```

```
error[E0438]: `password` is a crypt(3) hash (`$y$…`, `$6$…`, made with
`mkpasswd`), not a password
```

## Downloads, git, Python and npm {#downloads}

### E0257: a negative `stripComponents` {#e0257}

The number of leading directories to drop from an archive's paths, 0 or more.

```fettle
archive "/srv/app.tar.gz"
  url = "https://example.com/app.tar.gz"
  sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  into = "/srv"
  stripComponents = -1
```

```
error[E0257]: `stripComponents` is 0 or more, and this is -1
```

### E0265: a `revision` that is not a full commit {#e0265}

Forty hexadecimal digits: `git rev-parse <name>` prints them. To follow a name, use `branch` or
`tag`.

```fettle
gitCheckout "/srv/app"
  repo = "https://example.com/app.git"
  revision = "1a2b3c"
```

```
error[E0265]: `revision` is a commit's full SHA-1, 40 hexadecimal digits, and
`1a2b3c` is not one: a branch is followed with `branch`, a tag with `tag`
```

### E0266: a `depth` below 1 {#e0266}

Leave `depth` out for the whole history.

```fettle
gitCheckout "/srv/app"
  repo = "https://example.com/app.git"
  branch = "main"
  depth = 0
```

```
error[E0266]: `depth` is 1 or more, and this is 0
```

### E0275: text that is not a SHA-256 digest {#e0275}

Sixty-four hexadecimal digits, as `sha256sum` prints them. The `keySha256` of a repository is written
in lower case.

```fettle
download "/srv/app.tar.gz"
  url = "https://example.com/app.tar.gz"
  sha256 = "abc123"
```

```
error[E0275]: `sha256` is a SHA-256 digest, 64 hexadecimal digits, and `abc123`
is not one: what is fetched is checked against it
```

### E0440: more than one thing to check out {#e0440}

Keep one of `revision`, `branch` and `tag`.

```fettle
gitCheckout "/srv/app"
  repo = "https://example.com/app.git"
  branch = "main"
  tag = "v1.0"
```

```
error[E0440]: a `gitCheckout` checks out one commit, and this sets both `branch`
and `tag`
```

### E0441: a branch or tag name git does not take {#e0441}

The message says what is wrong with it.

```fettle
gitCheckout "/srv/app"
  repo = "https://example.com/app.git"
  branch = "my branch"
```

```
error[E0441]: `branch` is the name of a branch as git writes it (`main`,
`release/1.4`, `v1.4.0`), and `my branch` is not one
```

### E0442: two sources for one digest {#e0442}

Keep `sha256`, which pins the file in the program, or `sha256From`, which reads the digest from the
publisher.

```fettle
download "/srv/app.tar.gz"
  url = "https://example.com/app.tar.gz"
  sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  sha256From = "https://example.com/SHA256SUMS"
```

```
error[E0442]: a `download` takes its SHA-256 from `sha256` or from `sha256From`,
not both: `sha256` pins the file itself, `sha256From` names the checksum file to
read it from
```

### E0443: a digest from an address that is not HTTPS {#e0443}

A digest that could be changed on its way proves nothing.

```fettle
download "/srv/app.tar.gz"
  url = "https://example.com/app.tar.gz"
  sha256From = "http://example.com/SHA256SUMS"
```

```
error[E0443]: `sha256From` is the https URL of a checksum file, and
`http://example.com/SHA256SUMS` is not one: the file says what the download must
hash to, so it is fetched only over TLS
```

### E0433: an address nothing can be fetched from {#e0433}

A `url` begins with `https://`, `http://`, `ftp://` or `file://`, and holds no space. The `repo` of a
`gitCheckout`, a repository's `key`, and an `rpmRepository`'s `baseurl`, `metalink` and `mirrorlist`
have rules of their own, which the message gives.

```fettle
download "/srv/app.tar.gz"
  url = "example.com/app.tar.gz"
  sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
```

```
error[E0433]: `example.com/app.tar.gz` is not an https, http, ftp or file URL
```

### E0434: a name that is not an archive's {#e0434}

An `archive` is titled by where the archive itself is kept, and the end of that name says how it is
unpacked. The directory it is unpacked into is `into`.

```fettle
archive "/srv/app"
  url = "https://example.com/app.tar.gz"
  sha256 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  into = "/srv"
```

```
error[E0434]: `/srv/app` names no archive fettle unpacks: its name ends in none
of .tar.gz, .tgz, .tar.xz, .txz, .tar.bz2, .tbz2, .tbz, .tar, .zip
```

### E0550: text that is not a package for pip {#e0550}

A name, with extras in brackets and versions where wanted: `uvicorn[standard]>=0.30`.

```fettle
venv "/srv/app/venv"
  packages = ["flask 3"]
```

```
error[E0550]: `flask 3` is not a package for pip: write its name, with any
extras and version (`gunicorn==23.0.0`, `uvicorn[standard]`, `django>=5,<6`)
```

### E0551: a Python package listed twice {#e0551}

Keep one. Names that differ only in case, or in `-`, `_` and `.`, are the same package.

```fettle
venv "/srv/app/venv"
  packages = ["flask", "Flask==3.0.0"]
```

```
error[E0551]: `packages` lists `flask` twice, and a virtual environment holds
one version of a package
```

### E0552: a `python` that is no interpreter {#e0552}

A command's name, `python3.12`, or an absolute path.

```fettle
venv "/srv/app/venv"
  python = "python 3"
```

```
error[E0552]: `python` is the command or the absolute path of a Python
(`python3.12`), and `python 3` is neither
```

### E0553: text that is not an npm package's name {#e0553}

`name` or `@scope/name`. The version goes in `version`.

```fettle
npmPackage "pm2@5"
  version = "5.4.2"
```

```
error[E0553]: `pm2@5` names a version: write `npmPackage "pm2"` and in `version`
one exact version (`5.4.2`) or `latest`
```

### E0554: an npm version that is not exact {#e0554}

One version, `5.4.2`, or `latest`; not a range such as `^5.4.0` or a tag such as `next`.
`npm view "pm2@^5.4.0" version` lists the versions a range covers: write one of them. Write `latest`
for the newest at each run, or leave `version` out where any version will do.

```fettle
npmPackage "pm2"
  version = "^5.4.0"
```

```
error[E0554]: `version` is one exact version (`5.4.2`) or `latest`, and `^5.4.0`
is neither
```

## Custom kinds {#kinds}

Declaring a [kind](custom-kinds.md) of your own.

### E0276: a kind named as a built-in one {#e0276}

Give it a name of its own.

```fettle
kind file(name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0276]: `file` is a built-in resource kind, so a `kind` cannot be named so
```

### E0277: a kind lacks a part {#e0277}

A kind sets `probe`, `ok`, `apply` and `show`.

```fettle
kind note(name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
```

```
error[E0277]: the kind `note` needs `show`
```

### E0278: an unknown part of a kind {#e0278}

Beside the four it must have, a kind may set `exists`, `remove`, `makes` and `needs`, and declare
actions and `val`s.

```fettle
kind note(name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
  check = cmd"true"
```

```
error[E0278]: a kind has no part `check`
```

### E0279: a kind with no title {#e0279}

A kind's first parameter is its resource's title, a `string` or a `path`.

```fettle
kind note()
  probe = cmd"cat /srv/note"
  ok = probe.exit == 0
  apply = cmd"touch /srv/note"
  show = "a note"
```

```
error[E0279]: the kind `note` has no title: its first parameter is its title
```

### E0280: a parameter with a reserved name {#e0280}

The message says what the name already stands for in a kind or a resource's block.

```fettle
kind note(name: string, retries: int)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0280]: a kind's parameter cannot be named `retries`, which names a field
every resource has
```

### E0303: a kind's `val` named as a part {#e0303}

Give it another name.

```fettle
kind note(name: string)
  val show = "a note"
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0303]: a kind's `val` cannot be named `show`, which names one of its
parts
```

### E0304: a part reads the probe's result where there is none {#e0304}

The probe, and what must be known before it runs, are worked out from the kind's parameters alone.

```fettle
kind note(name: string)
  val text = probe.stdout
  probe = cmd"cat $text"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0304]: a kind's `probe` cannot read `text`, which reads the probe's
result
```

### E0305: a kind's `val` used above its line {#e0305}

Move the `val` up.

```fettle
kind note(name: string)
  probe = cmd"cat $target"
  val target = "/srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch $target"
  show = "a note"
```

```
error[E0305]: `target` is a `val` of the kind declared after this line
```

### E0332: a `key` parameter of a type that cannot identify {#e0332}

A plan names a resource by its keys, so each is a `string`, a `path` or an `int`.

```fettle
kind note(name: string, key tags: [string])
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0332]: a kind's `key` parameter is a `string`, a `path` or an `int`, and
`tags` is a `[string]`
```

### E0333: the title marked `key` {#e0333}

The title identifies the resource already. Remove `key`.

```fettle
kind note(key name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0333]: `name` is the title of `note`, which identifies its resources
already
```

### E0335: a `ref` to an unknown kind {#e0335}

`ref` names a built-in kind, or one the module declares or imports.

```fettle
kind note(name: string, owner: ref usr)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0335]: there is no resource kind `usr` for `ref` to name
```

### E0336: a `ref` outside a kind's parameters {#e0336}

Only a resource's field holds a reference. Elsewhere, pass the title as a `string`.

```fettle
role web(owner: ref user)
  directory "/srv/app"
```

```
error[E0336]: `ref user` is a type only of a kind's parameter, or a list or
optional value of one
```

### E0370: a kind that declares `present` {#e0370}

Every kind's resource has it. Remove the parameter, and give the kind `exists` and `remove`.

```fettle
kind note(name: string, present: bool)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
```

```
error[E0370]: the kind `note` cannot declare `present`, which every kind's
resource has
```

### E0371: a kind with `remove` and no `exists` {#e0371}

`exists` says from the probe whether there is something to remove.

```fettle
kind note(name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
  remove = cmd"rm /srv/$name"
```

```
error[E0371]: the kind `note` sets `remove` but not `exists`
```

### E0372: `present = false` on a kind that cannot remove {#e0372}

Give the kind a `remove` and an `exists`.

```fettle
kind note(name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"

role web()
  note "a"
    present = false
```

```
error[E0372]: `note` cannot remove what it makes: it sets no `remove`
```

### E0395: a kind that `needs` something other than a service {#e0395}

As `needs = service "docker"`, a service the probe has to find running.

```fettle
kind note(name: string)
  probe = cmd"cat /srv/$name"
  ok = probe.exit == 0
  apply = cmd"touch /srv/$name"
  show = "a note"
  needs = package "docker"
```

```
error[E0395]: a kind's `needs` names a service, and `package` is not `service`
```

### E0505: a kind called `at` {#e0505}

`at` followed by a string begins a [block of another host's resources](at-blocks.md). Give the kind another
name.

```fettle
kind at(name: string)
  probe = cmd"atq"
  ok = probe.stdout.contains(name)
  apply = cmd"at -f $name noon"
  show = "queue $name"
```

```
error[E0505]: a `kind` cannot be named `at`, which begins a block of another
host's resources
```

## Packages of roles {#imports}

Roles and kinds [from other repositories](packages.md).

### E0157: a module and a package of one name {#e0157}

An import could mean either. Rename the directory, or give the dependency another `name` in
`fettle.hocon`.

### E0158: a package that declares hosts {#e0158}

Hosts, and what applies to them, belong to the project. A package holds roles, kinds and functions.

It is a warning on a `group` in a tree whose own `fettle.hocon` gives a `name` in its `package`
block. If the tree is a package, move the hosts to a project of its own, such as `examples/web/`; if
it is a project, remove the `name`.

### E0282: a package names a file outside itself {#e0282}

A package's templates and files are read inside it, by paths without `..` that would leave it. A
symbolic link that leads out of the package is refused too.

### E0283: a package reads the project's secrets {#e0283}

A package may not use `secret.vault`, `secret.file`, `secret.env` or `secret.command`, which read or
run something on your machine. Give the role a parameter of type `secret`, and let the program that
uses the package say where the secret comes from.

`fettle check` reports it in the package's own directory too: see
[checking a package](packages.md#checking-a-package).

### E0324: a package's computed path leaves it {#e0324}

[E0282](#e0282) for a path known only when a host is planned, and for a link out of the package
inside a directory it copies.

## Secrets and vaults {#secrets}

See [secrets in a vault](vault.md).

### E0209: a secret where it would be seen {#e0209}

A field shown in a plan, and a command's arguments, which any user of the host can list, take no
secret. Pass it to a command on its standard input, with `.stdin(…)`.

```fettle
val token = secret.env("TOKEN")
command "login"
  run = cmd"app login $token"
  always = true
```

```
error[E0209]: a secret cannot be in a command's argument list
```

### E0210: a secret put into plain text {#e0210}

A secret is not interpolated, compared or written as JSON. `secret.concat` joins text to one, and
the result is a secret.

```fettle
val token = secret.env("TOKEN")
file "/etc/app.env"
  content = "TOKEN=$token"
```

```
error[E0210]: a secret cannot be interpolated into a string
```

### E0250: `secret.vault` finds no vault {#e0250}

The vault is read relative to the file that names it. `fettle vault create` makes one.

```fettle
file "/etc/app.key"
  content = secret.vault("secrets.vault", "key")
```

```
error[E0250]: `secret.vault` reads `secrets.vault`, which does not exist
```

### E0251: a vault lacks the secret {#e0251}

Check the name with `fettle vault view`, or add the secret with `fettle vault edit`.

### E0252: a vault cannot be read {#e0252}

The message gives the reason: the passphrase is wrong, or the file is damaged or is not a vault.

### E0253: `secret.vault` with the wrong arguments {#e0253}

It takes the vault's file and the secret's name.

```fettle
file "/etc/app.key"
  content = secret.vault("secrets.vault")
```

```
error[E0253]: `secret.vault` takes a vault's file and a secret's name, and this
gives 1 arguments
```

### E0322: a vault lacks the secret when the host is planned {#e0322}

[E0251](#e0251), for a name found missing while a host's resources were worked out.

### E0323: a vault cannot be opened when the host is planned {#e0323}

The message gives the reason, a wrong passphrase for one.

### E0501: a vault's line is not a secret {#e0501}

The text inside a vault is one secret a line, not indented: a name, `=` and a string.

### E0502: a vault gives a secret twice {#e0502}

Keep one.

### E0503: a vault's text interpolates {#e0503}

A secret's text is taken as it stands. Write `$$` for a `$` in it.

## Facts and files of a host {#facts}

What a program reads of the [host](facts.md) it is planned for.

### E0420: the facts given hold no read of a file {#e0420}

`fettle graph --facts` works without a host, and the program reads one with `host.file`. Add the
path to the facts' `files`, or plan against the host.

```fettle
if host.file("/etc/app.conf").exists
  directory "/srv/app"
```

```
error[E0420]: the facts given hold no read of `/etc/app.conf`: add it to their
`files`, or plan against the host
```

### E0421: a host's file cannot be read {#e0421}

The login may not read it. Use `become`, or read a file it may.

### E0422: a secret as the path of `host.file` {#e0422}

The path travels on a command line, where any user of the host can see it. Use a `string` or a
`path`. `fettle check` reports a secret there first, as [E0267](#e0267).

### E0490: the facts given are incomplete {#e0490}

They were written without a fact the program reads. Write them again with
`fettle facts <host> --json`.

### E0491: the host has no such interface {#e0491}

The message lists those it has. Correct the name, which differs between machines.

```fettle
val lan = host.interface("eth9")
file "/etc/lan"
  content = lan.mac.orElse("none")
```

```
error[E0491]: `web1` has no interface `eth9`: it has `eth0`, `lo`
```

### E0492: the host has no such mount {#e0492}

The message lists those it has.

```fettle
val disk = host.mount("/data")
if disk.free < 1GB
  directory "/srv/small"
```

```
error[E0492]: `web1` has no mount `/data`: it has `/`, `/boot/efi`
```

### E0506: an `at` block needs its target's facts {#e0506}

`fettle graph` reaches no host, and the program reads the facts of the block's target, by `as` or in a role
called there. [Give them](at-blocks.md#graph) as `--facts <host>=<file>`.

```fettle
at lb1 as target
  file "/etc/motd"
    content = target.name
```

```
error[E0506]: the facts of `lb1` are not given, and this block at it reads them:
add `--facts lb1=<file>`
```

## Stops the program asks for {#stops}

### E0315: `assert` or `fail` {#e0315}

The message is the program's own: a condition an `assert` states does not hold for this host, or a
`fail` was reached. The host is not planned; the others are.

```fettle
assert host.memory > 1TB else "this app needs 1 TB of memory"
```

```
error[E0315]: this app needs 1 TB of memory
```
