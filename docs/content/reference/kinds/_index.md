---
title: Resource kinds
summary: Every resource kind fettle has, and what all of them take.
weight: 32
---

| Kind | What it manages |
|---|---|
| [`file`](files.md#file) | A file's content, owner, group and mode |
| [`directory`](files.md#directory) | A directory, or a tree of the project copied to the host |
| [`symlink`](files.md#symlink) | A symbolic link |
| [`lineInFile`](file-edits.md#lineinfile) | One line of a file |
| [`blockInFile`](file-edits.md#blockinfile) | A block of lines between two marker lines |
| [`replaceInFile`](file-edits.md#replaceinfile) | Every match of a pattern in a file |
| [`iniSetting`](file-edits.md#inisetting) | One option of one section of an INI file |
| [`package`](system-packages.md#package) | A system package, its version and its hold, from a repository or [a file](package-files.md) |
| [`debconf`](system-packages.md#debconf) | The answer to a question a Debian or Ubuntu package asks |
| [`upgrade`](system-packages.md#upgrade) | An upgrade of every installed package |
| [`aptRepository`](system-packages.md#aptrepository-and-rpmrepository) | A vendor's apt repository and its key |
| [`rpmRepository`](system-packages.md#aptrepository-and-rpmrepository) | A vendor's dnf repository and its key |
| [`venv`](language-packages.md#venv) | A Python virtual environment and its packages |
| [`nodeModules`](language-packages.md#nodemodules) | A Node.js project's dependencies, from its lock file |
| [`npmPackage`](language-packages.md#npmpackage) | A command npm installs for the whole host |
| [`download`](downloads.md#download) | One file fetched from a URL and checked by SHA-256 |
| [`archive`](downloads.md#archive) | An archive, checked and unpacked |
| [`gitCheckout`](downloads.md#gitcheckout) | A git working tree at one commit |
| [`user`](users.md#user) | A user account |
| [`group`](users.md#group) | A group |
| [`groupMember`](users.md#groupmember) | One user in one group |
| [`authorizedKey`](users.md#authorizedkey) | One SSH key in a user's `authorized_keys` |
| [`knownHost`](users.md#knownhost) | The pinned keys of an SSH server |
| [`service`](services.md#service) | A service's state, under systemd, OpenRC or FreeBSD's rc |
| [`cron`](services.md#cron) | A scheduled job |
| [`command`](commands.md#command) | A command, run when its guards say so |
| [`waitFor`](commands.md#waitfor) | A wait for a port, a URL or a path |
| [`sysctl`](system.md#sysctl) | A kernel setting, now and at every boot |
| [`kernelModule`](system.md#kernelmodule) | A kernel module, now and at every boot |
| [`hostname`](system.md#hostname-and-timezone) | The host's name |
| [`timezone`](system.md#hostname-and-timezone) | The host's time zone |
| [`locale`](system.md#locale) | A locale, and the host's `LANG` |
| [`mount`](system.md#mount) | A line of `/etc/fstab` and the file system mounted there |
| [`reboot`](system.md#reboot) | A restart of the host |
| [`selinux`](system.md#selinux-selinux-seboolean-and-sefcontext) | SELinux's mode |
| [`seboolean`](system.md#selinux-selinux-seboolean-and-sefcontext) | A boolean of the SELinux policy |
| [`sefcontext`](system.md#selinux-selinux-seboolean-and-sefcontext) | A SELinux file context rule |

## Fields every kind takes

Every kind also takes `timeout` (`10m`), `retries` (`0`) and `delay` (`5s`); see
[retries and delay](#retries-and-delay); `unless` and `onlyIf`; see
[guards on every resource](#guards-on-every-resource); and `mayFail` (`false`); see
[failures that are allowed](../plan-and-apply.md#failures-that-are-allowed).

## Guards on every resource

Every resource, of a built-in kind or [one you declare](/reference/custom-kinds/), takes the
`command` kind's two guards:

| Guard | The resource is left alone when |
|---|---|
| `unless = cmd(…)` | that command succeeds |
| `onlyIf = cmd(…)` | that command fails |

```fettle
role app()
  file "/etc/app/local.conf"
    content = "workers = 4\n"
    unless = cmd("test", "-e", "/etc/app/managed-by-hand")

  service "app-worker"
    running = true
    onlyIf = cmd("systemctl", "cat", "app-worker.service")
```

A guard's command takes no `.stdin(…)` ([E0432](../errors.md#e0432)).

The guards run in the host's plan probe, after the resource's own probe, so they cost no round
trip. They see the host before the apply, as [`host.file`](/reference/facts/#files) does. A
resource they leave alone is as declared: the plan does not show it, nothing changes it, no
trigger's action runs on it, and it stays so for the whole apply, even once a resource before it
has changed the host.

A guard whose program is not on the host yet (status 126 or 127), while a `package`, `command` or
`archive` before it is still to apply, plans the resource as a change with `(ufw is not installed
yet)`. So does one whose program a `gitCheckout`, `file`, `directory` or the like before it still
brings. At its turn in the apply its guards run again first: left alone, it is skipped with its
actions; let be, it is probed and applied as any other; still unable to run, it fails with the
guard's error. With nothing before it that may install the program, the resource cannot be planned
(`x`), naming the guard. Any other status is the guard's answer.

Use a guard to skip a resource by a command's result. To compute a value from the host, such as
what to write or whether to declare a resource at all, read it with
[`host.file`](/reference/facts/#files) instead.

## Retries and delay

Any resource can be tried again when its change fails, with `retries` and `delay`:

```fettle
command "migrate"
  run = cmd"/srv/app/bin/migrate"
  unless = cmd"/srv/app/bin/migrate --check"
  retries = 3
  delay = 10s
```

After a failed try and its `delay` (five seconds unless set), the resource is probed again. If the
probe finds it as declared, it counts as changed. If it still differs, it is tried again, up to
`retries` more times (`0` by default). The actions a trigger runs are retried the same way, and
resources applied together, such as packages in one transaction, are retried together with the
largest `retries` and `delay` among them. `timeout` bounds each try, and a try that runs past it is
not tried again. The plan does not mention retries. The apply prints each failed try, and a
resource that fails every time reports the last try's error:

```
web1  retry   command migrate: try 1 of 4 failed (a command failed, exited with
status 1); again in 10s
web1  changed command migrate
```

`retries` is 0 or more (E0298). fettle has no `until`: a command whose success is another
program's answer runs that program as its last step (`run = sh"migrate && check"`), or reads its
own output with `failIfOutputHas`; waiting for a condition is a `waitFor` after the command.
