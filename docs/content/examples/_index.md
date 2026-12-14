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
- [A RHEL or Fedora VPS](/examples/rhel-vps/) — the same server on RHEL 9 and 10, Rocky Linux,
  AlmaLinux and Fedora: EPEL, firewalld, SELinux left enforcing, PostgreSQL's own cluster setup,
  and nginx started before its certificate, as the Red Hat family needs.
