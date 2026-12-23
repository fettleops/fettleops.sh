---
title: Reference
summary: fettle by subject, for looking things up.
weight: 20
---

- [The command line](/reference/command-line/) — every command, its options and exit statuses, and
  how a project's files are found.
- [Reaching a host](/reference/reaching-a-host/) — the inventory, SSH, host keys, logging in and
  `become`.
- [Plan and apply](/reference/plan-and-apply/) — what a plan shows, the resource kinds, how a run
  orders and applies them, rollouts, failure limits and timeouts.
- [Host facts](/reference/facts/) — what a program can read of a host: its distribution, addresses,
  disks and the rest.
- [Custom kinds](/reference/custom-kinds/) — declaring a resource kind of your own with `kind`.
- [Secrets in a vault](/reference/vault/) — sealed files of named secrets and the `vault` command.
- [Built-in functions](/reference/functions/) — the methods on strings, lists, maps and paths, and
  the encoders that write data as a config file.
- [The language](/reference/language/) — strings and interpolation, comments, types, values over
  lines, optional values, patterns and `assert`.
- [Packages](/reference/packages/) — roles and kinds from other repositories, and the `get`,
  `update` and `vendor` commands.
- [Error codes](/reference/errors/) — what each `E0…` code means and how to put it right.
  [Troubleshooting](../troubleshooting/_index.md) has the messages of a run that carry no code.

The language is specified in full in fettle's
[design document](https://github.com/fettleops/fettle/blob/dev/docs/design.md).
