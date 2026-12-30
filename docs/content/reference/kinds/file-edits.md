---
title: Editing files
summary: The kinds that change part of a file, lineInFile, blockInFile, replaceInFile and iniSetting.
weight: 20
---

## lineInFile

- **Title:** path and line
- **Providers:** POSIX shell and `awk`

A `lineInFile` is one line of a file whose other lines are not the program's: a file a package
installed, or one the host's administrator keeps.

```fettle
val root = lineInFile "/etc/ssh/sshd_config"
  line = "PermitRootLogin no"
  replaces = "#?PermitRootLogin .*"
  validate = cmd("sshd", "-t", "-f", staged)

service "ssh"
  on root -> reload
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `line` | `string` | none | yes | The line, without a line break or a carriage return at its end (`E0436`) |
| `replaces` | `string` | none | no | A [pattern](#patterns-of-whole-lines) for the lines this line takes the place of |
| `insertAfter` | `string` | none | no | A pattern: a line added goes after the last line it matches |
| `insertBefore` | `string` | none | no | A pattern: a line added goes before the last line it matches |
| `atStart` | `bool` | `false` | no | A line added goes at the start of the file |
| `validate` | `Command` | none | no | A command that [checks the new content](files.md#validate) before it is put in place |
| `present` | `bool` | `true` | no | `false` removes the line, and the lines `replaces` matches |

Without `replaces`, the file is as declared when any of its lines is the line, compared whole and
byte for byte (a carriage return at a line's end set aside, so a CRLF file is matched); otherwise
the line is added at the end, ending as the file's last line does. `present = false` removes every
line that is the line. The changed file is staged beside the file, checked by `validate`, and moved
into place; it keeps the owner, the mode and [all else](files.md#what-a-replaced-file-keeps) the file
had.

A `lineInFile` never creates or removes its file. A line for a file that is not there cannot be
planned (``there is no file `…` on the host, and a `lineInFile` does not create one``), unless
something applied before the line may still make it in the same run: a `file` of that path, or a
`package`, `command` or `archive` the plan finds still to apply, before the line in the order apply
follows (declared before it, or put before it by `after` or a reference). Then the line plans as
`1 line added (no such file yet)` and fails at apply if the file is still not there, in the same
words or naming the resource that failed to make it. `present = false` with no file is as declared. A symlink is not edited through, and a
directory or special file at the path cannot be planned.

With `replaces`, a line counts when it matches the pattern or is the line: the first such line becomes
the line and the others are removed; with none, the line is added at the end; the line there once and
nothing else matching is no change. With `present = false`, every line that is the line or matches the
pattern is removed.

A line that is added goes after the last line matching `insertAfter`, before the last line matching
`insertBefore`, at the start with `atStart = true`, and otherwise, or when no line matches, at the
end. One of them at most is given (`E0262`). A line already in the file, or one `replaces` matches,
stays where it is.

```fettle
lineInFile "/etc/default/grub"
  line = "GRUB_DISABLE_OS_PROBER=true"
  insertAfter = "GRUB_CMDLINE_LINUX=.*"
```

A `lineInFile` is its path and its line, so a path takes several with different lines; the same
line twice with different fields is an error (`E0218` in a role, `E0401` across roles). They apply
in the order declared, those with `present = false` after the rest and in the reverse of it, as
every removal runs, and the plan shows each one's changes to the file as the ones before it leave
it. One whose `replaces`, as written with no special character, is another's line is an error
(`E0404`): the two would undo each other on every run. A `lineInFile` whose path a `file` with
`content` or `source`, a `download`, a `symlink`, a `directory` or an `archive` (its kept file)
declares is an error (`E0403`); a `file` that declares only attributes may share its path, and the
line comes after it.

## blockInFile

- **Title:** path and name
- **Providers:** POSIX shell and `awk`

A `blockInFile` is a block of lines between two marker lines, Ansible's `blockinfile`:

```fettle
val sftp = blockInFile "/etc/ssh/sshd_config"
  name = "sftp"
  block = "Match Group sftp\n"
    + "  ChrootDirectory %h\n"
    + "  ForceCommand internal-sftp\n"
  validate = cmd("sshd", "-t", "-f", staged)

service "ssh"
  on sftp -> reload
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `name` | `string` | none | yes | The block's name, in its markers; it tells the blocks of one file apart |
| `block` | `string` | none | unless absent | The lines between the markers |
| `comment` | `string` | `"#"` | no | What begins a marker line, to make it a comment in the file's syntax |
| `commentEnd` | `string` | none | no | What ends a marker line, where a comment has an end |
| `insertAfter` | `string` | none | no | A [pattern](#patterns-of-whole-lines): a block added goes after the last line it matches |
| `insertBefore` | `string` | none | no | A pattern: a block added goes before the last line it matches |
| `atStart` | `bool` | `false` | no | A block added goes at the start of the file |
| `validate` | `Command` | none | no | A command that [checks the new content](files.md#validate) before it is put in place |
| `present` | `bool` | `true` | no | `false` removes the block and its markers |

Its markers are `# BEGIN fettle sftp` and `# END fettle sftp`: `comment` begins them and
`commentEnd`, when given, ends them after a space (`comment = "<!--"`, `commentEnd = "-->"` in an
XML file). A marker is a whole line, compared as a line is. `block` is a string, so `render(…)`
makes one from a template; a line break at its end ends its last line, and `""` is the markers
alone. The first block of the markers takes `block`'s lines and any later one is removed; with
none, the markers and lines go after the last line matching `insertAfter`, before the last line
matching `insertBefore`, at the start with `atStart = true`, or (by default, or when no line
matches) at the end. A block already there is never moved. One placement at most is given (`E0262`).

`present = false` removes every block of the markers with its markers. A file whose markers do not
pair up (a begin marker with no end marker after it, an end marker with none before it, two begin
markers in a row) cannot be planned. `name` and `comment` are not empty, and no marker part holds a
line break or carriage return (`E0261`). A line of `block` is not one of the block's own markers and does
not end with a carriage return (`E0436`).

A block is its path and its name, so a path holds several blocks, which apply with its
`lineInFile`s in the order declared. A `lineInFile` that would undo a present block's line or marker
on every run is `E0404`, and a block of a path declared whole `E0403`. The rest is a `lineInFile`'s:
the host compares the lines with `awk`, a missing file cannot be planned unless something before the
block may make it, the plan shows the hunks of a diff (`block added`, `block changed`,
`block removed`), and `validate` checks the staged file.

## replaceInFile

- **Title:** path and pattern
- **Providers:** POSIX shell and `cksum`

A `replaceInFile` replaces every match of a pattern in a file, Ansible's `replace`. It is also how
fettle writes `lineinfile` with `backrefs`: the replacement is a function given the pattern's groups.

```fettle
val root = replaceInFile "/etc/ssh/sshd_config"
  pattern = re"^(\s*)#?PermitRootLogin .*$"
  replacement = indent -> "${indent}PermitRootLogin no"
  validate = cmd("sshd", "-t", "-f", staged)

service "ssh"
  on root -> reload
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `pattern` | `regex` or `string` | none | yes | What is searched for |
| `replacement` | `string` or function | none | yes | What each match becomes: a text, or a function of the pattern's groups |
| `onlyAfter` | `regex` or `string` | none | no | Only what follows its first match is searched |
| `onlyBefore` | `regex` or `string` | none | no | Only what precedes its first match, after that of `onlyAfter`, is searched |
| `validate` | `Command` | none | no | A command that [checks the new content](files.md#validate) before it is put in place |

It has no `present`: to take text out, replace it by `""`.

`pattern` is a [regular expression](../functions.md) as `re"…"` and `replaceAll` read it,
run on the control machine over the whole file: `^` and `$` match at each line's edges and `.`
matches no line break, so `.*$` stops at a line's end and a pattern may span lines (`a\nb`).
`replacement` is a string, written as it is, or a function with one parameter for each group, in
order (one for the whole match when there is no group); a group that took no part is `""`. Its
parameters are put into its text and nothing else (`E0330`), and its pattern is a `re"…"`, whose
groups `fettle check` counts (`E0326`, `E0328`).

```fettle
replaceInFile "/etc/mysql/my.cnf"
  pattern = re"^bind-address\s*=.*$"
  replacement = "bind-address = 0.0.0.0"
  onlyAfter = re"^\[mysqld\]$"
  onlyBefore = re"^\["
```

`onlyAfter` limits the search to what follows its first match, and `onlyBefore` to what precedes
its first match after that. A file where the pattern or a bound matches nothing is left as it is,
and a match whose replacement is its own text is no change, so the pattern may match the text it
writes. The plan says `2 matches replaced` and shows the lines they touch. The file's text travels
to the control machine and back: a file over 16 MiB, or one that is not UTF-8 text, cannot be
planned, and the step writes only while the file's `cksum` is the one the plan read, so what it
writes is what the plan showed. A `replaceInFile` is its path and its pattern. It never creates its
file, `validate` checks the staged file, and a path declared whole is `E0403`, as for a line. It
comes after the `lineInFile`s and `blockInFile`s of its path, which the host's `awk` edits first,
so one of those declared after it is an error (`E0331`).

A line or a block declared `present = false` is removed last, as every removal is, though it is
declared first. The plan shows it as the replacements before it leave the file:

```fettle
blockInFile "/etc/app/sshd"
  name = "old"
  present = false

replaceInFile "/etc/app/sshd"
  pattern = re"^PermitRootLogin .*$"
  replacement = "PermitRootLogin no"
```

```
web1 (debian 12, arm64)
  ~ replaceInFile /etc/app/sshd "^PermitRootLogin .*$"  2 matches replaced
      @@ -3 +3 @@
      -PermitRootLogin yes
      +PermitRootLogin no
      @@ -5 +5 @@
      -PermitRootLogin yes
      +PermitRootLogin no
  ~ blockInFile /etc/app/sshd "old"                 block removed
      @@ -2,3 +1,0 @@
      -# BEGIN fettle old
      -PermitRootLogin no
      -# END fettle old
```

Such a line or block has the limits of a `replaceInFile`: a file of up to 16 MiB, in UTF-8.

## iniSetting

- **Title:** path, section and option
- **Providers:** POSIX shell and `cksum`

An `iniSetting` is one option of one section of an INI file, Ansible's `ini_file`: `my.cnf`,
`php.ini`, `dnf.conf`, a systemd unit's drop-in, a `.gitconfig`. The rest of the file is left as
it is.

```fettle
iniSetting "/etc/mysql/my.cnf"
  section = "mysqld"
  option = "bind-address"
  value = "127.0.0.1"

iniSetting "/etc/mysql/my.cnf"
  section = "mysqld"
  option = "skip-name-resolve"

iniSetting "/etc/dnf/dnf.conf"
  section = "main"
  option = "max_parallel_downloads"
  value = "10"
```

| Field | Type | Default | Required | Meaning |
|---|---|---|---|---|
| `option` | `string` | none | yes | The option's name |
| `section` | `string` | none | no | The section; none for the options before the first `[section]` header |
| `value` | `string` | none | no | The value; none writes the option bare, as `skip-name-resolve` |
| `separator` | `string` | the line's own | no | How the line joins option and value: `"="`, `" = "` |
| `validate` | `Command` | none | no | A command that [checks the new content](files.md#validate) before it is put in place |
| `present` | `bool` | `true` | no | `false` removes the option from its section |

`value` is a string, so a number is written `"10"`.

The first line of the option in its section is the setting's. A different value is replaced in
place, and the line keeps its indent and its spacing (`user=mysql` stays without spaces) unless
`separator` is set; any later line of the same option in that section is removed. An option the
section lacks is added after the section's last option, with that option's indent (after the
header and the comments right below it in a section with none); a section the file lacks is added
at the end, after a blank line. A line added uses `" = "` unless `separator` says otherwise. With
`present = false` every line of the option in its section is removed, and the section header stays
even when nothing is left under it.

Comment lines, starting with `;` or `#`, are never edited: a commented-out `# port = 3306` stays a
comment, and the setting's line is added beside it. Section and option names are compared
exactly, case included. An option's name ends at the line's first `=`, so a value may hold `=`.
Values are compared without the spaces and tabs around them. A file with CRLF line ends gets CRLF
lines, and a last line with no line break keeps having none. `fettle check` refuses a section,
option or value that would not read back as written, such as an option holding `=` or a value with
a line break (`E0391` to `E0393`), and a separator that is not `=` with spaces or tabs around it
(`E0390`).

An `iniSetting` is its path, its section and its option, so one option in two sections is two
settings, and the plan names it `iniSetting /etc/mysql/my.cnf "[mysqld] bind-address"` and says
`1 line changed`, `1 line added` or `section and line added`. It edits as a `replaceInFile` does,
on the control machine, and the step writes only while the file's `cksum` is the one the plan read.
The settings and replacements of a path apply in the order declared, each planned on the text the
ones before it leave, after its `lineInFile`s and `blockInFile`s (`E0331`). A setting never
creates its file: a `file` with only a `mode` before it makes an empty one for it to fill.

## Patterns of whole lines

`replaces`, `insertAfter` and `insertBefore` are POSIX extended regular expressions, each written as a
string and matched against a whole line: `GRUB_CMDLINE_LINUX=.*` matches the line that begins so, and
`PermitRootLogin` only the line that is that word. A `^` at the start and a `$` at the end may be
written and change nothing.

| Written | Matches |
|---|---|
| `.`, `*`, `+`, `?`, `\|`, `(…)` | As in any extended regular expression |
| `a{3}`, `a{2,}`, `a{0,4}` | A repetition, counted up to 255 |
| `[a-z]`, `[^#]`, `[[:space:]]` | One character of a set, or one outside it |
| `\s`, `\w`, `\d`, and `\S`, `\W`, `\D` | White space, a word's character, a digit, and their opposites |
| `\.`, `\[`, `\{` | The character itself |

The search runs in the host's `awk`. fettle reads the pattern itself first and sends it in a form that
every `awk` reads alike, so a pattern matches the same lines on every host. `fettle check` refuses what
no `awk` has or what they read differently (`E0256`): back-references such as `\1`, `\<` and `\b`, lazy
repetitions such as `a+?`, an anchor in the middle, an empty pattern, and a bracket or parenthesis that
is not closed. A pattern computed from the host's facts is held to the same rules when the host is
planned. Nothing of a match can be put back into the line; a [`replaceInFile`](#replaceinfile) does that.
