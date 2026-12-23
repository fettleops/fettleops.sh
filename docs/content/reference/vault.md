---
title: Secrets in a vault
summary: Sealed files of named secrets, how a program reads them, and the vault command.
weight: 40
---

## Vault files

A vault (`*.vault`) holds named secrets sealed under a passphrase, and is committed beside the
program. Its plaintext is one secret a line, in fettle's own string syntax:

```fettle
dbPassword = "hunter2"
tlsKey = """
  -----BEGIN PRIVATE KEY-----
  …
  -----END PRIVATE KEY-----
  """
```

Comments, `//` and `/* … */`, and blank lines may stand in it, and are kept as written.

## Reading a secret

A program reads one with `secret.vault("secrets.vault", "dbPassword")`, the file relative to the
file that names it. The value is a `secret`: it is never printed, compared or interpolated, and a
plan shows it as `(secret)`.

```fettle
role database()
  val pw = secret.vault("secrets.vault", "dbPassword")

  file "/etc/app/db.password"
    content = pw
    mode = 0o600

  file "/etc/app/db.conf"
    content = secret.concat("password=", pw, "\n")
    mode = 0o600
```

A secret goes where a field takes one — a `file`'s `content`, a `user`'s `password`, a
`SudoPassword` — or to a command on its standard input with `.stdin(…)`. `secret.concat` joins text
to a secret, and the result is again a secret. An argument may also be a list of strings or of
secrets, whose elements are joined where it stands, so a map of secrets becomes an environment file:

```fettle
role environment(vars: {string: secret})
  file "/etc/app/environment"
    content = secret.concat(
      vars.entries().map((name, v) -> secret.concat(name, "=", v, "\n")),
    )
    mode = 0o600
```

Interpolating a secret is refused by `fettle check`:

```
error[E0210]: a secret cannot be interpolated into a string
 --> site.fettle:9:26
  |
9 |     content = "password=$pw\n"
  |                          ^^ a secret
  |
help: pass it as a field that takes a secret, or on a command's standard input w
ith `.stdin(…)`; `secret.concat` joins text to a secret
```

No encoder (`toJson`, `toYaml`, …) writes a secret either. `secret.file("~/secrets/a.key")` reads a
secret from a plain local file at run time instead of from a vault; a relative path is read
relative to the project, wherever fettle is run from. `secret.command("pass show db")` reads a
secret from what a local command prints, its last line end dropped; the command runs in the
project's directory, also when a package asks for it.

## The vault command

```
fettle vault create|edit|view|encrypt|decrypt|rekey [<vault options>] <file>
```

`create`, `edit`
: Opens the plaintext in `$VISUAL` or `$EDITOR` (else `vi`) inside a fresh `0700` directory, seals it again with a new salt and nonce, and removes the plaintext. Text that does not read is offered for editing again, never saved.

`view`
: Prints the plaintext: with control characters shown as escapes at a terminal, and exactly as it is to a file or a pipe.

`encrypt`, `decrypt`
: Seals a file in place, or opens one in place, readable only by you (0600).

`rekey`
: Seals a vault under a new passphrase, from `--new-vault-password-file` or typed twice.

## The passphrase

The passphrase comes from `--vault-password-file <file>`, then `--vault-password-command <command>`,
then the environment variable `FETTLE_VAULT_PASSWORD`; otherwise it is asked for at the terminal,
without echo.

[= tip =]
`--vault-password-command` can ask a password manager, so the passphrase is in no file:
`--vault-password-command "pass show fettle/vault"`.
[= /tip =]

`fettle check` checks the names a program reads when a passphrase is at hand without asking;
`fettle graph` always does, asking if it must. `plan` and `apply` read the vault to run.

fettle keeps no copy of the passphrase, and there is no other way into a vault.

[= danger =]
A vault whose passphrase is lost cannot be opened. Keep the passphrase somewhere other than the project.
[= /danger =]

## The format

The file is text, so git diffs it as text: a header line
`$FETTLE_VAULT;1;XCHACHA20-POLY1305;ARGON2ID;<ops>;<mem>`, then base64 lines of 76 characters. The
key is derived with Argon2id and the text sealed with XChaCha20-Poly1305, the header bound to it,
both from [libsodium](https://libsodium.org), which is linked into `fettle` statically: building
needs libsodium (Homebrew's `libsodium`, Debian's `libsodium-dev`), running does not.
