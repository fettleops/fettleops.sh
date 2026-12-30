---
title: Editing files
summary: The kinds that change part of a file, lineInFile, blockInFile, replaceInFile and iniSetting.
weight: 20
---

## lineInFile

- **Title:** path and line
- **Fields:** `line` (required), `replaces`, one of `insertAfter`, `insertBefore` and `atStart`, `validate`, `present`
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

Without `replaces`, the file is as declared when any of its lines is the line, compared whole and
byte for byte (a carriage return at a line's end set aside, so a CRLF file is matched); otherwise
the line is added at the end, ending as the file's last line does. `present = false` removes every
line that is the line. The changed file is staged beside the file with its owner, group and mode,
checked by `validate`, and moved into place.

A `lineInFile` never creates or removes its file. A line for a file that is not there cannot be
planned (``there is no file `…` on the host, and a `lineInFile` does not create one``), unless
something applied before the line may still make it in the same run: a `file` of that path, or a
`package`, `command` or `archive` the plan finds still to apply, before the line in the order apply
follows (declared before it, or put before it by `after` or a reference). Then the line plans as
`1 line added (no such file yet)` and fails at apply if the file is still not there, in the same
words or naming the resource that failed to make it. `present = false` with no file is as declared. A symlink is not edited through, and a
directory or special file at the path cannot be planned.

`replaces` is a POSIX extended regular expression for the lines the line takes the place of, read
by the host's `awk` and matched against whole lines (fettle writes it as `^(…)$`), with no capture
groups put back. With it, a line counts when it matches the pattern or is the line: the first such
line becomes the line and the others are removed; with none, the line is added at the end; the line
there once and nothing else matching is no change. With `present = false`, every line that is the
line or matches the pattern is removed. `fettle check` refuses a pattern that is empty or whose
parentheses, brackets or backslashes are not complete (`E0256`); one the host's `awk` refuses cannot
be planned, saying what `awk` said.

A line that is added goes after the last line matching `insertAfter`, before the last line matching
`insertBefore`, at the start with `atStart = true`, and otherwise, or when no line matches, at the
end. One of them at most is given (`E0262`), and the patterns are `replaces`' kind. A line already
in the file, or one `replaces` matches, stays where it is.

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
- **Fields:** `name` (required), `block` (needed unless `present = false`), `comment` (`"#"`), `commentEnd`, one of `insertAfter`, `insertBefore` and `atStart`, `validate`, `present`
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

Its markers are `# BEGIN fettle sftp` and `# END fettle sftp`: `comment` (`"#"`) begins them and
`commentEnd`, when given, ends them after a space (`comment = "<!--"`, `commentEnd = "-->"` in an
XML file). A marker is a whole line, compared as a line is. `block` is a string, so `render(…)`
makes one from a template; a line break at its end ends its last line, and `""` is the markers
alone. The first block of the markers takes `block`'s lines and any later one is removed; with
none, the markers and lines go after the last line matching `insertAfter`, before the last line
matching `insertBefore`, at the start with `atStart = true`, or (by default, or when no line
matches) at the end. A block already there is never moved. The patterns are `replaces`' kind
(`E0256`), and one placement at most is given (`E0262`).

`present = false` removes every block of the markers with its markers. A file whose markers do not
pair up (a begin marker with no end marker after it, an end marker with none before it, two begin
markers in a row) cannot be planned. `name` and `comment` are not empty, and no marker part holds a
line break or carriage return (`E0261`).

A block is its path and its name, so a path holds several blocks, which apply with its
`lineInFile`s in the order declared. A `lineInFile` that would undo a present block's line or marker
on every run is `E0404`, and a block of a path declared whole `E0403`. The rest is a `lineInFile`'s:
the host compares the lines with `awk`, a missing file cannot be planned unless something before the
block may make it, the plan shows the hunks of a diff (`block added`, `block changed`,
`block removed`), and `validate` checks the staged file.

## replaceInFile

- **Title:** path and pattern
- **Fields:** `pattern` and `replacement` (both required), `onlyAfter`, `onlyBefore`, `validate`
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

`pattern` is a [regular expression](/reference/functions/) as `re"…"` and `replaceAll` read it,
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

## iniSetting

- **Title:** path, section and option
- **Fields:** `option` (required), `section`, `value`, `separator`, `validate`, `present`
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

| Field | Default | Meaning |
|---|---|---|
| `option` | (required) | The option's name |
| `section` | none | The section; none for the options before the first `[section]` header |
| `value` | none | The value; none writes the option bare, as `skip-name-resolve` |
| `separator` | the line's own | How the line joins option and value: `"="`, `" = "` |
| `validate` | none | A command that checks the staged file, as a `file`'s does |
| `present` | `true` | `false` removes the option from its section |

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
