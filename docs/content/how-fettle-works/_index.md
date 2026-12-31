---
title: How fettle works
summary: What a program is, how it becomes a plan, what an apply does on each host, and what is left behind when a run fails or is cut off.
weight: 14
icon: lightbulb
---

fettle runs on your machine. It reads a program that says how your hosts should be, asks each host
over SSH how it is, shows the difference, and, when you say so, makes the change. Nothing is
installed on a host, and there is no server and no state file: the hosts themselves are the state.

| Step | Where | What happens |
|---|---|---|
| check | your machine | the program is parsed and type-checked |
| facts | the host | its distribution, addresses, disks and so on are read |
| graph | your machine | the program is evaluated for that host into resources, in order |
| probe | the host | the current state of each resource is read |
| plan | your machine | what differs is printed |
| apply | the host | each difference is changed, then probed again |

`fettle check` stops after the first step, `fettle plan` before the last. `fettle apply` does them
all, and asks before it changes anything.

## The program

A program is the `.fettle` files of a directory. This one is used for the rest of the page:

```fettle
connect all
  become = Sudo

group web
  host web1 at "203.0.113.10"

apply web -> webServer("20m")

role webServer(upload: string)
  package "nginx"

  val site = file "/etc/nginx/conf.d/site.conf"
    content = "server { listen 80; root /srv/www; }\n"
  val limits = file "/etc/nginx/conf.d/limits.conf"
    content = "client_max_body_size $upload;\n"
    validate = sh"grep -Eq ' [0-9]+[km];$$' $staged"

  service "nginx"
    running = true
    enabled = true
    on site, limits -> reload
```

Inventory
: `group` and `host` name the machines and `connect` says how to log in. It is part of the program, so it is type-checked with it ([reaching a host](../reference/reaching-a-host.md)).

Role
: A named, typed list of resources. `apply web -> webServer("20m")` binds one to every host of a group.

Resource
: One thing on a host and the state it should have: a package, a file, a service. Its kind and title name it, such as `file /etc/nginx/conf.d/site.conf`. A program can [declare kinds of its own](../reference/custom-kinds.md).

Facts
: What fettle reads from a host before it evaluates the program for it. A role may branch on them, so two hosts with the same role may get different resources ([host facts](../reference/facts.md)).

## The graph and its order

For each host, the program is evaluated with that host's facts into a list of resources. Each
comes after what it needs, and otherwise in the order written:

- Most of what a resource needs is known from what it is: a file comes after its directory, a user
  after its groups, and an owner before what it owns. `after` states the rest.
- A resource declared `present = false` is removed after everything else is applied, dependents
  first.
- A dependency cycle is an error, and the host is not changed.

The plan lists resources in the order they are applied. `fettle graph` prints the graph from a file
of saved facts, without connecting.

## Probe and plan

A probe is a shell script that reads one resource's current state. fettle sends the probes
together, compares the answers with the program, and prints only what differs:

```
web1 (debian 12, arm64)
  + package nginx                                   install (not in the index
    yet; it is refreshed first)
  + file /etc/nginx/conf.d/site.conf                1 line (its directory
    /etc/nginx/conf.d is to be made by `package nginx`)
  + file /etc/nginx/conf.d/limits.conf              1 line (its directory
    /etc/nginx/conf.d is to be made by `package nginx`)
  ~ service nginx                                   start, enable (not
    installed yet)
  > service nginx                                   reload (file
    /etc/nginx/conf.d/site.conf, file /etc/nginx/conf.d/limits.conf)

Plan: 1 host; 3 to create, 1 to change, 0 to remove, 1 action.
```

(the long lines broken here). [The marks](../reference/plan-and-apply.md#plan) say what happens to
each resource. Planning changes none of them. The scripts do run as root where `become` says so,
and a custom kind's probe or a command's `unless` is whatever its author wrote.

A plan is not saved. `apply` always makes its own, so what you approve is what it found just then.

## Apply

`fettle apply` prints the plan, asks once for the whole run, and works through each host's
resources in order. For each it probes again, makes the change, and probes once more. A resource
that is still not as declared has failed: `it did not converge`.

```
web1  changed package nginx
web1  changed file /etc/nginx/conf.d/site.conf
web1  changed file /etc/nginx/conf.d/limits.conf
web1  changed service nginx
web1  [5/5]  changed 4
web1: done in 10 s. 4 changed, 0 failed, 0 unreachable.
```

Hosts are worked on in parallel, up to 32 at once, or in batches with a
[rollout](../reference/plan-and-apply.md#rollouts-failure-limits-and-timeouts). Only one apply works
on a host at a time: a second waits for the first's lock.

## The second run

A resource that already matches is left alone, so the same command again does nothing:

```
web1 (debian 12, arm64)
  no changes

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions.
```

`fettle plan` exits 0 here and 2 when something would change, which makes it a drift check for cron
or CI. Two things to know about a second run:

- A `command` is a script fettle cannot see into. Give it `creates`, `removes`, `unless` or
  `onlyIf` to say when it is done. One without any runs every time and is marked `!`.
- fettle does not remember what it once managed. Deleting a resource from the program leaves it on
  the host; declare it `present = false` to remove it.

## Triggers and pending actions

`on site, limits -> reload` asks for an action when a source changes. The action runs once, right
after the last of its sources. In the first apply above it had nothing left to do, since the
service had just been started with the new files: the count takes it in (`5/5`), but it changed
nothing and has no line of its own.

A reload must not be lost when a run stops halfway: the file is already changed, so the next plan
would find nothing to do. fettle therefore writes the action to a record on the host, before the
change that asks for it, and clears it once the action has run. The record is
`/var/lib/fettle/pending`, or `~/.local/state/fettle/pending` for a login that is not root.

## When something fails {#failure}

A failed resource skips what depends on it; the rest of the host, and the other hosts, go on.
Nothing is rolled back.

Here both files change, and `validate` refuses the second for a stray space. The file on the host
stays as it was, and the reload stays pending:

```
web1  changed file /etc/nginx/conf.d/site.conf
web1  failed  file /etc/nginx/conf.d/limits.conf
web1  skipped service nginx: reload
web1  [2/3]  changed 1, failed 1
web1: done in 0 s. 1 changed, 1 failed, 0 unreachable.
```

Correct the program and apply again. `site.conf` is done and is not listed, and the reload it
asked for is still owed:

```
web1 (debian 12, arm64)
  ~ file /etc/nginx/conf.d/limits.conf
      @@ -1 +1 @@
      -client_max_body_size 20m;
      +client_max_body_size 50m;
  > service nginx                                   reload (file
    /etc/nginx/conf.d/limits.conf; pending from an earlier run)

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 1 action.
```

## When a run is cut off {#interrupted}

An apply that loses its connection makes it again by itself, and waits up to ten minutes for a host
that is away. The step at work goes on meanwhile, and fettle reads how it ended. If the host itself
restarted, fettle plans it again and applies the new plan
([a lost connection](../reference/plan-and-apply.md#a-lost-connection)).

If fettle is killed, or the host did not come back in time, run the same command again. What was
applied matches and is passed over, what was not is planned, and pending actions are still
recorded.

- A file is written beside its path and moved into place, so a cut-off run leaves the old file or
  the new one, never half of one.
- The host lets the lock of a killed apply go by itself, so nothing needs unlocking
  ([one apply at a time](../reference/plan-and-apply.md#lease)).
- A command already started on the host goes on after fettle is gone, until it ends or its `timeout`
  runs out. The next apply waits for it and says how it ended.

## Where to go next

The [security model](../security-model/_index.md) covers accounts, secrets and trust.
[Troubleshooting](../troubleshooting/_index.md) goes from a message to its cause and fix.
[Plan and apply](../reference/plan-and-apply.md) has every rule behind this page, and
[the language](../reference/language.md) has the syntax.
[Resource kinds](../reference/kinds/_index.md) lists what a program can declare.
