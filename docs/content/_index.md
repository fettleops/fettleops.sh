---
title: fettle
heroTitle: Configuration management with
heroHighlight: a plan before every change
summary: Agentless and push-based like Ansible, plan/apply like Terraform, and a typed language in place of YAML and Jinja.
---

## Where fettle fits

fettle is an agentless, push-based, declarative configuration management tool with a statically
typed language and a plan/apply workflow: Ansible's model of reaching machines (nothing installed on
them, SSH, run from your own machine) with Terraform's workflow (a plan before any change, drift
shown as a diff), and a checked language in place of YAML and Jinja.

| Term | What it means for fettle | Shared with |
|---|---|---|
| Configuration management | Packages, files, users, services and cron on machines that already exist | Ansible, Puppet, Chef, Salt |
| Infrastructure as code | The whole setup lives in version-controlled files | the above, Terraform, Pulumi |
| Agentless, push-based | Nothing runs on the target but `sshd`; you run `fettle` from your own machine | Ansible |
| Declarative, desired state | You write the end state; fettle works out the steps | Puppet, Terraform |
| Idempotent, convergent | A second run changes nothing once a machine matches | every CM tool |
| Plan/apply, drift detection | `plan` shows the diff and exits 2 when a machine has drifted | Terraform, Pulumi |
| Typed language | `fettle check` rejects type errors, unknown fields and bad references before any host is touched | Pulumi, CUE, Nix |
| Built-in secrets | Vault files sealed at rest; a secret can never be printed, compared or interpolated | Ansible Vault, SOPS |

It is not a provisioning tool (it does not create machines or DNS records — that is Terraform's
job), a container orchestrator, or an image builder: it sets machines up and keeps them that way.

## What a program looks like

A program is a set of `.fettle` files. It names the hosts, binds roles to them, and declares in each
role the resources a host should have:

```fettle
group web
  host web1 at "10.0.0.11"

apply web -> nginx("example.com")

role nginx(domain: string)
  package "nginx"

  val conf = file "/etc/nginx/conf.d/$domain.conf"
    content = "server {\n  server_name $domain;\n  root /srv/www;\n}\n"

  service "nginx"
    running = true
    enabled = true
    on conf -> reload
```

nginx is installed, its site's configuration written, and the service kept running; when the
configuration changes, nginx is reloaded.

`fettle plan web` shows what that means for the host as it is, here a new Debian server:

```
web1 (debian 12, arm64)
  + package nginx                                   install (not in the index
    yet; it is refreshed first)
  + file /etc/nginx/conf.d/example.com.conf         4 lines (its directory
    /etc/nginx/conf.d is to be made by `package nginx`)
  ~ service nginx                                   start, enable (not
    installed yet)
  > service nginx                                   reload (file
    /etc/nginx/conf.d/example.com.conf)

Plan: 1 host; 2 to create, 1 to change, 0 to remove, 1 action.
```

(the long lines broken here).

## Three commands

```sh
fettle check
fettle plan web
fettle apply web
```

`check` parses and type-checks the program without touching a host, and exits 1 on any error,
naming the line. `plan` connects to each host the targets name and shows what would change; it
exits 0 when every host already matches and 2 when something would change, so it doubles as a drift
check. `apply` shows the same plan, asks once, and changes only what differs, probing each resource
again before changing it and once more after, to verify it.

## Install

On macOS with Apple silicon:

```sh
brew install fettleops/tap/fettle
```

[Getting started](getting-started/_index.md) takes one host from there to an applied plan.

Bugs and questions belong on [GitHub](https://github.com/fettleops/fettle/issues).
