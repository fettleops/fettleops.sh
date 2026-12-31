---
title: A RHEL or Fedora VPS
summary: The same VPS on Rocky Linux, AlmaLinux, RHEL 9 and 10, and Fedora, file by file, with SELinux, firewalld and EPEL.
weight: 20
---

This is the [Ubuntu VPS](/examples/ubuntu-vps/) program written for the Red Hat family: RHEL 9
and 10, their rebuilds Rocky Linux and AlmaLinux, and Fedora. It sets up the same machine, and
where the family does a thing its own way the program does too. Running it on a fresh machine
gives you:

- **the host name, time zone and a 2 GiB swap file**, with kernel settings that use swap only
  under real memory pressure;
- **unattended security updates** from dnf-automatic, rebooting around 04:00 when an update needs
  it (on RHEL 9, whose dnf-automatic has no reboot option, the reboot is yours);
- **an operator account** (`deploy`) with your SSH keys and sudo;
- **SSH that takes keys only**: no passwords, no root, only the accounts named;
- **a firewall** (firewalld) letting in only SSH, HTTP and HTTPS, and **fail2ban** banning an
  address that keeps failing to log in;
- **PostgreSQL** with the app's database and its owner, whose password comes from an encrypted
  vault, and a **nightly backup** of every database, kept for 14 days;
- **a Python web app** under gunicorn and systemd, sandboxed, with its own account, logs and log
  rotation;
- **nginx** in front of it with a **Let's Encrypt certificate** that renews itself, plain HTTP
  redirected to HTTPS, and SELinux left enforcing.

The program is [`examples/rhel-vps`](https://github.com/fettleops/fettle/tree/dev/examples/rhel-vps)
in fettle's repository. One program serves every release named above: what differs between them
(EPEL, nginx's HTTP/2 line, dnf-automatic's options, how a swap file is made) it chooses from the
facts fettle gathers when it connects. fettle needs nothing on the server but `sshd` and a POSIX
shell: no agent and no Python.

This page explains what is particular to the Red Hat family. The roles have the same shape as the
Ubuntu example's, and the explanations there of the language (kinds, triggers, secrets,
templates) are not repeated here.

## Running it

The program has one host, `web1` at `203.0.113.10`, serving `app.example.com`. To run it
against a machine of your own:

[= steps =]
1. Copy `examples/rhel-vps` somewhere of your own, and work in that directory.
2. In `inventory.fettle`, change the `host` line's address and the host's `domain` (a DNS name
   whose A record points at the machine: Let's Encrypt issues the certificate for it).
3. Still in `inventory.fettle`, set `connect all`'s `user` to your image's login user: `rocky`
   on Rocky Linux, `almalinux` on AlmaLinux, `cloud-user` on RHEL, `fedora` on Fedora.
4. Put your public SSH key, the one the `deploy` account will accept, in `files/admin.pub`:

   ```sh
   cp ~/.ssh/id_ed25519.pub files/admin.pub
   ```

5. Replace `secrets.vault` with a vault of your own holding the database password. `fettle vault
   create` opens your editor on the plaintext and seals it with a passphrase when you close it:

   ```sh
   rm secrets.vault
   fettle vault create secrets.vault
   ```

   The vault holds one line:

   ```fettle
   helloDbPassword = "a long random password"
   ```

6. On Red Hat's own RHEL (not a rebuild), install `epel-release` once by hand, as
   [EPEL's instructions](https://docs.fedoraproject.org/en-US/epel/getting-started/) say: RHEL's
   repositories do not carry it, and the program, finding it installed, leaves it alone. Rocky
   Linux, AlmaLinux and Fedora need nothing here.
7. Check the program, record the server's host key, see the plan, and apply it:

   ```sh
   fettle check
   fettle trust web1
   fettle plan web1
   fettle apply web1
   ```

   `fettle trust` shows the key's fingerprint and records it once you confirm; skip it if you
   have already reached the server with `ssh`, which recorded the key fettle checks.
   `plan` and `apply` ask for the vault's passphrase (or take `--vault-password-file`). `check`
   reads no machine: it type-checks every file and template, so a typo in a role or a template
   fails here, not halfway through a run.
[= /steps =]

The login user may run sudo without a password on each of these cloud images; that is all fettle
needs.

## The files

[= filetree =]
rhel-vps/
├── inventory.fettle          the machines, their variables and their roles
├── kinds/
│   ├── firewalld.fettle      firewalldService
│   ├── selinux.fettle        seBoolean
│   └── postgres.fettle       pgRole, pgDatabase
├── roles/
│   ├── base.fettle           baseSystem: name, clock, swap, EPEL, packages, updates
│   ├── admin.fettle          operator, sshHardening
│   ├── firewall.fettle       firewall: firewalld and fail2ban
│   ├── postgres.fettle       postgresServer, database
│   ├── app.fettle            appServer: the Python app under systemd
│   ├── web.fettle            nginxSite: nginx, SELinux and Let's Encrypt
│   └── *.tmpl                seven templates of config files
├── files/
│   ├── hello.py              the app
│   └── admin.pub             the operator's public SSH key
└── secrets.vault             the database password, encrypted
[= /filetree =]

The seven templates and the app are the Ubuntu example's, byte for byte (fettle's tests hold them
to that), and are quoted and explained on [its page](/examples/ubuntu-vps/):
an sshd configuration, a fail2ban jail, the backup script, gunicorn's configuration, the app's
systemd unit and log rotation, and the nginx site. Nothing in them is particular to a
distribution, since every path they name is one the roles pass in.

### inventory.fettle

The inventory is the Ubuntu example's with two differences: the login user, which is the image's
(`rocky` here), and the comment that names it for each distribution. `connect all` says how fettle
reaches every host, and `become = Sudo` is Ansible's `become: true`. The `apply` block at the end
is the playbook: every host of the group `vps` gets these roles, in this order.

<!-- file: inventory.fettle -->
```fettle
/* The inventory: which machines there are, what is particular to each, and
   which roles they get. It plays the part of Ansible's inventory, group_vars
   and site playbook at once. To use the example on your own VPS, change the
   `host` line and its `domain`, the `connect` user if your image's is not
   `rocky`, put your public SSH key in files/admin.pub, and make your own
   `secrets.vault`; nothing in `roles/` names a machine.
   */
import roles.{
  App,
  Database,
  Site,
  appServer,
  baseSystem,
  database,
  firewall,
  nginxSite,
  operator,
  postgresServer,
  sshHardening,
}

/* The variables every VPS has, with their types. Ansible's group_vars are
   untyped; here a host that leaves out a field with no default, or gives a
   string where a size belongs, is an error at `fettle check`, before any
   machine is touched.
   */
data VpsVars(
  hostname: string,
  // A DNS name that points at the machine: Let's Encrypt issues the
  // certificate for it.
  domain: string,
  timezone: string = "UTC",
  swap: size = 1GiB,
  // The account for the person who runs the machine, made beside the image's
  // own login user.
  admin: string = "deploy",
  adminKeys: [string],
  // Where Let's Encrypt may write about the certificate; `none` registers
  // without an address.
  acmeEmail: string? = none,
  appWorkers: int = 2,
  // How many days of nightly database dumps to keep.
  backupDays: int = 14,
)

/* How fettle reaches every host: as the cloud image's default user, which may
   sudo without a password, with each resource applied as root (Ansible's
   `become: true`). That user is `rocky` on Rocky Linux, `almalinux` on
   AlmaLinux, `cloud-user` on RHEL and `fedora` on Fedora. fettle needs
   nothing on the machine but sshd and a POSIX shell.
   */
connect all
  user = "rocky"
  become = Sudo

// The group's settings are defaults; a host's own lines win.
group vps: VpsVars
  timezone = "America/Montreal"
  // `local` reads a file of the project when the program is checked.
  adminKeys = [local("files/admin.pub").trim()]
  /* The address fettle connects to, and the public name whose DNS A record
     points at it.
     */
  host web1 at "203.0.113.10"
    hostname = "web1"
    domain = "app.example.com"
    swap = 2GiB

// The one secret, read from a vault sealed at rest and committed beside the
// program. Its value is a `secret`: fettle never prints it, and it cannot be
// compared or put into a string by mistake.
val dbPassword = secret.vault("secrets.vault", "helloDbPassword")

val helloDb = Database(name = "hello", owner = "hello")
val hello = App(name = "hello", port = 8000, database = helloDb)

/* Every host of `vps` gets these roles, applied in this order on each run.
   `h` is the host, and `h.vars` its `VpsVars`; `h.login` is the account
   fettle logs in as, which must stay allowed by sshd.
   */
apply vps as h ->
  baseSystem(h.vars.hostname, h.vars.timezone, h.vars.swap)
  operator(h.vars.admin, h.vars.adminKeys)
  sshHardening([h.login, h.vars.admin])
  firewall(["ssh", "http", "https"])
  postgresServer(h.vars.backupDays, [helloDb])
  database(helloDb, dbPassword)
  appServer(hello, h.vars.appWorkers, dbPassword)
  nginxSite(Site(h.vars.domain, hello.port, h.vars.acmeEmail))
```

### kinds/firewalld.fettle

A `kind` is a resource type of the project's own: `probe` reads the machine, `ok` judges what it
printed, `apply` puts things right, and `show` is what the plan prints. The kernel setting, the
host name and the time zone need none of the project's own: fettle has the kinds `sysctl`,
`hostname` and `timezone` built in, and `roles/base.fettle` uses them directly.

firewalld keeps two configurations: the running one, and the permanent one it loads when it
starts. `firewall-cmd --add-service` changes the first, `--permanent --add-service` the second;
Ansible's firewalld module takes `immediate: true` and `permanent: true` to do both, and so does
this kind's `apply`. The probe asks the permanent configuration, which is the one a reboot keeps.
`firewall-cmd` answers a query with its exit status, so `ok` reads `probe.exit` rather than the
output. The parameter `allowed`, true unless a caller says otherwise, makes the same kind shut a
service: `ok` compares the exit status with it, and a local `val`, `change`, holds the option
(`--add-service` or `--remove-service`) that both commands take.

<!-- file: kinds/firewalld.fettle -->
```fettle
/* Resource kinds of this project's own, for what fettle has no built-in kind
   for. A `kind` is what an Ansible user writes a custom module in Python for,
   in four lines: `probe` reads the state on the machine, `ok` says from what
   it printed whether the state is right, `apply` puts it right, and `show` is
   the line `fettle plan` prints when it is not. fettle runs `apply` only where
   `ok` is false, then probes again and fails the resource if `ok` still does
   not hold, so a kind is idempotent by construction: it has no way to run a
   command without asking first.

   Every probe of a host runs in one SSH round trip at plan time, with the
   built-in kinds' own. The roles import these kinds as they would a role:
   `import kinds.{firewalldService}`.

   This file holds firewalld's, the firewall of the RHEL family: a service it
   lets in or keeps out, by the name firewalld gives it (`ssh`, `http`,
   `https`).
   */
module kinds

/* One service let in through the default zone, or with `allowed = false`
   kept out, now and after a reload or a reboot. firewalld keeps two
   configurations, the running one and the permanent one it loads at start;
   `apply` changes both, as Ansible's firewalld module does with `permanent`
   and `immediate`, so nothing waits for a reload. The probe asks the
   permanent one, and `firewall-cmd` answers with its exit status: 0 when the
   service is in. `change` is the option both commands take, worked out once
   for the parts after it. firewall-cmd talks to the running daemon, so the
   role starts firewalld before any of these; on a host without firewalld yet
   the probe fails as a missing program, and the plan waits for the
   `package "firewalld"` before it.
   */
kind firewalldService(name: string, allowed: bool = true)
  probe = cmd"firewall-cmd --permanent --query-service=$name"
  ok = (probe.exit == 0) == allowed
  val change =
    if allowed then "--add-service=$name"
    else "--remove-service=$name"
  apply = sh"""
    firewall-cmd $change &&
      firewall-cmd --permanent $change
    """
  show = if allowed then "allow $name" else "close $name"
```

### kinds/selinux.fettle

SELinux is enforcing on every image of the family, and the program leaves it so. What nginx needs
beyond its policy is one boolean, set with `setsebool -P` as an administrator would; the kind
reads it back with `getsebool`. A kind may declare small functions of its own beside it, as
`onOff` here.

<!-- file: kinds/selinux.fettle -->
```fettle
/* SELinux, enforcing on every RHEL-family image: a boolean of its policy,
   one of the switches that let a confined service do a little more.
   */
module kinds

// SELinux's word for a boolean's state, as getsebool prints it.
onOff(value: bool) -> string = if value then "on" else "off"

/* A boolean set, in the running policy and for every boot after (`-P`).
   `getsebool` prints `<name> --> on` or `<name> --> off`.
   */
kind seBoolean(name: string, value: bool)
  probe = cmd"getsebool $name"
  ok = probe.stdout.trim() == "$name --> ${onOff(value)}"
  apply = cmd"setsebool -P $name ${onOff(value)}"
  show = "${probe.stdout.trim()} -> ${onOff(value)}"
```

### kinds/postgres.fettle

The database role and the database, through `psql` on the local socket. These are the Ubuntu
example's kinds unchanged: PostgreSQL's SQL does not depend on the distribution.

<!-- file: kinds/postgres.fettle -->
```fettle
/* PostgreSQL's own objects: a role that may log in, and a database. Both talk
   to the server with psql through its local socket, so the resources that use
   them run `as "postgres"`, the superuser account that socket lets in without
   a password.

   psql reads the SQL on its standard input, and `:'r'` and `:"r"` in it are
   the variable set with `-v r=…`, quoted by psql as a literal and as a name:
   no value is ever spliced into SQL text.
   */
module kinds

/* A role that may log in with `password`, made if it is missing. The password
   is a `secret`, so fettle lets it reach the machine on standard input only:
   never in a command line, the plan, or a log. It is dollar-quoted, so a
   quote or a backslash in it is just a character.

   The probe sees whether the role exists, not what its password is, so
   `apply` never touches the password of a role that is there. Setting it is
   the action `setPassword`, which runs only when a trigger fires it: the
   `app` role fires it when the file that holds the password changes.
   */
kind pgRole(name: string, password: secret)
  probe = cmd"psql -tA -v r=$name".stdin("""
    SELECT 1 FROM pg_roles WHERE rolname = :'r';
    """)
  ok = probe.stdout.trim() == "1"
  apply = cmd"psql -v ON_ERROR_STOP=1 -v r=$name".stdin(
    secret.concat(
      """CREATE ROLE :"r" LOGIN PASSWORD $$p$$""",
      password,
      "$$p$$;",
    ),
  )
  action setPassword = cmd"psql -v ON_ERROR_STOP=1 -v r=$name".stdin(
    secret.concat("""ALTER ROLE :"r" PASSWORD $$p$$""", password, "$$p$$;"),
  )
  show = "create role $name"

// A database owned by `owner`, made with createdb if it is missing.
kind pgDatabase(name: string, owner: string)
  probe = cmd"psql -tA -v d=$name".stdin("""
    SELECT 1 FROM pg_database WHERE datname = :'d';
    """)
  ok = probe.stdout.trim() == "1"
  apply = cmd"createdb --owner $owner $name"
  show = "create database $name owned by $owner"
```

### roles/base.fettle

The machine itself. The `assert` at the top stops the run on any other system before anything
changes: `host.distro` is `Rhel(9)` or `Rhel(10)` on RHEL, Rocky Linux and AlmaLinux, and
`Fedora(44)` on Fedora 44. RHEL 8 is refused: its sshd reads no `sshd_config.d`, so the file that
turns off passwords and root logins would be written there and never read. On Rocky Linux 8,
`fettle plan` and `fettle apply` both say so, exit with 1 and change nothing:

```
error[E0315]: written for RHEL 9+ and Fedora, not Rhel(8)
  --> roles/base.fettle:36:3
   |
36 |   assert supported else "written for RHEL 9+ and Fedora, not ${host.distro}
"
   |   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
^ `assert`
web1
  the program cannot be evaluated for it; its errors are reported above

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions. 1 host not plann
ed.
```

**EPEL.** RHEL and its rebuilds find htop, certbot, fail2ban and gunicorn in EPEL, which the
package `epel-release` adds. dnf cannot install, in one transaction, a package from a repository
that the same transaction adds, and nothing in the program says so: fettle's plan sees that the
repositories do not hold `htop` yet while a package before it is still to install, and marks it
`(not in the repositories yet)`. Apply then installs `epel-release` in a transaction of its own,
looks again, and installs htop from EPEL. The order of the lines is the whole of it. On Fedora,
which ships those packages itself, the `if` declares nothing.

**dnf-automatic.** Fedora 41 and later run dnf5, whose plugin package `dnf5-plugin-automatic`
provides the name `dnf-automatic`. fettle asks dnf which installed package provides a name, so the
one line `package "dnf-automatic"` is right on every release. The option that reboots after a
kernel update, `reboot = when-needed`, is newer than RHEL 9's dnf-automatic, so it is written
everywhere but there. A timer drop-in moves the daily run to 04:00.

**Swap.** RHEL's XFS takes a plainly allocated swap file. Fedora's btrfs needs one that is not
copy-on-write, which `mkswap --file` makes.

<!-- file: roles/base.fettle -->
```fettle
/* The machine itself: its name, clock, swap, base packages and unattended
   security upgrades. Every file in `roles/` is in the module `roles`, which
   the inventory imports from.
   */
module roles

/* curl is not in the list: the images have curl-minimal, which provides
   the same command and which the full package conflicts with.
   */
val basePackages = [
  "ca-certificates",
  "cronie",
  "git",
  "htop",
  "rsync",
  "unzip",
  "vim-enhanced",
]

// The kernel settings, applied now and at every boot: swap only under real
// memory pressure, and keep the file system's caches a little longer.
val kernelSettings = { "vm.swappiness": "10", "vm.vfs_cache_pressure": "50" }

role baseSystem(name: string, timezone: string, swap: size)
  /* The paths and package names below are those of RHEL 9 and 10, their
     rebuilds (Rocky Linux, AlmaLinux) and Fedora. `host.distro` is a fact
     gathered when fettle connects, `Rhel(_)` for RHEL and its rebuilds; on
     any other system the run stops here with this message, before anything
     changes. RHEL 8 is one: its sshd reads no `sshd_config.d`, so the
     settings of `sshHardening` would do nothing there.
     */
  val supported = match host.distro
    Rhel(release) -> release >= 9
    Fedora(_) -> true
    _ -> false
  assert supported else "written for RHEL 9+ and Fedora, not ${host.distro}"

  /* The host name. On a cloud image cloud-init sets it back from the
     provider's metadata at every boot unless told to keep it.
     */
  file "/etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg"
    content = "preserve_hostname: true\n"

  /* The name resolves locally first, so `sudo` never waits on DNS for it.
     `replaces` keeps it one line when the name changes.
     */
  lineInFile "/etc/hosts"
    line = "127.0.1.1 $name"
    replaces = "127\\.0\\.1\\.1[[:space:]].*"

  // The running name and /etc/hostname, set by `hostnamectl`.
  hostname name

  // /etc/localtime, set by `timedatectl set-timezone`.
  timezone timezone

  /* EPEL, the Fedora project's extra packages for Enterprise Linux, where
     RHEL and its rebuilds find htop, certbot, fail2ban and gunicorn. Fedora
     ships all of them itself and has no `epel-release`. Rocky Linux and
     AlmaLinux carry `epel-release` in their own repositories; Red Hat's RHEL
     does not, and there it is installed once by hand, as EPEL's instructions
     say, after which this line finds it installed.
     */
  if host.distro is Rhel(_)
    package "epel-release"

  /* dnf installs packages that stand next to each other in one transaction,
     which cannot install from a repository it adds. A package the
     repositories do not hold yet, such as htop before EPEL is there, waits:
     the plan says `(not in the repositories yet)`, and it installs in a
     later transaction, once `epel-release` has.
     */
  for p in basePackages
    package p

  // cron runs the nightly database backup; cronie is its daemon.
  service "crond"
    running = true
    enabled = true

  /* A swap file, so a burst of memory use slows the machine down rather than
     killing a process. `creates` makes the command idempotent: it runs only
     while /swapfile does not exist. XFS, the RHEL family's file system, takes
     a plain allocated file. On btrfs, Fedora's, swap needs a file that is
     not copy-on-write, which `mkswap --file` makes.
     */
  val size = swap.toString()
  val makeSwap = match host.distro
    Fedora(_) -> cmd"mkswap --file /swapfile --size $size"
    _ -> sh"""
      fallocate -l $size /swapfile && chmod 600 /swapfile && mkswap /swapfile
      """

  val swapfile = command "swapfile"
    run = makeSwap
    creates = "/swapfile"

  /* `on swapfile -> run` is this command's guard: it runs only in a run that
     made the file, to switch it on.
     */
  command "swapon"
    run = cmd"swapon /swapfile"
    on swapfile -> run

  lineInFile "/etc/fstab"
    line = "/swapfile none swap defaults 0 0"

  /* Each setting in the running kernel and in a file of /etc/sysctl.d for
     the next boot, as Ansible's sysctl module does.
     */
  for (key, value) in kernelSettings
    sysctl key
      value = value

  /* Security updates installed every day, unattended, by dnf-automatic.
     Fedora 41 and later run dnf5, whose `dnf5-plugin-automatic` provides the
     name `dnf-automatic`; fettle asks dnf for the package that provides a
     name, so the one line serves both. The timer is `dnf-automatic.timer`
     on both.
     */
  package "dnf-automatic"

  /* A reboot when an update needs one (a new kernel or glibc) is the
     `reboot` option, which RHEL 9's dnf-automatic is older than: there the
     line is left out, and a kernel update waits for the operator's reboot.
     */
  val rhel9 = match host.distro
    Rhel(release) -> release < 10
    _ -> false
  val reboot = if rhel9 then [] else ["reboot = when-needed"]

  file "/etc/dnf/automatic.conf"
    content = lines(
      ["[commands]", "upgrade_type = security", "apply_updates = yes"]
        + reboot
        + ["", "[emitters]", "emit_via = stdio"],
    )

  /* The timer runs at 04:00, give or take half an hour, rather than the
     stock 06:00, so a reboot comes at a quiet hour. `OnCalendar=` with
     nothing clears the stock time before the line that sets the new one.
     The package ships the timer but no drop-in directory for it.
     */
  directory "/etc/systemd/system/dnf-automatic.timer.d"
  val schedule = file "/etc/systemd/system/dnf-automatic.timer.d/fettle.conf"
    content = lines(
      [
        "[Timer]",
        "OnCalendar=",
        "OnCalendar=*-*-* 04:00",
        "RandomizedDelaySec=30m",
      ],
    )

  service "dnf-automatic.timer"
    running = true
    enabled = true
    on schedule -> restart
```

### roles/admin.fettle

The operator's account and sshd. Two things differ from Ubuntu: the administrators' group is
`wheel`, and the service is `sshd`, started by its own unit rather than a socket, so the role
keeps it enabled too. The family's `sshd_config` reads `sshd_config.d/*.conf` first and keeps the
first value it sees, as Ubuntu's does, so `00-hardening.conf` wins over the image's `50-` files.

<!-- file: roles/admin.fettle -->
```fettle
/* Who may log in, and how: the operator's own account with sudo, and an sshd
   that accepts keys only.
   */
module roles

/* The person who runs the machine: an account of their own, their SSH keys,
   and sudo. `wheel` is the RHEL family's administrators' group.
   */
role operator(name: string, keys: [string])
  /* `authorizedKeys` is exclusive: the account's authorized_keys holds these
     keys and no others, so a key taken out of the inventory is taken off the
     machine on the next apply.
     */
  user name
    shell = "/bin/bash"
    groups = ["wheel"]
    authorizedKeys = keys

  /* `wheel` may sudo with the account's password, which this account does
     not have. A sudoers file with a mistake in it can lock everyone out of
     sudo. `validate` runs `visudo` on the staged copy (`staged`) and the
     file is moved into place only if it passes.
     */
  file "/etc/sudoers.d/90-$name"
    content = "$name ALL=(ALL) NOPASSWD: ALL\n"
    mode = 0o440
    validate = cmd"visudo -cf $staged"

/* sshd accepts keys only, never a password and never root, and only from the
   `allowed` accounts. The RHEL family's sshd_config reads the `.conf` files
   in `sshd_config.d` before its own lines and keeps the first value it sees
   for each setting, so a file named `00-…` wins over the image's `50-`
   files.
   */
role sshHardening(allowed: [string])
  /* `sshd -t` checks the staged file before it replaces the old one: an sshd
     that cannot read its configuration would refuse the next login, fettle's
     own included.
     */
  val conf = file "/etc/ssh/sshd_config.d/00-hardening.conf"
    content = render("sshd-hardening.conf.tmpl", allowed = allowed.unique())
    mode = 0o600
    validate = cmd"sshd -t -f $staged"

  /* A reload, not a restart: sshd rereads its configuration and the open
     sessions, fettle's among them, stay up.
     */
  service "sshd"
    running = true
    enabled = true
    on conf -> reload
```

### roles/firewall.fettle

firewalld is the family's firewall. It is started before any service is let in, since
`firewall-cmd` works through the running daemon, and its default zone already lets SSH in, so
starting it never cuts off the session fettle is working through. fail2ban's packaging in Fedora
and EPEL bans through firewalld; the jail only has to read sshd's failures from the journal, which
takes `python3-systemd`.

The default zone of a fresh image opens more than SSH: `cockpit`, the web console on port 9090,
on Rocky and AlmaLinux, and `mdns` on Fedora. The role's `closed`, which names those two unless a
caller passes another list, shuts them with the same kind, so the zone ends up holding only what
the program asked for and `dhcpv6-client`.

<!-- file: roles/firewall.fettle -->
```fettle
/* The firewall and the guard on SSH: firewalld lets in what `allowed` names
   and shuts what `closed` names, so the default zone keeps open only those
   and `dhcpv6-client`, and fail2ban bans an address that keeps failing to
   log in.
   */
module roles

import kinds.{firewalldService}

/* `allowed` and `closed` hold firewalld's own service names, such as `ssh`
   and `https` (`firewall-cmd --get-services` lists them), each let in or
   shut by the project's own kind `firewalldService` (kinds/firewalld.fettle).
   Besides SSH, the images' default zone also lets in `cockpit`, the web
   console on port 9090 (on Rocky and AlmaLinux), or `mdns` (on Fedora),
   which `closed` shuts by default, and `dhcpv6-client`, which stays because
   a host that gets its IPv6 address over DHCPv6 needs it. Shutting a service
   the image never opened is already as declared.
   */
role firewall(
  allowed: [string],
  closed: [string] = ["cockpit", "mdns"],
  bantime: duration = 1h,
  maxRetry: int = 5,
)
  package "firewalld"

  /* firewalld is installed but not running on a fresh Rocky or AlmaLinux
     image, and not installed at all on Fedora's. It starts before the rules,
     as `firewall-cmd` works through the running daemon. Its default zone
     lets SSH in already, so starting it never cuts off the SSH session
     fettle is working through.
     */
  service "firewalld"
    running = true
    enabled = true

  for service in allowed
    firewalldService service

  for service in closed
    firewalldService service
      allowed = false

  /* fail2ban reads sshd's failures from the systemd journal, which needs
     python3-systemd, and bans through firewalld, which its packaging in
     Fedora and EPEL sets up.
     */
  package "fail2ban"
  package "python3-systemd"

  val jail = file "/etc/fail2ban/jail.d/sshd.local"
    content = render("sshd.jail.tmpl", bantime = bantime, maxRetry = maxRetry)

  service "fail2ban"
    running = true
    enabled = true
    on jail -> reload
```

### roles/postgres.fettle

The family's PostgreSQL packaging installs the server and leaves the rest to the administrator:
it makes no cluster and starts nothing. `postgresql-setup --initdb` makes the cluster, once
(`creates`); the access rules and the password setting are written next, before the first start,
so a new host starts with them and a later change reloads. The stock `pg_hba.conf` asks an identd
for TCP connections, which no server here runs, so the role writes its own, with SCRAM passwords
for connections from this machine. RHEL 9's PostgreSQL 13 would still store new passwords as MD5,
which SCRAM authentication refuses, so `password_encryption` is set everywhere.

<!-- file: roles/postgres.fettle -->
```fettle
/* PostgreSQL: the server, the app's database and its owner, and a nightly
   backup.
   */
module roles

import kinds.{pgDatabase, pgRole}

data Database(name: string, owner: string)

// The cluster's directory, where the RHEL family's packaging keeps it.
val pgData = "/var/lib/pgsql/data"

/* The distribution's PostgreSQL, which listens on localhost only, with
   every database in `backups` dumped each night and dumps older than
   `keepDays` deleted.
   */
role postgresServer(keepDays: int, backups: [Database])
  package "postgresql-server"

  /* The package installs the server but makes no cluster: that is
     `postgresql-setup --initdb`, run once. PG_VERSION is the first file it
     writes, so `creates` runs it only on a host that has no cluster yet.
     */
  command "initdb"
    run = cmd"postgresql-setup --initdb"
    creates = "$pgData/PG_VERSION"

  /* The cluster as made lets a local account in as the database role of the
     same name (`peer`) and asks an identd for connections over TCP
     (`ident`), which no server here runs. The app connects to 127.0.0.1
     with a password, so TCP from this machine takes a password instead,
     checked with SCRAM.
     */
  val access = file "$pgData/pg_hba.conf"
    content = lines(
      [
        "# Managed by fettle (roles/postgres.fettle).",
        "# TYPE  DATABASE  USER  ADDRESS       METHOD",
        "local   all       all                 peer",
        "host    all       all   127.0.0.1/32  scram-sha-256",
        "host    all       all   ::1/128       scram-sha-256",
      ],
    )
    owner = "postgres"
    group = "postgres"
    mode = 0o600

  /* PostgreSQL 13, RHEL 9's, stores new passwords as MD5 unless told
     otherwise, and `scram-sha-256` above accepts only SCRAM; 14 and later
     store SCRAM already.
     */
  val scram = lineInFile "$pgData/postgresql.conf"
    line = "password_encryption = scram-sha-256"
    replaces = "#?password_encryption[[:space:]]*=.*"

  /* Both files are written before the first start on a new host; a later
     change to either takes a reload.
     */
  service "postgresql"
    running = true
    enabled = true
    on access, scram -> reload

  // The packaging's own place for dumps, in postgres's home.
  val dumps = directory "/var/lib/pgsql/backups"
    owner = "postgres"
    group = "postgres"
    mode = 0o700

  /* The script is a template, so the databases and the retention come from
     the program; using `dumps.path` orders the script after the directory.
     */
  val script = file "/usr/local/bin/pg-backup"
    content = render(
      "pg-backup.sh.tmpl",
      dir = dumps.path,
      databases = backups.map(d -> d.name),
      keepDays = keepDays,
    )
    mode = 0o755

  /* One file in /etc/cron.d, known by its name, so a changed schedule changes
     this job and never adds a second one.
     */
  cron "pg-backup"
    schedule = "15 3 * * *"
    user = "postgres"
    command = cmd"${script.path}"

/* A database and the role that owns it, which logs in with `password`: the
   project's own kinds `pgRole` and `pgDatabase` (kinds/postgres.fettle).
   */
role database(db: Database, password: secret)
  /* `as` runs the resources in its block, probes included, as that account:
     psql connects as the `postgres` superuser through the local socket, with
     no password. The role is written first and the database names it as
     owner, so they run in that order.
     */
  as "postgres"
    val owner = pgRole db.owner
      password = password

    pgDatabase db.name
      owner = owner.name
```

### roles/app.fettle

The app, as on Ubuntu, with the family's package names: gunicorn is `python3-gunicorn`, from EPEL
on RHEL and its rebuilds. It is declared after `epel-release`, so it waits for EPEL as htop does.
The app's unit is the Ubuntu example's template, sandboxed by systemd; SELinux runs it unconfined,
as it runs every service started from a unit in `/etc/systemd/system`.

<!-- file: roles/app.fettle -->
```fettle
/* The app: a small Python web app (files/hello.py) run by gunicorn as a
   systemd service, under an account of its own, listening on localhost only;
   nginx is its front door.
   */
module roles

import kinds.{pgRole}

data App(
  name: string,
  port: int,
  database: Database,
  greeting: string = "Hello",
)

/* gunicorn is EPEL's on RHEL and its rebuilds, and installs from the
   repository `baseSystem` added.
   */
role appServer(app: App, workers: int, dbPassword: secret)
  package "python3-psycopg2"
  package "python3-gunicorn"

  /* A system account with no login shell: the app can read its code and
     settings and write its logs, and nothing else.
     */
  user app.name
    system = true
    home = "/srv/${app.name}"
    shell = "/usr/sbin/nologin"

  /* The code belongs to root and is only readable by the app, so a
     compromised app cannot rewrite itself.
     */
  val home = directory "/srv/${app.name}"
    owner = "root"
    group = app.name
    mode = 0o750

  /* `local` reads the file from the project when the program is checked, so
     the code is part of the program: a changed hello.py shows in the plan as
     a diff.
     */
  val code = file "${home.path}/${app.name}.py"
    content = local("files/hello.py")
    mode = 0o644

  val etc = directory "/etc/${app.name}"
    group = app.name
    mode = 0o750

  /* The database password reaches the machine only inside this file,
     readable by root and the app. Its content is a secret, so the plan shows
     `(secret)` and never a diff.
     */
  val env = file "${etc.path}/env"
    content = secret.concat(
      "DATABASE_URL=postgresql://${app.database.owner}:",
      dbPassword,
      "@127.0.0.1:5432/${app.database.name}\n"
        + "HELLO_GREETING=${app.greeting}\n",
    )
    group = app.name
    mode = 0o640

  val logs = directory "/var/log/${app.name}"
    owner = app.name
    group = "adm"
    mode = 0o750

  val conf = file "${etc.path}/gunicorn.conf.py"
    content = render(
      "gunicorn.conf.py.tmpl",
      app = app,
      workers = workers,
      logs = logs.path,
    )
    mode = 0o644

  /* A changed unit file is followed by `systemctl daemon-reload` before the
     service is touched; fettle does that itself.
     */
  val unit = file "/etc/systemd/system/${app.name}.service"
    content = render(
      "app.service.tmpl",
      app = app,
      home = home.path,
      env = env.path,
      conf = conf.path,
    )

  /* New code, settings or unit: one restart at the end of the run, however
     many of them changed.
     */
  service app.name
    running = true
    enabled = true
    on code, env, conf, unit -> restart

  /* A new password in the vault reaches PostgreSQL in the same run that
     writes it into `env`. This is the `database` role's own `pgRole`, written
     again here, as identical declarations merge into one resource, to give it
     the trigger: `setPassword` is an action of the kind, and runs only when
     `env` changes.
     */
  as "postgres"
    pgRole app.database.owner
      password = dbPassword
      on env -> setPassword

  file "/etc/logrotate.d/${app.name}"
    content = render(
      "app.logrotate.tmpl",
      logs = logs.path,
      user = app.name,
      service = app.name,
    )
```

### roles/web.fettle

nginx and the certificate, in the order the family needs. A package here starts nothing it
installs, and certbot's webroot challenge needs nginx answering on port 80, so the service is
declared right after the package, before certbot. Its trigger, `on conf -> reload`, names the
site declared further down: a trigger orders only its action, so nginx starts where it stands and
the reload runs once, after the site is written. The plan shows it there:

```
  ~ service nginx                                   start, enable
  …
  + file /etc/nginx/conf.d/app.example.com.conf     46 lines
  > service nginx                                   reload (file /etc/nginx/conf
.d/app.example.com.conf)
```

The stock server in `nginx.conf` answers every name on port 80 from `/usr/share/nginx/html`, so
certbot writes its challenge there, and the site keeps serving that directory for each renewal.
nginx reads every `.conf` file in `conf.d`; there is no `sites-enabled` and no stock site to
remove. Under SELinux nginx may not connect to an arbitrary port, the app's included, until
`httpd_can_network_connect` is on. RHEL 9 ships nginx 1.20, which takes HTTP/2 as a word of
`listen`; RHEL 10 and Fedora ship 1.26 or later, which want `http2 on`, and the template writes
the form the release's nginx reads.

<!-- file: roles/web.fettle -->
```fettle
/* The front door: nginx serving the app over HTTPS, with a Let's Encrypt
   certificate from certbot that renews itself, and plain HTTP redirected to
   HTTPS.
   */
module roles

import kinds.{seBoolean}

/* A public name proxied to the app on `upstreamPort`. `webroot` is the
   directory nginx serves Let's Encrypt's challenge files from: the root of
   the stock server in nginx.conf, which answers on port 80 for every name
   until the site's own server is there.
   */
data Site(
  domain: string,
  upstreamPort: int,
  acmeEmail: string? = none,
  webroot: path = "/usr/share/nginx/html",
)

role nginxSite(site: Site)
  package "nginx"
  package "certbot"

  /* A package of the RHEL family starts nothing it installs, and the first
     certificate needs nginx answering on port 80, so nginx starts here,
     before certbot runs. `conf` is the site, declared further down: a
     trigger orders only its action, so nginx still starts here and the
     reload comes once, after the site is written.
     */
  service "nginx"
    running = true
    enabled = true
    on conf -> reload

  /* SELinux confines nginx to what a web server needs, which does not
     include connecting to a port of its own choosing, such as the app's.
     This boolean (kinds/selinux.fettle) allows it, as `setsebool -P` does.
     */
  seBoolean "httpd_can_network_connect"
    value = true

  // Where certbot keeps the certificate of `site.domain`, and its chain.
  val certificate = "/etc/letsencrypt/live/${site.domain}/fullchain.pem"

  /* Let's Encrypt wants a contact address or an explicit "no address".
     `acmeEmail` is a `string?`; `Some(email)` matches it when it holds one,
     binding the string itself.
     */
  val contact = match site.acmeEmail
    none -> ["--register-unsafely-without-email"]
    Some(email) -> ["--email", email]

  /* The first certificate. Its site cannot be written before it exists
     (nginx refuses a certificate file that is not there), so certbot runs
     while nginx still serves only its stock server, whose root is `webroot`
     for every name on port 80. `creates` makes it run once; renewals are
     certbot's own (below). `contact`, a list, is spliced into the command as
     separate words.
     */
  val cert = command "certbot-${site.domain}"
    run = cmd"""
      certbot certonly --webroot -w ${site.webroot} -d ${site.domain}
        --non-interactive --agree-tos $contact
      """
    creates = certificate

  /* certbot-renew.timer runs `certbot renew` twice a day; each certificate
     it renews runs this hook, and nginx picks the new one up.
     */
  file "/etc/letsencrypt/renewal-hooks/deploy/reload-nginx"
    content = "#!/bin/sh\nsystemctl reload nginx\n"
    mode = 0o755
    after cert

  service "certbot-renew.timer"
    running = true
    enabled = true

  /* nginx 1.25.1 moved HTTP/2 from a word of `listen` to a line of its own,
     `http2 on`, and warns about the old form. Which nginx a release ships is
     known from the release, a fact fettle gathered on connecting: RHEL 9 and
     its rebuilds ship nginx 1.20, RHEL 10 and every current Fedora 1.26 or
     later.
     */
  val oldNginx = match host.distro
    Rhel(release) -> release < 10
    _ -> false

  /* The site, written once the certificate is there (`after cert`). nginx
     reads every `.conf` file in conf.d; there is no sites-enabled. The site
     keeps serving `webroot` for the challenges of each renewal. `validate`
     has nginx test the staged copy, inside a minimal configuration of its
     own, before it replaces the site in place: a mistake in the template
     stops the run here and the old site stays.
     */
  val conf = file "/etc/nginx/conf.d/${site.domain}.conf"
    content = render(
      "nginx-site.conf.tmpl",
      site = site,
      certificate = certificate,
      http2Line = !oldNginx,
    )
    validate = sh"""
      conf=$$(mktemp)
      trap 'rm -f "$$conf"' EXIT
      echo "events {} http { include $staged; }" >"$$conf"
      nginx -t -q -c "$$conf"
      """
    after cert
```

## Applying it to a real machine

[= warning =]
The program allows only SSH keys for the accounts it names, and turns the firewall on. Keep your
session open, or the provider's console at hand, until you have logged in again as `deploy`.
[= /warning =]

The output below was recorded on a fresh Fedora 44 VPS, with the host name and the domain
replaced by `web1` and `app.example.com`. Output lines wider than 80 columns are shown wrapped at
column 80, as a terminal wraps them.

### The first plan

`fettle plan` reads the machine in one SSH round trip and prints what applying would do, changing
nothing. `+` is a resource to create, `~` one to change, and `>` an action a trigger will run;
the last line counts them: 38 to create, 21 to change, 11 actions. Four things in it are the
family's or the image's. A package waiting to be installed shows the version dnf would install.
The machine's host name, `app.example.com` here, is the one the plan changes to `web1`.
Fedora ships htop, fail2ban, gunicorn and certbot itself, so there is no `epel-release` and no
package waits on one; on Rocky Linux, AlmaLinux and RHEL they are `(not in the repositories yet)`
until it is in. And Fedora's image has no firewalld: `firewall-cmd` cannot answer, so each
firewalld service, the two to be shut included, shows as to change until the package is
installed and the service runs.

```
web1 (fedora 44, amd64)
  + file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg  1 line
  ~ lineInFile /etc/hosts "127.0.1.1 web1"          1 line added
      @@ -9,0 +10 @@
      +127.0.1.1 web1
  ~ hostname web1                                   app.example.com -> web1
  …

Plan: 1 host; 38 to create, 21 to change, 0 to remove, 11 actions.
```

[= collapse "The whole plan" =]
```
web1 (fedora 44, amd64)
  + file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg  1 line
  ~ lineInFile /etc/hosts "127.0.1.1 web1"          1 line added
      @@ -9,0 +10 @@
      +127.0.1.1 web1
  ~ hostname web1                                   app.example.com -> web1
  ~ timezone America/Montreal                       UTC -> America/Montreal
  + package cronie                                  install 1.7.2-16.fc44
  + package git                                     install 2.98.0-1.fc44
  + package htop                                    install 3.4.1-3.fc44
  + package vim-enhanced                            install 9.2.1514-1.fc44
  ~ service crond                                   start, enable (not installed
 yet)
  > command swapfile                                /swapfile does not exist
  > command swapon                                  run (command swapfile)
  ~ lineInFile /etc/fstab "/swapfile none swap defaults 0 0"  1 line added
      @@ -6,0 +7 @@
      +/swapfile none swap defaults 0 0
  + sysctl vm.swappiness                            60 -> 10
  + sysctl vm.vfs_cache_pressure                    100 -> 50
  + package dnf-automatic                           install 5.4.10.0-1.fc44
  + file /etc/dnf/automatic.conf                    7 lines
  + directory /etc/systemd/system/dnf-automatic.timer.d
  + file /etc/systemd/system/dnf-automatic.timer.d/fettle.conf  4 lines
  ~ service dnf-automatic.timer                     daemon-reload, start, enable
 (not installed yet)
  > service dnf-automatic.timer                     restart (file /etc/systemd/s
ystem/dnf-automatic.timer.d/fettle.conf)
  + user deploy                                     groups wheel, shell /bin/bas
h, 1 key
  + file /etc/sudoers.d/90-deploy                   1 line
  + file /etc/ssh/sshd_config.d/00-hardening.conf   10 lines
  > service sshd                                    reload (file /etc/ssh/sshd_c
onfig.d/00-hardening.conf)
  + package firewalld                               install 2.4.4-1.fc44
  ~ service firewalld                               start, enable (not installed
 yet)
  ~ firewalldService ssh                            (firewall-cmd is not install
ed yet)
  ~ firewalldService http                           (firewall-cmd is not install
ed yet)
  ~ firewalldService https                          (firewall-cmd is not install
ed yet)
  ~ firewalldService cockpit                        (firewall-cmd is not install
ed yet)
  ~ firewalldService mdns                           (firewall-cmd is not install
ed yet)
  + package fail2ban                                install 1.1.0-16.fc44
  + package python3-systemd                         install 235-18.fc44
  + file /etc/fail2ban/jail.d/sshd.local            9 lines (its directory /etc/
fail2ban/jail.d is to be made by `package fail2ban`)
  ~ service fail2ban                                start, enable (not installed
 yet)
  > service fail2ban                                reload (file /etc/fail2ban/j
ail.d/sshd.local)
  + package postgresql-server                       install 18.6-1.fc44
  > command initdb                                  /var/lib/pgsql/data/PG_VERSI
ON does not exist
  + file /var/lib/pgsql/data/pg_hba.conf            5 lines (its directory /var/
lib/pgsql/data is to be made by `package cronie` … `command initdb` (12 earlier 
resources))
  ~ lineInFile /var/lib/pgsql/data/postgresql.conf "password_encryption = scram-
sha-256"  1 line added (no such file yet)
  ~ service postgresql                              start, enable (not installed
 yet)
  > service postgresql                              reload (file /var/lib/pgsql/
data/pg_hba.conf, lineInFile /var/lib/pgsql/data/postgresql.conf "password_encry
ption = scram-sha-256")
  + directory /var/lib/pgsql/backups                mode 0700, owner postgres:po
stgres (its directory /var/lib/pgsql is to be made by `package cronie` … `comman
d initdb` (12 earlier resources))
  + file /usr/local/bin/pg-backup                   7 lines
  + cron pg-backup                                  15 3 * * * as postgres (cron
 is not installed yet) (no user `postgres` yet)
  ~ pgRole hello                                    (cannot run as `postgres` ye
t)
  ~ pgDatabase hello                                (cannot run as `postgres` ye
t)
  + package python3-psycopg2                        install 2.9.10-5.fc44
  + package python3-gunicorn                        install 23.0.0-7.fc44
  + user hello                                      shell /usr/sbin/nologin, hom
e /srv/hello, system
  + directory /srv/hello                            mode 0750, owner root:hello
  + file /srv/hello/hello.py                        58 lines
  + directory /etc/hello                            mode 0750, group hello
  + file /etc/hello/env                             (secret), mode 0640
  > pgRole hello                                    setPassword (file /etc/hello
/env)
  + directory /var/log/hello                        mode 0750, owner hello:adm
  + file /etc/hello/gunicorn.conf.py                9 lines
  + file /etc/systemd/system/hello.service          23 lines
  ~ service hello                                   daemon-reload, start, enable
 (not installed yet)
  > service hello                                   restart (file /srv/hello/hel
lo.py, file /etc/hello/env, file /etc/hello/gunicorn.conf.py, file /etc/systemd/
system/hello.service)
  + file /etc/logrotate.d/hello                     15 lines
  + package nginx                                   install 1.30.9-2.fc44
  + package certbot                                 install 5.12.0-1.fc44
  ~ service nginx                                   start, enable (not installed
 yet)
  ~ seBoolean httpd_can_network_connect             httpd_can_network_connect --
> off -> on
  > command certbot-app.example.com                 /etc/letsencrypt/live/app.ex
ample.com/fullchain.pem does not exist
  + file /etc/letsencrypt/renewal-hooks/deploy/reload-nginx  2 lines (its direct
ory /etc/letsencrypt/renewal-hooks/deploy is to be made by `package cronie` … `c
ommand certbot-app.example.com` (17 earlier resources))
  ~ service certbot-renew.timer                     start, enable (not installed
 yet)
  + file /etc/nginx/conf.d/app.example.com.conf     47 lines (its directory /etc
/nginx/conf.d is to be made by `package nginx`)
  > service nginx                                   reload (file /etc/nginx/conf
.d/app.example.com.conf)

Plan: 1 host; 38 to create, 21 to change, 0 to remove, 11 actions.
```
[= /collapse =]

### Applying it

`fettle apply` prints the same plan, asks before going on (`--yes` answers), and reports each
resource as it is done; the lines below are those reports. The run took 108 s and made 63 changes.
Seven of the plan's 70 lines needed none. Three resources were found as declared once the packages
were in: the `firewalldService`s for `ssh`, which the default zone lets in already, and for
`cockpit`, which Fedora's zone does not open (it opens `mdns`, which was shut), and the directory
`/var/lib/pgsql/backups`, which the `postgresql-server` package ships with the mode and owner the
program asks for. The other four are the restarts of `dnf-automatic.timer` and `hello` and the
reloads of `fail2ban` and `postgresql`: this run started all four with their files in place. The
last count, `[70/70]`, takes in all seven, as nothing was left undone.

```
web1  changed file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg
web1  changed lineInFile /etc/hosts "127.0.1.1 web1"
web1  changed hostname web1
web1  changed timezone America/Montreal
web1  changed package cronie
  …
web1  [70/70]  changed 63
web1: done in 108 s. 63 changed, 0 failed, 0 unreachable.
```

[= collapse "The whole apply" =]
```
web1  changed file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg
web1  changed lineInFile /etc/hosts "127.0.1.1 web1"
web1  changed hostname web1
web1  changed timezone America/Montreal
web1  changed package cronie
web1  changed package git
web1  changed package htop
web1  changed package vim-enhanced
web1  changed service crond
web1  changed command swapfile
web1  changed command swapon: run
web1  changed lineInFile /etc/fstab "/swapfile none swap defaults 0 0"
web1  changed sysctl vm.swappiness
web1  changed sysctl vm.vfs_cache_pressure
web1  changed package dnf-automatic
web1  changed file /etc/dnf/automatic.conf
web1  changed directory /etc/systemd/system/dnf-automatic.timer.d
web1  changed file /etc/systemd/system/dnf-automatic.timer.d/fettle.conf
web1  changed service dnf-automatic.timer
web1  changed user deploy
web1  changed file /etc/sudoers.d/90-deploy
web1  changed file /etc/ssh/sshd_config.d/00-hardening.conf
web1  changed service sshd: reload
web1  changed package firewalld
web1  changed service firewalld
web1  changed firewalldService http
web1  changed firewalldService https
web1  changed firewalldService mdns
web1  changed package fail2ban
web1  changed package python3-systemd
web1  changed file /etc/fail2ban/jail.d/sshd.local
web1  changed service fail2ban
web1  changed package postgresql-server
web1  changed command initdb
web1  changed file /var/lib/pgsql/data/pg_hba.conf
web1  changed lineInFile /var/lib/pgsql/data/postgresql.conf "password_encryptio
n = scram-sha-256"
web1  changed service postgresql
web1  changed file /usr/local/bin/pg-backup
web1  changed cron pg-backup
web1  changed pgRole hello
web1  changed pgDatabase hello
web1  changed package python3-psycopg2
web1  changed package python3-gunicorn
web1  changed user hello
web1  changed directory /srv/hello
web1  changed file /srv/hello/hello.py
web1  changed directory /etc/hello
web1  changed file /etc/hello/env
web1  changed pgRole hello: setPassword
web1  changed directory /var/log/hello
web1  changed file /etc/hello/gunicorn.conf.py
web1  changed file /etc/systemd/system/hello.service
web1  changed service hello
web1  changed file /etc/logrotate.d/hello
web1  changed package nginx
web1  changed package certbot
web1  changed service nginx
web1  changed seBoolean httpd_can_network_connect
web1  changed command certbot-app.example.com
web1  changed file /etc/letsencrypt/renewal-hooks/deploy/reload-nginx
web1  changed service certbot-renew.timer
web1  changed file /etc/nginx/conf.d/app.example.com.conf
web1  changed service nginx: reload
web1  [70/70]  changed 63
web1: done in 108 s. 63 changed, 0 failed, 0 unreachable.
```
[= /collapse =]

### The second plan

Run again, the program finds nothing to do: every resource, the project's own kinds included,
reads as in place.

```
web1 (fedora 44, amd64)
  no changes

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions.
```

### What the machine does now

The site answers over HTTPS with its Let's Encrypt certificate, and plain HTTP is redirected:

```sh
$ curl -sI https://app.example.com/
HTTP/2 200
server: nginx/1.30.9
content-type: text/plain; charset=utf-8
strict-transport-security: max-age=31536000
x-content-type-options: nosniff

$ curl -sI http://app.example.com/
HTTP/1.1 301 Moved Permanently
Server: nginx/1.30.9
Location: https://app.example.com/

$ curl -s https://app.example.com/
Hello from web1: 4 visits so far.
```

`fettle run` runs one command on the inventory's hosts; here the firewall, SELinux and the
services. The firewall holds the three services the program let in and `dhcpv6-client`, and
neither `cockpit` nor `mdns`:

```sh
$ fettle run web1 --become -- \
    sh -c 'firewall-cmd --list-services; getenforce; \
    getsebool httpd_can_network_connect; for s in nginx postgresql hello \
    fail2ban certbot-renew.timer dnf-automatic.timer; do \
    echo "$s $(systemctl is-active $s)"; done'
web1  exited with status 0
  | dhcpv6-client http https ssh
  | Enforcing
  | httpd_can_network_connect --> on
  | nginx active
  | postgresql active
  | hello active
  | fail2ban active
  | certbot-renew.timer active
  | dnf-automatic.timer active

Run: 1 host; 1 succeeded, 0 failed, 0 unreachable.
```

## Tested on

| Distribution | Machine | Result |
|---|---|---|
| Fedora 44 | a new VPS, the run recorded above, with fettle at commit ffbc0a4 | 63 changed, none failed, in 108 s; no changes on a second plan, nor on one after a reboot |
| Rocky Linux 10 | a new VPS, with fettle at commit f1a12f8 | 62 changed, none failed, in 172 s; no changes on a second plan; the site served over HTTPS with SELinux enforcing |
| Rocky Linux 9 | a new VPS on which `upgrade "full"` had been run first, with fettle at commit 0eb728b | 62 changed, none failed, in 274 s; no changes on a second plan, nor on one after a reboot; the site served over HTTPS with SELinux enforcing |

Written for RHEL 9 and 10, Rocky Linux and AlmaLinux 9 and 10, and Fedora 41 and later. fettle's
own tests evaluate it for RHEL 9 and 10 and Fedora 41 and 44, and check every difference between
them named on this page; the other releases have not been run. Its release-dependent choices (EPEL,
nginx's HTTP/2 line, dnf-automatic's reboot option, the swap file) are made from the release
fact, so a later release of either family is placed by its number.
