---
title: Examples
summary: Whole fettle programs, applied to real machines, explained file by file.
weight: 40
---

Each example is a complete program from fettle's repository, shown in full with what each part does
and the output of running it against a real machine.

- [An Ubuntu VPS](/examples/ubuntu-vps/) — a fresh Ubuntu server set up the way many people run one:
  an operator account and key-only SSH, a firewall and fail2ban, swap and unattended security
  upgrades, PostgreSQL with nightly backups, a Python app under systemd, and nginx in front of it
  with a Let's Encrypt certificate.
