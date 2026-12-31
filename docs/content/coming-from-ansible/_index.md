---
title: Coming from Ansible
summary: One playbook beside the same program in fettle, and how the terms map.
weight: 12
icon: swap
---

fettle reaches machines the way Ansible does — over SSH, from your own machine, with nothing
installed on them — but a program declares the state a host should be in rather than the tasks to
run, `fettle check` type-checks it before any host is touched, and `fettle plan` shows the diff
before `fettle apply` makes it.

## One playbook, side by side

nginx installed, one site's configuration written from a template, and nginx running, restarted
when the configuration changes.

### Ansible

`inventory.ini`:

```ini
[web]
web1 ansible_host=10.0.0.11 ansible_user=deploy
```

`playbook.yml`:

```yaml
- hosts: web
  become: true
  vars:
    domain: example.com
    http_port: 80
  tasks:
    - name: Install nginx
      ansible.builtin.package:
        name: nginx
        state: present

    - name: Write the site's config
      ansible.builtin.template:
        src: site.conf.j2
        dest: "/etc/nginx/conf.d/{{ domain }}.conf"
        mode: "0644"
      notify: Restart nginx

    - name: Run nginx
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true

  handlers:
    - name: Restart nginx
      ansible.builtin.service:
        name: nginx
        state: restarted
```

`templates/site.conf.j2`:

```jinja-nginx
server {
  listen {{ http_port }};
  server_name {{ domain }};
  root /srv/www;
}
```

### fettle

`site.fettle`:

```fettle
data WebVars(domain: string, port: int = 80)

connect all
  user = "deploy"
  become = Sudo

group web: WebVars
  host web1 at "10.0.0.11"
    domain = "example.com"

apply web as h -> nginxSite(h.vars.domain, port = h.vars.port)

role nginxSite(domain: string, port: int)
  package "nginx"

  val conf = file "/etc/nginx/conf.d/$domain.conf"
    content = render("site.conf.tmpl", domain = domain, port = port)
    mode = 0o644

  service "nginx"
    running = true
    enabled = true
    on conf -> restart
```

`site.conf.tmpl`:

```fettle-template-nginx
@params(domain: string, port: int)
server {
  listen $port;
  server_name $domain;
  root /srv/www;
}
```

### What differs

- **The inventory is part of the program.** Hosts, their groups and their variables are declared in
  `.fettle` files, and the variables have a type: a host of `web` that sets no `domain` is an error
  of `fettle check`, at the host's line.
- **Order comes from what resources need.** A path comes after its directory, a user after its
  groups, an owner after its user, and a resource after what it names in `after`; otherwise the
  program's order holds. Removals run last, in reverse.
- **The handler is a trigger on the resource it watches.** `on conf -> restart` asks for a restart
  when `conf` changes. As a handler, it orders only the restart, which runs once, right after the
  last of its sources; the service's own state applies where the service is declared. A pending
  restart is recorded on the host before the change, so a run that fails between the change and
  the restart still restarts on the next run.
- **The template declares its parameters.** `@params(domain: string, port: int)` is checked against
  each `render(…)` call; a misspelt name or a wrong type is caught by `fettle check`, not on the
  host.
- **`--check --diff` is the normal first step.** `fettle plan web` shows what would change on each
  host and exits 2 when anything would; `fettle apply web` shows the same plan and asks once.

## Templates

A `.tmpl` file is fettle's Jinja template: `$name` and `${expr}` for `{{ … }}`, directive lines
for `{% … %}`, and methods of the value for filters. Every expression is checked against the
template's `@params` by `fettle check`, so a misspelt variable or a filter on the wrong type is
caught before any host is reached ([templates](/reference/command-line/#templates)).

| Jinja | fettle |
|---|---|
| `{{ name }}`, `{{ site.port + 1 }}` | `$name`, `${site.port + 1}`; `$$` writes a `$` |
| `{% for x in xs %}` … `{% endfor %}` | `@for x in xs` … `@end`, a directive line that writes nothing |
| `{% for k, v in m.items() %}` | `@for (k, v) in m` |
| `{% if a %}` … `{% elif b %}` … `{% else %}` … `{% endif %}` | `@if a`, `@else if b`, `@else`, `@end` |
| `{# comment #}` | `@/* comment */` |
| `{% include 'part.j2' %}` | `${render("part.tmpl", x = …)}`, the fragment's arguments checked against its `@params` ([fragments](/reference/command-line/#fragments)) |
| `{% macro row(n) %}` … `{{ row(1) }}` | a fragment `row.tmpl` with `@params(n: int)`, called as `${render("row.tmpl", n = 1)}` |
| `{% extends 'base.j2' %}`, `{% block %}` | not provided: the skeleton renders the fragments that differ, or each page renders the shared head and foot |
| `{{ part \| indent(4) }}` | `${part}` alone on its line indents itself to the line's blanks; `part.indent(4)` elsewhere ([indentation](/reference/command-line/#indentation)) |
| `{{ ansible_managed \| comment }}` | `${managed.comment()}`; `comment("//")`, `comment("/*", "*/")` for other syntaxes, with no empty comment lines around the text ([the managed-file header](/reference/command-line/#the-managed-file-header)) |
| `default('x')` | `orElse("x")`, on an optional value (`T?`) |
| `lower`, `upper`, `trim`, `length`, `count` | `toLower()`, `toUpper()`, `trim()`, `length()` |
| `replace('a', 'b')`, `split(',')`, `splitlines` | `replace("a", "b")`, `split(",")`, `splitLines()` |
| `join(',')`, `first`, `last` | `mkString(",")`, `get(0)`, `get(-1)` (each a `T?`) |
| `unique`, `sort`, `sort(attribute='port')`, `flatten` | `unique()`, `sort()`, `sortBy(x -> x.port)`, `flatten()` |
| `min`, `max`, `sum`, `zip(ys)` | `min()`, `max()` (each a `T?`), `sum()`, `zip(ys)` |
| `selectattr('admin')`, `rejectattr('admin')` | `filter(u -> u.admin)`, `filter(u -> !u.admin)` |
| `map(attribute='name')` | `map(u -> u.name)` |
| `combine(b)`, `combine(b, recursive=true)` | `merge(b)`, `mergeDeep(b)` |
| `dict2items`, `items2dict` | `entries()`, a list of `(key, value)`; `toMap()` of such a list |
| `int`, `bool`, `string` | `toInt()`, `toBool()`, `toString()` |
| `b64encode`, `b64decode` | `toBase64()`, `fromBase64()` |
| `hash('sha256')`, `hash('sha1')`, `hash('md5')`, `checksum` | `sha256()`, `sha1()`, `md5()`, `sha1()`; also `sha512()` |
| `password_hash('sha512', 'salt')` | `passwordHash("salt")`, on a string or a vault secret ([password hashes](/reference/functions/#password-hashes)) |
| `basename`, `dirname` | `basename()`, `dirname()` |
| `quote` | `shellQuote()`; `sh"…"` quotes its interpolations itself |
| `urlencode` | `urlEncode()`, of a string or a map |
| `to_json`, `to_nice_json`, `to_yaml`, `to_nice_yaml` | `toJson()`, `toPrettyJson()`, `toYaml()` |
| `from_json` | `fromJson()`, a `json` the encoders write out again |
| `regex_search`, `regex_findall`, `regex_replace` | `find(re"…")`, `findAll(re"…")`, `replaceAll(re"…", …)` |
| `ipv4`, `ipv6`, `ipaddr('network/prefix')`, `network_in_network` | `isIpv4()`, `isIpv6()`, `network()`, `inNetwork(cidr)` ([network addresses](/reference/functions/#network-addresses)) |
| `regex_replace('^v', '')` on `version` | `version.replaceAll(re"^v", "")`; `'\\1'` references are a function of the groups: `v.replaceAll(re"(\d+)\.(\d+)", (a, b) -> "$b.$a")` ([regular expressions](/reference/functions/#regular-expressions)) |
| `regex_search('v(\\d+)', '\\1')` on `version` | `version.groups(re"v(\d+)")`, a `string?`; with several groups a tuple, taken apart with `match`; the whole match is `version.find(re"v\d+")` |
| `regex_findall('\\d+')` on `out` | `out.findAll(re"\d+")`, a `[string]` |
| `name is search('^web')`, `name is match('web')` | `name.matches(re"^web")`: a pattern matches anywhere unless anchored, so Jinja's `match` is a pattern beginning with `^` |
| `random`, `shuffle`, `float`, `from_yaml` | not provided: a plan says the same thing on every run, numbers are ints, and YAML is written, not read ([not provided](/reference/functions/#not-provided)) |

## Terms

| Ansible | fettle |
|---|---|
| playbook | the program: every `.fettle` file of a project |
| play (`hosts:` + roles) | `apply <group> [as h] -> role(…)` |
| role | `role name(params)` — a function of typed parameters that declares resources |
| task, module | a resource (`package "nginx"`, `file "/etc/motd"`) — the end state, not a step |
| handler, `notify` | a trigger: `on conf -> restart` on the resource that acts |
| `notify` on a task with a `loop` | the loop named: `val confs = for name in names` over its block, and `on confs -> restart` ([naming a block's resources](/reference/language/#naming-a-blocks-resources)) |
| vars, `group_vars`, `host_vars` | a group's variable type (`group web: WebVars`), the group's defaults and each host's values; a role's parameters |
| Jinja template | a `.tmpl` file with `@params(…)`, rendered by `render(…)` |
| Jinja filters | methods of the value: `s.toLower()`, `xs.mkString(",")`, `x.toYaml()` ([built-in functions](/reference/functions/)) |
| Ansible Vault | a `.vault` file and `secret.vault(file, name)` ([secrets in a vault](/reference/vault/)) |
| inventory | `group` and `host` declarations, with `connect` settings ([reaching a host](/reference/reaching-a-host/)) |
| `become: true`, `become_method: su`, `become_password` | `become = Sudo` (or `SudoPassword(…)`, `Doas`, `Su`, `SuPassword(…)`) on a `connect`, group or host ([running as root](/reference/reaching-a-host/#running-as-root-become)) |

## Running {#running}

| Ansible | fettle |
|---|---|
| `ansible-playbook --check --diff` | `fettle plan` |
| `ansible-playbook` | `fettle apply` |
| `--tags nginx`, `--skip-tags backups` | `--only nginx`, `--skip backups`: the names are roles, and nothing is tagged ([part of a program](/reference/command-line/#part-of-a-program)) |
| `--list-tags` | `fettle roles` |
| `tags:` on one task | `--only 'file /etc/hosts'` names one resource; to rerun several together, put them in a role |
| `ansible web -m command -a …` | `fettle run web -- …` |
| `serial`, `max_fail_percentage` | `rollout = Batches(size = …, maxFailures = …)` and `--max-failures`, a count of hosts rather than a percentage |
| `run_once: true` | a `once` block around the resources: one host does them, once for the whole run and not once for each batch, and the others wait ([once for the whole run](/reference/plan-and-apply/#once-for-the-whole-run)) |
| `delegate_to: lb1` | an `at lb1` block around the resources, done at `lb1` at that place in the host's order; `host` is still the host itself, as `inventory_hostname` is ([steps on other hosts](../reference/at-blocks.md)) |
| `local_action`, `delegate_to: localhost` | `at localhost` |

## Facts {#facts}

| Ansible | fettle |
|---|---|
| `ansible_facts`, `setup` | `host`, with typed fields ([host facts](/reference/facts/)); `fettle facts <host>` prints them |
| `ansible_distribution`, `ansible_os_family` | `host.distro`, taken apart with `match` or tested as `host.distro is Ubuntu(_)` |
| `ansible_default_ipv4.address`, `ansible_default_ipv4.interface` | `host.ipv4` and `host.defaultInterface`, each a `string?`: `host.ipv4.orElse("127.0.0.1")` |
| `ansible_all_ipv4_addresses`, `ansible_all_ipv6_addresses` | `host.allIpv4`, `host.allIpv6`, without link-local addresses |
| `ansible_eth1.ipv4.address`, `ansible_interfaces` | `host.interface("eth1").ipv4`; `host.interfaces.keys()` |
| `ansible_mounts` filtered by `mount == '/'` | `host.mount("/")`, with `device`, `fstype`, `size` and `free` (`size_available`) |
| `ansible_memtotal_mb`, `ansible_swaptotal_mb` | `host.memory`, `host.swap`, sizes that compare with `2GiB` |
| `ansible_virtualization_type` | `host.vm` (the hypervisor) and `host.container`, each `none` where there is none |
| `ansible_kernel`, `ansible_architecture` | `host.kernel`; `host.arch`, `Amd64` or `Arm64` |
| `ansible_devices` | nothing: name the disk in the host's variables, by its `/dev/disk/by-id` path |
| `stat: path=/etc/app.conf` with `register: st`, then `when: st.stat.exists` | `host.file("/etc/app.conf")`, with `exists`, `isFile`, `isDir`, `isLink`, `linkTarget`, `mode`, `owner`, `group`, `size` and `sha256`, used in an `if` around the resources: `if host.file("/etc/app.conf").exists` ([files](/reference/facts/#files)) |
| `package_facts:`, then `when: "'nginx' in ansible_facts.packages"` | `if host.hasPackage("nginx")`, gathered with the other facts and true of the host before the apply ([packages](/reference/facts/#packages)) |

## Task keywords {#keywords}

What a task says beside its module is a field of the resource:

| Ansible | fettle |
|---|---|
| `command: …` with `register: r` and `changed_when: false`, then `when: r.rc != 0` on a later task | `unless = cmd(…)` or `onlyIf = cmd(…)` on that later resource, of any kind; a guard's command runs at plan time and only skips the resource ([guards](/reference/kinds/#guards-on-every-resource)) |
| `failed_when: result.rc not in [0, 1]` | `okStatus = [0, 1]` on the `command` |
| `failed_when: "'ERROR' in result.stdout"` | `failIfOutputHas = "ERROR"` on the `command` (standard output or standard error) |
| `ignore_errors: true` | `mayFail = true` on the resource: the failure is reported and counted, and the host does not fail ([failures that are allowed](/reference/plan-and-apply/#failures-that-are-allowed)) |
| `block:` with `rescue:` and `always:` | `try`, `rescue` and `always`, with a `before` that runs only when `try` has something to do; a rescued host has still failed and the apply exits 1, where Ansible's `rescue` clears the failure ([recovery](/reference/plan-and-apply/#recovery)) |
| `command: … args: chdir: /srv/app` | `dir = "/srv/app"` on the `command`; its `unless` and `onlyIf` run there too, and `creates` stays an absolute path ([where a command runs](/reference/kinds/commands/#where-with-what-and-as-whom-a-command-runs)) |
| `environment: {DEBIAN_FRONTEND: noninteractive}` on a task | `environment = { "DEBIAN_FRONTEND": "noninteractive" }` on the `command`; a value may be a secret, which never reaches the plan or a command line |
| `become_user: postgres` on a `command` task | `user = "postgres"` on the `command`, or an `as "postgres"` block around several; its guards run as that user too |
| `retries: 5`, `delay: 10`, `until: result is succeeded` | `retries = 5` and `delay = 10s` on any resource, its own success the test ([retries](/reference/kinds/#retries-and-delay)) |

## Modules {#modules}

A module's work is a [resource kind](/reference/kinds/), or a `command` with a
guard where there is no kind for it:

| Ansible | fettle |
|---|---|
| `command`/`shell` with `creates:`, `removes:` | `command "name"` with `run = cmd(…)` or `sh"…"`, and `creates`, `removes`, `unless` or `onlyIf` ([command](/reference/kinds/commands/#command)) |
| `wait_for: port=5432` (`host=db.internal`) | `waitFor "port 5432"` (with `address = "db.internal"`) |
| `wait_for: path=/run/app.sock` (`search_regex=ready`) | `waitFor "/run/app.sock"` (with `contains = "ready"`, plain text) |
| `uri: url=… status_code=200` with `retries`/`until` as a health check | `waitFor "http://localhost:8000/health"`, with `status = 200` (or a list, `[200, 401]`), `contains = "ok"`, and `insecure = true` for `validate_certs: no` ([waitFor](/reference/kinds/commands/#waitfor)) |
| `apt: deb=/srv/acme_1.0_all.deb`, `apt: deb=https://…` | `package "acme"` with `path`, or `url` and `sha256`; `source` is a file of the project, with no `copy` first ([packages from a file](../reference/kinds/package-files.md)) |
| `dnf: name=https://….rpm`, `disable_gpg_check: yes` | `package "acme"` with `url`; `gpgcheck = false` with a `sha256` |
| `apt: upgrade=yes` (or `safe`), `dnf: name='*' state=latest` | `upgrade "safe"`; on dnf hosts `"full"` where a newer package replaces another ([upgrade](/reference/kinds/system-packages/#upgrade)) |
| `apt: upgrade=dist` (or `full`) | `upgrade "full"` |
| `community.general.zypper: name=nginx state=present` | `package "nginx"`; `disable_recommends` and `auto_agree_with_licenses` are how it always installs, and `oldpackage` follows from an older `version` |
| `community.general.zypper: name='*' state=latest`, `state=dist-upgrade` | `upgrade "safe"`, `upgrade "full"` |
| `community.general.pacman: update_cache=yes upgrade=yes` | `upgrade "full"` ([packages on Arch Linux](/reference/kinds/system-packages/#packages-on-arch-linux)) |
| `community.general.pacman: name=nginx update_cache=yes` | `upgrade "full"`, then `package "nginx"`: the index is never refreshed for one package, which would be a partial upgrade |
| `community.general.pkgng: name=nginx state=present` | `package "nginx"` ([packages on FreeBSD](/reference/kinds/system-packages/#packages-on-freebsd)) |
| `apt: update_cache=yes cache_valid_time=3600` | `refresh = 1h` on a `package` or an `upgrade` (the default) |
| `debconf: name=tzdata question=tzdata/Areas vtype=select value=Etc` | `debconf "tzdata/Areas"` with `type = "select"` and `value = "Etc"`, titled by the question; the package is the question's part before `/` unless `package` says otherwise, and the answer comes before that `package`; a `secret` value or a `password` question is never shown ([debconf](/reference/kinds/system-packages/#debconf)) |
| `dpkg_selections: name=nginx selection=hold`, `community.general.dnf_versionlock`, `zypper addlock nginx`, `apk add nginx=1.26.2-r0` | `hold = true` on the `package`, `hold = false` to release it; apt's hold, dnf's versionlock, zypper's and pkg's locks, pacman's `IgnorePkg` or apk's pin, which an `upgrade` leaves alone ([a held package](/reference/kinds/system-packages/#a-held-package)) |
| `reboot:` under `when: reboot_required.stat.exists` | `reboot "if needed"`, which reads `/var/run/reboot-required`, `needs-restarting -r`, `zypper needs-rebooting` or, on Alpine and Arch Linux, the kernel's modules itself ([reboot](/reference/kinds/system/#reboot)); without it, a `note:` line at the end of `fettle apply` |
| a handler `reboot: reboot_timeout=1200` | `reboot "on change"` with `on conf -> restart` and `timeout = 20m` |
| `reboot: test_command=…` | a `waitFor` after the `reboot` |
| `sysctl: name=net.ipv4.ip_forward value=1 sysctl_set=yes` | `sysctl "net.ipv4.ip_forward"` with `value = "1"`: the running value and a drop-in in `/etc/sysctl.d` ([sysctl](/reference/kinds/system/#sysctl)) |
| `file: path=/srv/app state=directory recurse=yes owner=app group=app mode=u=rwX,g=rX,o=` | `directory "/srv/app"` with `owner`, `group`, `mode = 0o750` for the directories, `fileMode = 0o640` for the files (one that can be executed stays so, as with `X`) and `recurse = true`; what another resource declares keeps its own ([directory with recurse](/reference/kinds/files/#directory-with-recurse)) |
| `acl: path=/srv/app entity=www etype=user permissions=rx` | a `command` with `run = cmd"setfacl -m u:www:rx /srv/app"` and an `unless` that reads `getfacl` |
| `file: attributes=+i` (`chattr`) | a `command` with `run = cmd"chattr +i /etc/app.conf"` and an `unless` that reads `lsattr` |
| `capabilities: path=/srv/app/bin/app capability=cap_net_bind_service+ep` | a `command` with `run = cmd"setcap cap_net_bind_service+ep /srv/app/bin/app"` and an `unless` that reads `getcap`, after the `directory` whose `recurse` reaches the file, as a new owner clears them |
| `file: state=hard src=/srv/a dest=/srv/b` | a `command` with `run = cmd"ln /srv/a /srv/b"` and `unless = sh"[ /srv/a -ef /srv/b ]"`, or a `symlink` |
| `file: state=touch` | a `file` with no `content` is made empty when it is missing, and an existing one keeps its content, its `owner`, `group` and `mode` still managed ([a file with no content](/reference/kinds/files/#a-file-with-no-content)); to set the time on every run, a `command` with `run = cmd"touch /srv/app/stamp"` |
| `lineinfile: regexp=… insertafter=… insertbefore=…` | `lineInFile` with `replaces`, `insertAfter` or `insertBefore`, each matched against whole lines; `insertbefore: BOF` is `atStart = true`, and `insertafter: EOF` the default ([lineInFile](/reference/kinds/file-edits/#lineinfile)) |
| `lineinfile: regexp='^(\s*)X' line='\1Y' backrefs=yes` | `replaceInFile` with `pattern = re"^(\s*)X.*$"` and `replacement = indent -> "${indent}Y"`; nothing matching leaves the file alone, as `backrefs` does ([replaceInFile](/reference/kinds/file-edits/#replaceinfile)) |
| `replace: regexp=… replace=… after=… before=…` | `replaceInFile` with `pattern`, `replacement` (a string, or a function of the groups for `\1`), `onlyAfter` and `onlyBefore` |
| `ini_file: path=… section=… option=… value=… state=…` | `iniSetting "<path>"` with `section`, `option`, `value` and `present`; no `value` is `allow_no_value`, `separator = "="` is `no_extra_spaces`, other lines of the option are removed as `exclusive` does, and the file is never created ([iniSetting](/reference/kinds/file-edits/#inisetting)) |
| `user: name=deploy groups=docker append=yes` | `groupMember "docker"` with `user = "deploy"`, one group each; the `user`'s `groups` is the list without `append`, and a user cannot have both ([groupMember](/reference/kinds/users/#groupmember)) |
| `authorized_key: user=deploy key="ssh-ed25519 …" key_options=… state=…` | `authorizedKey "deploy"` with `key`, `options` and `present`; `path` is another file; `~/.ssh` is made with mode 0700, as `manage_dir` does; the key is its fingerprint, so a new comment or new options change its line in place; `exclusive: yes` is the `user`'s `authorizedKeys` list ([authorizedKey](/reference/kinds/users/#authorizedkey)) |
| `known_hosts: name=github.com key="github.com ssh-ed25519 …" path=… state=…` | `knownHost "github.com"` with `key` (`ssh-keyscan`'s line as it is, or several), `port` for `[host]:port`, `user` for that user's `~/.ssh/known_hosts` in place of `path` (none: `/etc/ssh/ssh_known_hosts`), and `present`; the declared keys are the server's whole, and a hashed line of a declared key is kept, as `hash_host` makes it ([knownHost](/reference/kinds/users/#knownhost)) |
| `blockinfile: marker=… insertafter=…` | `blockInFile` with `name`, `comment`, `commentEnd` and `insertAfter`, `insertBefore` or `atStart` ([blockInFile](/reference/kinds/file-edits/#blockinfile)) |
| `hostname: name=web1` | `hostname "web1"`; `/etc/hosts` is a `lineInFile` in both ([hostname](/reference/kinds/system/#hostname-and-timezone)) |
| `timezone: name=Europe/Paris` | `timezone "Europe/Paris"` |
| `yum_repository: name=docker-ce baseurl=… gpgkey=…` | `rpmRepository "docker-ce"` with `baseurl` (or `metalink`, `mirrorlist`), `key` and `keySha256`, the key's SHA-256 pinned; dnf's `$releasever` is written `$$releasever` ([rpmRepository](/reference/kinds/system-packages/#aptrepository-and-rpmrepository)) |
| `rpm_key: key=https://…` | the `key` of the `rpmRepository` it signs: fetched, pinned by `keySha256` and imported with `rpm --import`; `state: absent` is a `command` running `rpm -e gpg-pubkey-<keyid>` |
| `get_url: url=… dest=… checksum=sha256:…` | `download "<dest>"` with `url` and `sha256`; the host fetches with `curl` or `wget`, and a file whose hash does not match never takes the path's place ([download](/reference/kinds/downloads/#download)) |
| `get_url: checksum=sha256:https://…/SHA256SUMS` | `sha256From = "https://…/SHA256SUMS"` on the `download`: fettle fetches the checksum file once a run and reads the line for the file's name; it must be `https`, and a missing or ambiguous line stops the plan |
| `apt_repository`, `apt_key` | `aptRepository` with `uris`, `suites`, `components`, `key` and `keySha256` |
| `mount: path=/data src=/dev/vdb fstype=ext4 state=mounted` | `mount "/data"` with `src = "/dev/vdb"` and `fstype = "ext4"`; `state=unmounted` is `mounted = false`, `absent` is `present = false` ([mount](/reference/kinds/system/#mount)) |
| `systemd_service: name=cups masked=yes` | `service "cups"` with `masked = true`, which also stops it; `masked = false` unmasks ([service](/reference/kinds/services/#service)) |
| `systemd_service: daemon_reload=yes` after a unit file changes | nothing: fettle reloads systemd once, before the next `service`, after any unit file or drop-in it writes |
| a drop-in with `copy`, then `daemon_reload` and a restart handler | a `file` under `/etc/systemd/system/<unit>.d/`, and `on dropin -> restart` on the `service` |
| `systemd_service: scope=user` with `become_user: ana` | `user = "ana"` on the `service`; ana lingers (`loginctl enable-linger`) so the manager runs without a login |
| `git: repo=… dest=/srv/app version=main` (`update: no`, `depth: 1`) | `gitCheckout "/srv/app"` with `repo` and `branch = "main"`, `tag = "v1.4"` or `revision` (a full SHA-1), and `update = false`, `depth = 1`; the plan shows the commit the branch names, and the apply checks out that one ([gitCheckout](/reference/kinds/downloads/#gitcheckout)) |
| `pip: name=gunicorn version=23.0.0 virtualenv=/srv/app/venv` | `venv "/srv/app/venv"` with `packages = ["gunicorn==23.0.0"]` and `owner`, as whom pip runs; `virtualenv_python` is `python` ([venv](/reference/kinds/language-packages/#venv)) |
| `pip: requirements=/srv/app/requirements.txt virtualenv=…` | `venv` with `requirements = "/srv/app/requirements.txt"`; installed again when the file changes |
| `pip: name=… break_system_packages=yes` | a `package` of the distribution, or a `venv` of its own with a `symlink` to its command; fettle does not install into the system's Python |
| `community.general.npm: path=/srv/app ci=yes production=yes` | `nodeModules "/srv/app"` with `owner` and `dev = false` ([nodeModules](/reference/kinds/language-packages/#nodemodules)) |
| `community.general.npm: name=pm2 global=yes version=5.4.2` | `npmPackage "pm2"` with `version = "5.4.2"`; `state=latest` is `version = "latest"` ([npmPackage](/reference/kinds/language-packages/#npmpackage)) |
| `gem`, `composer`, `cpanm`, `yarn`, `pnpm`, Poetry, uv | a `command` with a guard, or one a `gitCheckout` starts with `on app -> run` ([examples](/reference/kinds/language-packages/#nodemodules)) |
| `community.general.locale_gen: name=en_CA.UTF-8`, then `localectl set-locale LANG=en_CA.UTF-8` | `locale "en_CA.UTF-8"` with `default = true`, on Debian, Ubuntu, the RHEL family and Alpine ([locale](/reference/kinds/system/#locale)) |
| `community.general.modprobe: name=br_netfilter persistent=present` | `kernelModule "br_netfilter"`: loaded now and at every boot; `params` its options, `persistent = false` now only ([kernelModule](/reference/kinds/system/#kernelmodule)) |
| `ansible.posix.selinux: state=enforcing policy=targeted` | `selinux "enforcing"` with `policy = "targeted"`; to or from `disabled` waits for a `reboot "if needed"` ([SELinux](/reference/kinds/system/#selinux-selinux-seboolean-and-sefcontext)) |
| `ansible.posix.seboolean: name=httpd_can_network_connect state=yes persistent=yes` | `seboolean "httpd_can_network_connect"`; `value = false` turns it off, `persistent = false` keeps it for this boot only ([SELinux](/reference/kinds/system/#selinux-selinux-seboolean-and-sefcontext)) |
| `community.general.sefcontext: target='/srv/web(/.*)?' setype=httpd_sys_content_t`, then `restorecon -R` | `sefcontext "/srv/web(/.*)?"` with `type = "httpd_sys_content_t"`; the files are labelled again for you ([SELinux](/reference/kinds/system/#selinux-selinux-seboolean-and-sefcontext)) |
