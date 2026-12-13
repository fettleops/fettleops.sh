---
title: Built-in functions
summary: The methods on strings, lists, maps and paths, and the encoders that write data as a config file.
weight: 50
---

The functions Ansible users reach for in Jinja filters are methods of their value, called with
`()`; `pathJoin` is the one free function among them. Each is total, and `fettle check` refuses a
wrong argument (E0267) or a function the type does not have, naming fettle's name for a Jinja
filter's (`"A".lower()`: fettle calls it `toLower`).

They work wherever an expression does: a resource's fields, `render(…)`'s arguments, and a
template's `${…}`, `@for` and `@if` lines.

```fettle
data App(name: string, port: int, tags: List[string])

role app(a: App, env: Map[string, string])
  val name = a.name.toLower()
  val root = pathJoin("/srv", name, "current")
  val settings = env.merge({ "PORT": a.port.toString() })

  file "/etc/${name}/config.yaml"
    content = a.toYaml()

  file "/etc/${name}/env.json"
    content = settings.toPrettyJson()

  file "/etc/${name}/tags"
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
| `s.split(sep)` | The pieces between each `sep`, empty ones kept; `""` splits into characters |
| `s.replace(old, new)` | Every occurrence of the literal `old`; an empty `old` changes nothing |
| `s.startsWith(p)`, `s.endsWith(p)`, `s.contains(t)` | Literal text tests |
| `s.trim()`, `s.toLower()`, `s.toUpper()`, `s.length()` | Jinja's `trim`, `lower`, `upper`, `length` |
| `s.toInt()` | Sign and decimal digits in 64 bits; anything else is an error (at `check` for a literal) |
| `x.toString()` | A scalar as `${x}` writes it |
| `x.orElse(d)` | An optional value's default where it is `none` (Jinja's `default`) |
| `m.get(k)`, `m.contains(k)`, `m.keys()`, `m.values()` | A map's lookup (`none` when missing), key test, keys and values |
| `m.merge(other)` | Jinja's `combine`, one level: `other`'s values win |
| `xs.sort()`, `xs.sortBy(x -> key)` | Stable order of strings, ints, paths, modes, durations or sizes |
| `xs.groupBy(x -> key)` | A map from each key to its elements, keys in first-seen order |
| `xs.unique()`, `xs.flatten()`, `xs.mkString(sep)` | First occurrences; one level of nesting removed; Jinja's `join` |
| `xs.map(f)`, `xs.filter(f)`, `xs.contains(x)`, `xs.length()` | As in Jinja and Python |
| `pathJoin(a, b, …)` | A path joined and normalised, as Go's `path.Join` does: `pathJoin("/srv", "/etc")` is `/srv/etc` |
| `p.basename()`, `p.dirname()` | As the shell's `basename` and `dirname`: `/etc/nginx/` is `nginx` in `/etc` |

## Encoders

The encoders write typed data as a config file — Ansible's `to_json`, `to_nice_yaml`, `b64encode`
and `hash('sha256')`. Keys keep their order (a record's fields as declared, a map's as written), so a
plan never churns; a path, mode, duration or size is written as `${…}` writes it; no encoder writes
a secret (E0210).

| Function | What it does |
|---|---|
| `x.toJson()`, `x.toPrettyJson()` | Compact JSON; JSON two spaces per level with a final newline |
| `x.toYaml()` | Block YAML; a string YAML could misread (`"yes"`, `"0123"`, `"1.5"`) is double-quoted |
| `x.toToml()` | A map or record as TOML: plain keys, then `[tables]` and `[[arrays of tables]]`; `none` left out |
| `x.toIni()` | A map or record as INI: plain keys, then `[sections]` of plain keys; `none` left out |
| `s.toBase64()`, `s.fromBase64()` | UTF-8 bytes as padded base64, and back (line breaks ignored; bad input is an error) |
| `s.sha256()` | The SHA-256 digest in lower-case hex, as `sha256sum` prints it |
