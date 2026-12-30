---
title: Steps on other hosts
summary: Resources of a load balancer, a database server or your own machine, applied by an at block at their place in another host's order.
weight: 34
---

An `at` block holds resources that belong to another host, inside the program of the host that needs
them. The host that declares the block does it over a connection to the other, the block's
**target**, at the block's place in its own order:

```fettle
role release()
  at lb1
    command "take ${host.name} out"
      run = cmd"lb disable ${host.name}"
      unless = cmd"lb disabled ${host.name}"
  package "app"
    version = "latest"
```

Applied to `web1`, this takes `web1` out of the balancer `lb1`, then upgrades `app` on `web1`. `at`
does the work of Ansible's `delegate_to` and `local_action`.

## The block

**The target** is one of:

| Written | Target |
|---|---|
| `at lb1` | The host `lb1` of the inventory |
| `at balancers` | A group: one block for each of its hosts, in the inventory's order |
| `at balancer` | The host or group a value in scope names, such as a role's `string` parameter |
| `at localhost` | The machine fettle runs on, as the account running it, without `become` |

A value in scope hides a host of the same name, and an inventory host called `localhost` hides the
machine fettle runs on. A name that the inventory lacks is [E0472](errors.md#e0472).

**`host` is still the declaring host** in the block, so `host.name` above is `web1`.
`at lb1 as target` gives the target's own facts a name:

```fettle
role release()
  at lb1 as target
    file "/etc/motd"
      content = "${target.name} serves ${host.name}\n"
```

A role *called* in the block is applied to the target, so there `host` is the target.

**Order.** What the host declares before the block is done before it, and what it declares after the
block waits for it, though nothing refers to it. A failure in the block skips what comes after, and
a failure before the block skips the block. The order that fettle finds by itself, such as a
directory before the files in it, does not cross the edge of the block, as the two are on different
hosts.

**Triggers** cross the edge of a block. An `on` in it may name a resource of the declaring host, and
`val` names the whole block, which has changed if anything in it has:

```fettle
role member()
  val app = package "app"
  val listed = at balancers
    lineInFile "/etc/app/servers"
      line = host.name
    service "balancer"
      running = true
      on app -> reload
  command "announce"
    run = cmd"/usr/local/bin/announce"
    on listed -> run
```

**Nesting.** A block holds no `at` and no `once`, not in a role it calls either
([E0473](errors.md#e0473)). The other way round, `once` with an `at` in it does something at another
host [once for the whole run](plan-and-apply.md#once-for-the-whole-run). This makes one log entry on
your machine, however many servers change:

```fettle
role release(version: string)
  val current = symlink "/srv/app/current"
    target = "/srv/app/releases/$version"
  once
    at localhost
      command "announce"
        run = cmd"logger release $version"
        on current -> run
```

```
web1 (debian 12, arm64)
  ~ symlink /srv/app/current                        target /srv/app/releases/v2 
-> /srv/app/releases/v1
  at localhost; once, on web1
    > command announce                                run (symlink /srv/app/curr
ent at web1)
web2 (debian 12, arm64)
  ~ symlink /srv/app/current                        target /srv/app/releases/v2 
-> /srv/app/releases/v1
    at localhost                                    once, on web1

Plan: 2 hosts; 0 to create, 2 to change, 0 to remove, 1 action.
```

## Behind a load balancer {#load-balancer}

This program puts a release on one web server at a time. Each server is taken out of the balancer,
changed, checked, and put back only if it is healthy.

The balancer is HAProxy, with a backend `app` whose servers are named as in the inventory:

```fettle
connect all
  user = "deploy"
  become = Sudo

group web
  host web1 at "203.0.113.10"
  host web2 at "203.0.113.11"
  rollout = Batches(size = 1, maxFailures = 0)

group balancers
  host lb1 at "203.0.113.20"
```

`release.fettle` is the release itself:

```fettle
role release(version: string, balancer: string)
  before
    at balancer
      command "take ${host.name} out"
        run = cmd"lb disable ${host.name}"
        unless = cmd"lb disabled ${host.name}"
  try
    val current = symlink "/srv/app/current"
      target = "/srv/app/releases/$version"
    service "app"
      running = true
      on current -> restart
    waitFor "http://127.0.0.1:8000/health"
      timeout = 10s
    at balancer
      command "put ${host.name} back"
        run = cmd"lb enable ${host.name}"
        unless = cmd"lb enabled ${host.name}"
  rescue
    command "report the failure"
      run = cmd"logger -p user.err 'release $version failed on this server'"

apply web -> release("v2", "lb1")
```

`balancer.fettle` puts a small script on the balancer, which the two commands call:

```fettle
role loadBalancer()
  package "haproxy"
  package "socat"
  file "/usr/local/bin/lb"
    source = "files/lb"
    mode = 0o755

apply balancers -> loadBalancer()
```

`files/lb` speaks to HAProxy's admin socket:

```sh
#!/bin/sh
# lb disable|enable|disabled|enabled <server>: takes a server of the backend
# `app` out of rotation or puts it back, or answers whether it is out or in.
set -eu
admin() { echo "$1" | socat stdio /run/haproxy/admin.sock; }
state() {
  admin "show servers state app" | awk -v s="$1" '$4 == s { print $7 }'
}
case $1 in
  disable) admin "set server app/$2 state drain" ;;
  enable) admin "set server app/$2 state ready" ;;
  disabled) s=$(state "$2"); [ "${s:-0}" != 0 ] ;;
  enabled) [ "$(state "$2")" = 0 ] ;;
esac
```

Apply the balancer first, then the servers:

```sh
fettle apply balancers
fettle apply web
```

### What the plan shows

The block's lines stand in the declaring host's plan, at their place in its order, under the name of
the target. Steps of a `before`, `rescue` or `always` name the target in their detail:

```
web1 (debian 12, arm64)
  > command take web1 out                           at lb1, before the `try` at 
release.fettle:7
  ~ symlink /srv/app/current                        target /srv/app/releases/v1 
-> /srv/app/releases/v2
  > service app                                     restart (symlink /srv/app/cu
rrent)
  * waitFor http://127.0.0.1:8000/health            may wait: it is looked at ag
ain after `command take web1 out` at lb1
  at lb1
    * command put web1 back                           may run: its `unless` is a
sked again after `command take web1 out`
  * command report the failure                      only if the `try` at release
.fettle:7 fails

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 1 action. 2 resources may c
hange. 2 steps around a `try`, 1 only if it fails.
```

The summary counts what a block holds with the declaring host. `put web1 back` is `*`, *may run*,
because the server is still in the balancer while the plan is made: its guard is asked again after
the server was taken out. The plan reads the target and takes no lock there.

The apply names both hosts on each line of a block:

```
web1  before  the `try` at release.fettle:7
web1 at lb1  changed command take web1 out
web1  changed symlink /srv/app/current
web1  changed service app: restart
web1 at lb1  changed command put web1 back
web1  [5/5]  changed 4
web1: done in 2 s. 4 changed, 0 failed, 0 unreachable.
```

Where nothing in `try` has anything to do, `before` does not run, the server is never taken out, and
the plan says `no changes`.

### When the release is not healthy {#unhealthy}

`v3` answers its health check with status 500. `put web1 back` comes after the check in the same
`try`, so it is skipped, and `web1` stays out of the balancer:

```
web1  before  the `try` at release.fettle:7
web1 at lb1  changed command take web1 out
web1  changed symlink /srv/app/current
web1  changed service app: restart
web1  failed  waitFor http://127.0.0.1:8000/health
web1  skipped at lb1
web1  rescue  the `try` at release.fettle:7: `waitFor http://127.0.0.1:8000/heal
th` failed
web1  changed command report the failure
web1  [5/6]  changed 4, failed 1, skipped 1
web2  not run
web1, web2: done in 12 s. 4 changed, 1 failed, 0 unreachable. 1 host not run.

failed: web1 waitFor http://127.0.0.1:8000/health (release.fettle:13:5): it did 
not hold within 10s: status 500

skipped: web1 at lb1: `waitFor http://127.0.0.1:8000/health` did not apply

rescued: web1 the `try` at release.fettle:7: 1 changed
```

`web2` is not touched, as the rollout goes one server at a time and allows no failure. The other
servers keep serving the old release.

The next plan shows that `web1` is still out, as the balancer answers the guard:

```
web1 (debian 12, arm64)
  > command take web1 out                           at lb1, before the `try` at 
release.fettle:7
  ~ waitFor http://127.0.0.1:8000/health            (wait up to 10s)
  at lb1
    > command put web1 back                           `unless` failed with statu
s 1
  * command report the failure                      only if the `try` at release
.fettle:7 fails

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 1 action. 1 condition to wa
it for. 2 steps around a `try`, 1 only if it fails.
```

So an apply with a good release, whether the old one or a new one, ends by putting the server back.
It does not take it out a second time:

```
web1  before  the `try` at release.fettle:7
web1  changed symlink /srv/app/current
web1  changed service app: restart
web1 at lb1  changed command put web1 back
web1  [4/4]  changed 3
web1: done in 2 s. 3 changed, 0 failed, 0 unreachable.
```

[= warning =]
Put the server back in `try`, after the check, and not in `always`. `always` runs after a failure
too, and would send users to a server that failed its check.
[= /warning =]

### Guards that fail safe

`before` has `unless = cmd"lb disabled …"` rather than `onlyIf = cmd"lb enabled …"`. Both hold when
HAProxy answers. When it does not, either command exits with an error, which a guard takes for *no*:

- with `onlyIf`, "is it in rotation?" answered by *no* skips the step, and the server is changed
  without having been taken out;
- with `unless`, "is it out?" answered by *no* runs the step, which fails with the balancer's own
  message, and `try` is skipped.

## When something is wrong at the target {#trouble}

| At the target | What happens |
|---|---|
| It cannot be reached while planning | The block cannot be planned, so the declaring host is not applied; other hosts go on |
| It is lost during the apply | fettle waits for it and connects again, as for any host |
| Another run holds its lock | The block waits for the lock, then fails |
| A step there fails | The declaring host has failed: what comes after the block is skipped |

**Unreachable.** The plan says so on the block's own line, and exits 1. An apply of the same program
does nothing on `web1`:

```
web1 (debian 12, arm64)
  > command take web1 out                           at lb1, before the `try` at 
release.fettle:7
  ~ symlink /srv/app/current                        target /srv/app/releases/v2 
-> /srv/app/releases/v1
  > service app                                     restart (symlink /srv/app/cu
rrent)
  * waitFor http://127.0.0.1:8000/health            may wait: it is looked at ag
ain after `command take web1 out` at lb1
  x at lb1                                          cannot be planned: unreachab
le: ssh deploy@203.0.113.20:22: cannot connect: cannot connect to 203.0.113.20:2
2: connection refused
  * command report the failure                      only if the `try` at release
.fettle:7 fails

Plan: 1 host; 0 to create, 1 to change, 0 to remove, 1 action. 1 resource may ch
ange. 2 steps around a `try`, 1 only if it fails. 1 resource cannot be planned.
```

**Lost during the apply.** A connection that breaks in a block is made again and the resource probed
again ([what fettle tries again by itself](plan-and-apply.md#what-fettle-tries-again-by-itself)). A
target that was there for the plan and is away when the block's turn comes is waited for in the same
way. One that does not come back fails the block and stops the declaring host. That host's own
connection still holds, so its `rescue` and `always` run.

**Locked.** A block takes the target's [apply lock](plan-and-apply.md#one-apply-at-a-time) for as
long as it runs. While another run holds it, the block waits: ten minutes, or half of
`--host-timeout` where that is shorter. Here it gave up with `--host-timeout 20s`:

```
web1  before  the `try` at release.fettle:7
fettle: waiting for another fettle apply on lb1 (ctl1, pid 4242, since 2026-12-3
0T10:00:00Z, for lb1), at most 10s…
web1  failed  at lb1
web1  skipped symlink /srv/app/current
web1  skipped service app
web1  skipped waitFor http://127.0.0.1:8000/health
web1  skipped at lb1
web1  rescue  the `try` at release.fettle:7: the `before` of the `try` at releas
e.fettle:7 failed
web1  changed command report the failure
web1  [2/6]  changed 1, failed 1, skipped 4
web1: done in 11 s. 1 changed, 1 failed, 0 unreachable.

skipped: web1 symlink /srv/app/current: the `before` of the `try` at release.fet
tle:7 failed

skipped: web1 service app: the `before` of the `try` at release.fettle:7 failed

skipped: web1 waitFor http://127.0.0.1:8000/health: the `before` of the `try` at
 release.fettle:7 failed

skipped: web1 at lb1: the `before` of the `try` at release.fettle:7 failed

failed: web1 at lb1 (release.fettle:3:5): another fettle apply holds its lock (c
tl1, pid 4242, since 2026-12-30T10:00:00Z, for lb1), and did not let it go in 10
s

rescued: web1 the `try` at release.fettle:7: 1 changed
```

`before` failed, so `try` was skipped and `web1` still runs the old release. Where the target is
itself a host of the run, its blocks work under the lock that run already holds there.

**A step that fails.** The balancer's HAProxy is stopped, so the server cannot be taken out. The
failure names both hosts, with the output of the command:

```
web1  before  the `try` at release.fettle:7
web1 at lb1  failed  command take web1 out
web1  failed  at lb1
web1  skipped symlink /srv/app/current
web1  skipped service app
web1  skipped waitFor http://127.0.0.1:8000/health
web1  skipped at lb1
web1  rescue  the `try` at release.fettle:7: the `before` of the `try` at releas
e.fettle:7 failed
web1  changed command report the failure
web1  [2/6]  changed 1, failed 1, skipped 4
web1: done in 1 s. 1 changed, 1 failed, 0 unreachable.

skipped: web1 symlink /srv/app/current: the `before` of the `try` at release.fet
tle:7 failed

skipped: web1 service app: the `before` of the `try` at release.fettle:7 failed

skipped: web1 waitFor http://127.0.0.1:8000/health: the `before` of the `try` at
 release.fettle:7 failed

skipped: web1 at lb1: the `before` of the `try` at release.fettle:7 failed

failed: web1 at lb1 command take web1 out (release.fettle:4:7): a command failed
  command: lb disable web1
  exited with status 1
  | 2026/12/30 11:38:38 socat[13967] E UNIX-CLIENT:/run/haproxy/admin.sock: Conn
ection refused

rescued: web1 the `try` at release.fettle:7: 1 changed
```

The failure is the declaring host's. The target, if it is in the run too, does not fail for it. With
`mayFail = true` on the resource in the block, nothing is skipped, as
[anywhere](plan-and-apply.md#failures-that-are-allowed).

## Batches and parallel hosts {#batches}

- **The target takes no place** in a [batch](plan-and-apply.md#rollouts-failure-limits-and-timeouts)
  or of `--parallel`, and need not be selected. `fettle apply web1` does the blocks of `web1` at
  `lb1`, and nothing else of `lb1`'s own program.
- **Blocks at one target run one at a time**, whichever hosts declare them. Each is probed when its
  turn comes, so it sees what the one before it did. Hosts with blocks at each other do not
  deadlock, at any `--parallel`.
- **Without a `rollout`, servers go at once.** Taking turns at the balancer does not keep two
  servers from being out of it together. `Batches(size = 1, maxFailures = 0)` does, and stops at the
  first server that fails.
- **A server that a failed run left out stays out**, and a later run that does not include it takes
  the next server out as well. Apply the failed one until it is back before you go on with the
  others.

## In a recovery block {#recovery}

An `at` block may stand in any part of a [`try`](plan-and-apply.md#recovery): `before`, `try`,
`rescue` and `always`. A failure in a block in `try` starts the `rescue`, where another block may
put something right at the target. Where the target itself is the trouble, a block of the `rescue`
there fails too. An `always` that has not run without a failure is owed, and the next apply runs it,
a block in it included.

A run cut off between the two steps of the load balancer leaves the server out. The next apply finds
that, as the guard of `put web1 back` asks the balancer, and puts it back once the check holds.

## Access and state

- **Each target is reached by its own settings**: its `user`, `key`, `become` and passwords in the
  [inventory](reaching-a-host.md#the-inventory). No host is given another's, and what a block sends
  goes to its target only.
- **Actions still owed** from a block are recorded, as on one host, and the next apply runs them: on
  the declaring host where its resource called for them, else on the target, apart from the target's
  own record.
- **[`--only` and `--skip`](command-line.md#part-of-a-program)** choose resources in a block as
  outside it.
- **`--local`** reaches no other host. A block at one cannot be planned, and `at localhost` is the
  host itself.

## Without a connection: graph {#graph}

`fettle graph` prints a block as one step of the declaring host, with its resources below. Where the
program reads the target's facts, by `as` or in a role called in the block, give them with a second
`--facts`, as `<host>=<file>`:

```sh
fettle facts web1 --json > web1.json
fettle facts lb1 --json > lb1.json
fettle graph --facts web1.json --facts lb1=lb1.json --host web1 .
```

```
1. at "lb1"
     1. file "/etc/motd"
          content = "lb1 serves web1\n"
```

Without them the answer is [E0506](errors.md#e0506).
