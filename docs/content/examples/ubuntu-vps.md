---
title: An Ubuntu or Debian VPS
summary: A fresh Ubuntu or Debian server set up the way many people run one, file by file, with the real output of applying it.
weight: 10
---

This is a whole fettle program for a freshly installed Ubuntu or Debian server: the setup a great
many people do by hand, or with an Ansible playbook, on each new VPS. Running it on a fresh
machine gives you:

- **the host name, time zone and a 2 GiB swap file**, with kernel settings that use swap only
  under real memory pressure;
- **unattended security upgrades**, rebooting at 04:30 when an update needs it;
- **an operator account** (`deploy`) with your SSH keys and sudo;
- **SSH that takes keys only**: no passwords, no root, only the accounts named;
- **a firewall** (ufw) letting in only SSH, HTTP and HTTPS, and **fail2ban** banning an address
  that keeps failing to log in;
- **PostgreSQL** with the app's database and its owner, whose password comes from an encrypted
  vault, and a **nightly backup** of every database, kept for 14 days;
- **a Python web app** under gunicorn and systemd, sandboxed, with its own account, logs and log
  rotation;
- **nginx** in front of it with a **Let's Encrypt certificate** that renews itself, plain HTTP
  redirected to HTTPS.

The program is [`examples/ubuntu-vps`](https://github.com/fettleops/fettle/tree/dev/examples/ubuntu-vps)
in fettle's repository. It was applied to a real VPS with the result shown at the end of this page.
fettle needs nothing on the server but `sshd` and a POSIX shell: no agent and no Python.

## Running it

The program has one host, `web1` at `203.0.113.10`, serving `app.example.com`. To run it
against a machine of your own:

[= steps =]
1. Copy `examples/ubuntu-vps` somewhere of your own, and work in that directory.
2. In `inventory.fettle`, change the `host` line's address and the host's `domain` (a DNS name
   whose A record points at the machine: Let's Encrypt issues the certificate for it).
3. On Debian, set `connect all`'s `user` to `debian`, the login user of its cloud images.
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

6. Check the program, record the server's host key, see the plan, and apply it:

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

fettle logs in as `ubuntu`, the user of Ubuntu's cloud images (Debian's have `debian`), which may
run sudo without a password; that is all it needs.

## The files

[= filetree =]
ubuntu-vps/
├── inventory.fettle          the machines, their variables and their roles
├── kinds/
│   ├── ufw.fettle            kinds of this project: ufwAllow, ufwStatus
│   └── postgres.fettle       pgRole, pgDatabase
├── roles/
│   ├── base.fettle           baseSystem: name, clock, swap, packages, upgrades
│   ├── admin.fettle          operator, sshHardening
│   ├── firewall.fettle       firewall: ufw and fail2ban
│   ├── postgres.fettle       postgresServer, database
│   ├── app.fettle            appServer: the Python app under systemd
│   ├── web.fettle            nginxSite: nginx and Let's Encrypt
│   └── *.tmpl                seven templates of config files
├── files/
│   ├── hello.py              the app
│   └── admin.pub             the operator's public SSH key
└── secrets.vault             the database password, encrypted
[= /filetree =]

A directory is a module: every file in `roles/` begins `module roles`, every file in `kinds/`
`module kinds`, and a file uses another module's names by importing them. Ansible's playbook,
roles, `group_vars` and custom modules all have a place here, and all of them are one typed
language that `fettle check` checks as a whole.

### inventory.fettle

The inventory is Ansible's inventory, `group_vars` and site playbook in one file. `data VpsVars`
gives the variables every host has their types and defaults, so a host that misses one, or gives a
string where a size belongs, fails `fettle check`. `connect all` says how fettle reaches every
host, and `become = Sudo` is Ansible's `become: true`. The `apply` block at the end is the
playbook: every host of the group `vps` gets these roles, in this order, with its own variables
(`h.vars`). `h.login` is the account fettle logs in as, which `sshHardening` must keep allowed.

The operator's key is read from `files/admin.pub` by `local`, when the program is checked, so the
key file is part of the program and a missing one fails `fettle check`. The database password is
read from the vault once, as a `secret`: fettle never prints a secret, and the language will not
compare one or put it in a string by accident, so it cannot leak into a plan, a log or a file's
diff.

<!-- file: inventory.fettle -->
```fettle
/* The inventory: which machines there are, what is particular to each, and
   which roles they get. It plays the part of Ansible's inventory, group_vars
   and site playbook at once. To use the example on your own VPS, change the
   `host` line and its `domain`, the `connect` user if your image's is not
   `ubuntu`, put your public SSH key in files/admin.pub, and make your own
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
   `become: true`). That user is `ubuntu` on Ubuntu and `debian` on Debian.
   fettle needs nothing on the machine but sshd and a POSIX shell.
   */
connect all
  user = "ubuntu"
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
  firewall(["OpenSSH", "80/tcp", "443/tcp"])
  postgresServer(h.vars.backupDays, [helloDb])
  database(helloDb, dbPassword)
  appServer(hello, h.vars.appWorkers, dbPassword)
  nginxSite(Site(h.vars.domain, hello.port, h.vars.acmeEmail))
```

### kinds/ufw.fettle

fettle's built-in kinds (`file`, `package`, `service`, `user`, `cron`, `sysctl`, `hostname`,
`timezone` and the rest) cover most of a server. For what they do not, a program declares a `kind`
of its own: what an Ansible user writes a module in Python for, in four lines. `probe` is a
command that reads the machine; `ok` judges what it printed; `apply` is the command that puts
things right; `show` is what the plan prints. Every probe of a host runs in one SSH round trip
when fettle plans. `apply` runs only where `ok` is false, and fettle probes again afterwards and
fails the resource if `ok` still does not hold, so a kind cannot be run without asking first and
cannot claim a change that did not happen.

Each command is written `cmd"…"`, as it would be typed at a prompt: the text splits into words at
spaces, each interpolation, `$name` or `${…}`, is one word whatever it holds, and no shell runs,
so nothing in a value can be read as shell syntax.

The firewall is two kinds. `ufwAllow "443/tcp"` is one rule; `ufwStatus "active"` is the firewall
switched on. A `match` on a string with a last arm that `fail`s stops the plan with that message
for a title the kind does not know, before anything has run.

`ufwStatus` probes with `cmd"ufw status"` and reads the state's word from its `Status:` line in
fettle, with the function `ufwState`, rather than piping `ufw` through `sed`: a pipe exits with
its last program's status, so on a host without ufw it would report an empty state, where `ufw`
run directly fails as a missing program. That failure is what lets a fresh host converge in one
run. While the `package "ufw"` declared before them is still to be installed, the plan shows each
ufw resource as `(ufw is not installed yet)` and probes it again once the package is in. It also
declares an action, `reload`. An action is a command a kind offers that runs
only when a trigger fires it, as a service's `reload` does: the firewall role fires it when ufw's
default policy changes.

<!-- file: kinds/ufw.fettle -->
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
   `import kinds.{ufwAllow}`.

   This file holds ufw's, Ubuntu's firewall front end: a rule that lets
   traffic in, and the firewall switched on.
   */
module kinds

/* One `ufw allow` rule, titled by ufw's own words for it: an application
   profile (`OpenSSH`) or a port and protocol (`443/tcp`). `ufw show added`
   lists the rules as the commands that added them, whether or not the
   firewall is on yet, so the rule is in place when one of those lines is
   exactly `ufw allow <rule>`.
   */
kind ufwAllow(rule: string)
  probe = cmd"ufw show added"
  ok = probe.stdout.split("\n").contains("ufw allow $rule")
  apply = cmd"ufw allow $rule"
  show = "allow $rule"

/* The firewall's state, `active` or `inactive`, as `ufw status` reports it
   on its `Status:` line.
   */
ufwState(report: string) -> string = report.split("\n")
  .filter(l -> l.startsWith("Status: "))
  .mkString("")
  .replace("Status: ", "")

/* The firewall switched on or off, the plan showing its state as found and
   as wanted. The probe runs `ufw` itself, with no pipe, so on a host without
   ufw yet it fails as a missing program: the plan then waits for the
   `package "ufw"` before it, probing again once that is installed. `--force`
   answers ufw's "may disrupt existing ssh connections" question, which
   fettle has no terminal to answer; the role makes sure the SSH rule is in
   place first. Any other title stops the plan with the message, before
   anything runs. `reload` is an action: it runs only when a trigger fires
   it, as a service's `reload` does.
   */
kind ufwStatus(state: string)
  probe = cmd"ufw status"
  ok = ufwState(probe.stdout) == state
  apply = match state
    "active" -> cmd"ufw --force enable"
    "inactive" -> cmd"ufw disable"
    other -> fail "ufw's status is `active` or `inactive`, not `$other`"
  action reload = cmd"ufw reload"
  show = "${ufwState(probe.stdout)} -> $state"
```

### kinds/postgres.fettle

A PostgreSQL role and database. The password parameter is a `secret`, and fettle lets a secret
into a command only on its standard input: here psql reads the `CREATE ROLE` statement there, so
the password is never on a command line (where `ps` would show it), in the plan or in a log.
`secret.concat` builds a secret from text and secrets; the result is still a secret.

The SQL is written in `"""…"""` text, which holds quotes as they are and may run over lines: the
closing quotes set a margin, which is taken off every line. A `$` that is text is written `$$` in
every string, so PostgreSQL's dollar quote `$p$` appears as `$$p$$`. The probe sees whether a role exists,
not its password, so setting the password of a role that is already there is the action
`setPassword`, which runs only when a trigger fires it.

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

The machine itself. A `role` is Ansible's role: a function from its parameters to resources.
Resources are written as they are in Ansible's YAML, a kind, a title and its fields, but each
field has a type the checker knows (`mode = 0o440`, `swap: size`, `bantime: duration`).

Three things to notice. `assert` stops the run on anything but Ubuntu and Debian, using a fact
fettle gathers when it connects: `host.distro is Ubuntu(_)` holds for any Ubuntu release, and the
message after `else` is what the run reports otherwise. `command "swapfile"` uses `creates`, so it runs only while
`/swapfile` is missing, as Ansible's `creates:` does, and `command "swapon"` runs only when
`swapfile` has just run (`on swapfile -> run`), as an Ansible handler would. And the name, the
time zone and the kernel settings are built-in kinds, one line or two each: `sysctl` sets a
setting in the running kernel and in a file of `/etc/sysctl.d` for the next boot, as Ansible's
`sysctl` module does. The APT settings at the end are `"""…"""` strings, which hold their quotes
without a backslash.

The line of `/etc/hosts` is added beside the image's own `127.0.1.1` line, not put in its place.
Where a provider sets cloud-init's `manage_etc_hosts: localhost`, cloud-init looks at each boot
for a line with the provider's name for the machine and adds it when it is missing, so a line that
replaced it would leave something to change after every reboot. With both there, cloud-init leaves
the file alone.

<!-- file: roles/base.fettle -->
```fettle
/* The machine itself: its name, clock, swap, base packages and unattended
   security upgrades. Every file in `roles/` is in the module `roles`, which
   the inventory imports from.
   */
module roles

/* cron runs the nightly database backup and logrotate turns over the app's
   logs. Ubuntu's image has both; Debian's cloud images may lack either.
   */
val basePackages = [
  "ca-certificates",
  "cron",
  "curl",
  "git",
  "htop",
  "logrotate",
  "rsync",
  "unzip",
  "vim",
]

// The kernel settings, applied now and at every boot: swap only under real
// memory pressure, and keep the file system's caches a little longer.
val kernelSettings = { "vm.swappiness": "10", "vm.vfs_cache_pressure": "50" }

role baseSystem(name: string, timezone: string, swap: size)
  /* The paths and package names below are those of Ubuntu and Debian.
     `host.distro` is a fact gathered when fettle connects; on any other
     system the run stops here with this message, before anything changes.
     */
  val supported = host.distro is Ubuntu(_) || host.distro is Debian(_)
  assert supported else "written for Ubuntu and Debian, not ${host.distro}"

  /* The host name. On a cloud image cloud-init sets it back from the
     provider's metadata at every boot unless told to keep it.
     */
  file "/etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg"
    content = "preserve_hostname: true\n"

  /* The name resolves locally first, so `sudo` never waits on DNS for it.
     The line stands beside the image's own 127.0.1.1 line, which holds the
     provider's name for the machine: some providers have cloud-init put
     theirs back at every boot, so a line that replaced it would be changed
     again after each reboot. The tab is how cloud-init writes the file.
     */
  lineInFile "/etc/hosts"
    line = "127.0.1.1\t$name"

  /* The running name and /etc/hostname, set by `hostnamectl`. /etc/hosts is
     the `lineInFile` above, as fettle's `hostname` leaves it alone.
     */
  hostname name

  /* /etc/localtime, set by `timedatectl set-timezone`, and Debian's
     /etc/timezone with it.
     */
  timezone timezone

  /* Packages next to each other install in one apt transaction, and the
     index is refreshed at most once a run.
     */
  for p in basePackages
    package p

  /* A swap file, so a burst of memory use slows the machine down rather than
     killing a process. `creates` makes the command idempotent: it runs only
     while /swapfile does not exist.
     */
  val swapfile = command "swapfile"
    run = sh"fallocate -l ${swap.toString()} /swapfile && chmod 600 /swapfile"
    creates = "/swapfile"

  /* `on swapfile -> run` is this command's guard: it runs only in a run that
     made the file, to format it as swap and switch it on.
     */
  command "swapon"
    run = sh"mkswap /swapfile && swapon /swapfile"
    on swapfile -> run

  lineInFile "/etc/fstab"
    line = "/swapfile none swap sw 0 0"

  /* Each setting in the running kernel and in a file of /etc/sysctl.d for
     the next boot, as Ansible's sysctl module does.
     */
  for (key, value) in kernelSettings
    sysctl key
      value = value

  /* Security updates installed every day, unattended. Which updates count is
     the distribution's own `50unattended-upgrades`: the security updates,
     and on Debian those of its point releases too. The files below add a
     nightly reboot when an update needs one (a new kernel), at a quiet hour.
     */
  package "unattended-upgrades"

  file "/etc/apt/apt.conf.d/20auto-upgrades"
    content = lines(
      [
        """APT::Periodic::Update-Package-Lists "1";""",
        """APT::Periodic::Unattended-Upgrade "1";""",
        """APT::Periodic::AutocleanInterval "7";""",
      ],
    )

  file "/etc/apt/apt.conf.d/52fettle-unattended"
    content = lines(
      [
        """Unattended-Upgrade::Remove-Unused-Dependencies "true";""",
        """Unattended-Upgrade::Automatic-Reboot "true";""",
        """Unattended-Upgrade::Automatic-Reboot-Time "04:30";""",
      ],
    )

  service "unattended-upgrades"
    running = true
    enabled = true
```

### roles/admin.fettle

Who may log in. Two safety nets matter here, and both are fields of a `file`: `validate` runs a
checker on the new content before it replaces the old file (`staged` is the staged copy's path), so
a broken sudoers file or sshd configuration is refused rather than installed. And the trigger `on
conf -> reload` is Ansible's handler: sshd reloads once, after its file, only if the file changed.

<!-- file: roles/admin.fettle -->
```fettle
/* Who may log in, and how: the operator's own account with sudo, and an sshd
   that accepts keys only.
   */
module roles

/* The person who runs the machine: an account of their own, their SSH keys,
   and sudo.
   */
role operator(name: string, keys: [string])
  /* `authorizedKeys` is exclusive: the account's authorized_keys holds these
     keys and no others, so a key taken out of the inventory is taken off the
     machine on the next apply.
     */
  user name
    shell = "/bin/bash"
    groups = ["sudo", "adm"]
    authorizedKeys = keys

  /* A sudoers file with a mistake in it can lock everyone out of sudo.
     `validate` runs `visudo` on the staged copy (`staged`) and the file is
     moved into place only if it passes.
     */
  file "/etc/sudoers.d/90-$name"
    content = "$name ALL=(ALL) NOPASSWD: ALL\n"
    mode = 0o440
    validate = cmd"visudo -cf $staged"

/* sshd accepts keys only, never a password and never root, and only from the
   `allowed` accounts. sshd_config, on Ubuntu and Debian, reads the `.conf`
   files in `sshd_config.d` before its own lines and keeps the first value it
   sees for each setting, so a file named `00-…` wins over the cloud image's
   `50-` and `60-` files.
   */
role sshHardening(allowed: [string])
  /* `sshd -t` checks the staged file before it replaces the old one: an sshd
     that cannot read its configuration would refuse the next login, fettle's
     own included.
     */
  val conf = file "/etc/ssh/sshd_config.d/00-hardening.conf"
    content = render("sshd-hardening.conf.tmpl", allowed = allowed.unique())
    mode = 0o644
    validate = cmd"sshd -t -f $staged"

  /* A reload, not a restart: sshd rereads its configuration and the open
     sessions, fettle's among them, stay up. `enabled` is left alone because
     Ubuntu starts sshd from `ssh.socket`; Debian's image enables the service.
     */
  service "ssh"
    running = true
    on conf -> reload
```

`render` fills a template with typed arguments. A template begins with `@params`, which `fettle
check` checks every call against. `$name` interpolates a name and `${…}` any expression of the
language; `$$` writes a `$`, so nginx's `$host` is written `$$host`; and `@/* … */` is a comment
that writes nothing:

<!-- file: roles/sshd-hardening.conf.tmpl -->
```fettle-template
@params(allowed: [string])
@/* sshd's drop-in: keys only, no root, only the `allowed` accounts. */
# Managed by fettle (roles/admin.fettle).
# Changes here are undone on the next apply.
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AuthenticationMethods publickey
LoginGraceTime 30
X11Forwarding no
AllowUsers ${allowed.mkString(" ")}
```

### roles/firewall.fettle

The order matters here: ufw is switched on only after the rule that lets SSH in is in place, or
the session fettle is working through would be cut. Resources run in the order they are written,
and the plan below shows them in that order. `on policy -> reload` fires the `reload` action of
the project's own `ufwStatus` kind exactly as it would fire a service's.

The policy's line is `"""…"""` text, which holds quotes as they are, and it ends in one: in a run
of four or more quotes that closes the text, the last three close it and the ones before are
text, so `"""DEFAULT_INPUT_POLICY="DROP""""` is `DEFAULT_INPUT_POLICY="DROP"`.

<!-- file: roles/firewall.fettle -->
```fettle
/* The firewall and the guard on SSH: ufw lets in only what `allowed` names,
   and fail2ban bans an address that keeps failing to log in.
   */
module roles

import kinds.{ufwAllow, ufwStatus}

/* `allowed` holds ufw's own rule words: an application profile such as
   `OpenSSH`, or a port and protocol such as `443/tcp`. The rules and the
   switch are the project's own kinds `ufwAllow` and `ufwStatus`
   (kinds/ufw.fettle).
   */
role firewall(
  allowed: [string],
  bantime: duration = 1h,
  maxRetry: int = 5,
)
  package "ufw"

  /* Drop what no rule allows: what `ufw default deny incoming` writes, kept
     as a line of ufw's own file.
     */
  val policy = lineInFile "/etc/default/ufw"
    line = """DEFAULT_INPUT_POLICY="DROP""""
    replaces = "DEFAULT_INPUT_POLICY=.*"

  /* The rules are added before the firewall is switched on: enabling ufw
     first, with its policy of dropping everything, would cut off the SSH
     session fettle is working through. Resources run in the order they are
     written, so the order here is the order on the machine.
     */
  for rule in allowed
    ufwAllow rule

  /* A changed policy is put into effect by `ufw reload`, an action of the
     `ufwStatus` kind that runs only when a trigger fires it.
     */
  ufwStatus "active"
    on policy -> reload

  service "ufw"
    running = true
    enabled = true

  // fail2ban reads sshd's failures from the systemd journal, which needs
  // python3-systemd.
  package "fail2ban"
  package "python3-systemd"

  val jail = file "/etc/fail2ban/jail.d/sshd.local"
    content = render("sshd.jail.tmpl", bantime = bantime, maxRetry = maxRetry)

  service "fail2ban"
    running = true
    enabled = true
    on jail -> reload
```

The jail's template. A `duration` such as `1h` is written as `1h`, the form fail2ban reads:

<!-- file: roles/sshd.jail.tmpl -->
```fettle-template
@params(bantime: duration, maxRetry: int)
@/* fail2ban's sshd jail, reading the systemd journal. */
# Managed by fettle (roles/firewall.fettle).
[sshd]
enabled = true
backend = systemd
port = ssh
maxretry = $maxRetry
findtime = 10m
bantime = $bantime
ignoreip = 127.0.0.1/8 ::1
```

### roles/postgres.fettle

The server, the nightly backup, and the app's database. `as "postgres"` runs the resources in its
block as that account, as Ansible's `become_user` does. `owner.name` reads a field of the role
resource, which also orders the database after the role it names.

<!-- file: roles/postgres.fettle -->
```fettle
/* PostgreSQL: the server, the app's database and its owner, and a nightly
   backup.
   */
module roles

import kinds.{pgDatabase, pgRole}

data Database(name: string, owner: string)

/* The distribution's PostgreSQL, which listens on localhost only as
   installed, with every database in `backups` dumped each night and dumps
   older than `keepDays` deleted.
   */
role postgresServer(keepDays: int, backups: [Database])
  package "postgresql"

  service "postgresql"
    running = true
    enabled = true

  val dumps = directory "/var/backups/postgresql"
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

The backup script's template shows `@for`, and a template comment that explains the template to
its reader and writes nothing into the script:

<!-- file: roles/pg-backup.sh.tmpl -->
```fettle-template
@params(dir: path, databases: [string], keepDays: int)
@/* One dump a database, then the dumps older than `keepDays` deleted. */
#!/bin/sh
# Managed by fettle (roles/postgres.fettle).
# Runs as postgres from cron each night.
set -eu
stamp=$$(date +%Y-%m-%d)
@/* A template comment: it writes nothing into the script. `@for` writes the
    line below once for each database. `$$stamp` writes the shell's `$stamp`
    (a `$` that is text is doubled) and `$db` is the template's. The custom
    format is the one pg_restore can restore a single table from.
    */
@for db in databases
pg_dump --format=custom --file="$dir/$db-$$stamp.dump" $db
@end
find $dir -name '*.dump' -mtime +$keepDays -delete
```

### roles/app.fettle

The app, run the way a production Python app usually is: gunicorn under systemd, an account of its
own, the code owned by root, the settings readable only by root and the app. `local("files/hello.py")`
reads the file from the project when the program is checked, so the code is part of the program
and a changed `hello.py` shows in the plan as a diff.

The `env` file holds the database password, so its content is a secret: the plan shows `(secret)`
in place of a diff. The service restarts once at the end of a run, whichever of its four files
changed. A new password in the vault reaches PostgreSQL in the same run that writes it into
`env`: the role declares the `database` role's `pgRole` again, which merges with it as identical
declarations do, to give it the trigger `on env -> setPassword`.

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

role appServer(app: App, workers: int, dbPassword: secret)
  package "python3-psycopg2"
  package "gunicorn"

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

Its three templates. A template takes a whole record (`app: App`) and reads its fields:

<!-- file: roles/gunicorn.conf.py.tmpl -->
```fettle-template
@params(app: App, workers: int, logs: path)
@/* gunicorn's settings, read by the unit's ExecStart. */
# Managed by fettle (roles/app.fettle).
bind = "127.0.0.1:${app.port}"
workers = $workers
# The app is loaded once, before the workers fork, so its tables are created
# by one process rather than raced for by every worker.
preload_app = True
accesslog = "$logs/access.log"
errorlog = "$logs/error.log"
forwarded_allow_ips = "127.0.0.1"
```

<!-- file: roles/app.service.tmpl -->
```fettle-template
@params(app: App, home: path, env: path, conf: path)
@/* The app's systemd unit, sandboxed. */
# Managed by fettle (roles/app.fettle).
[Unit]
Description=${app.name} (gunicorn)
After=network.target postgresql.service
Wants=postgresql.service

[Service]
User=${app.name}
Group=${app.name}
WorkingDirectory=$home
EnvironmentFile=$env
ExecStart=/usr/bin/gunicorn --config $conf ${app.name}:app
ExecReload=/bin/kill -HUP $$MAINPID
Restart=on-failure
RestartSec=2
@/* systemd's sandbox: the app cannot gain privileges, gets a /tmp of its own,
    sees /usr, /boot and /etc read-only and /home not at all, and may write
    only to its log directory.
    */
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/log/${app.name}

[Install]
WantedBy=multi-user.target
```

<!-- file: roles/app.logrotate.tmpl -->
```fettle-template
@params(logs: path, user: string, service: string)
@/* Daily rotation; USR1 makes gunicorn reopen its logs. */
# Managed by fettle (roles/app.fettle).
$logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 $user adm
    sharedscripts
    @/* gunicorn reopens its log files on USR1; sent to the main process
        only, it reaches every worker. `--kill-who` is the option's name in
        every systemd; from 252 it is also called `--kill-whom`.
        */
    postrotate
        systemctl kill --kill-who=main --signal=USR1 $service.service \
            >/dev/null 2>&1 || true
    endscript
}
```

### files/hello.py

The app itself, plain Python: a greeting with a visit counter kept in PostgreSQL, and `/health`,
which asks the database for its version.

<!-- file: files/hello.py -->
```python
"""hello: a small WSGI app that counts its visits in PostgreSQL.

GET /        a greeting and the number of visits so far (each visit is a row)
GET /health  the database's answer to `SELECT version()`, as JSON
"""

import json
import os
import socket

import psycopg2

DATABASE_URL = os.environ["DATABASE_URL"]
GREETING = os.environ.get("HELLO_GREETING", "Hello")


def connect():
    return psycopg2.connect(DATABASE_URL)


with connect() as conn, conn.cursor() as cur:
    cur.execute(
        "CREATE TABLE IF NOT EXISTS visits ("
        " id bigserial PRIMARY KEY,"
        " at timestamptz NOT NULL DEFAULT now())"
    )


def respond(start_response, status, content_type, body):
    data = body.encode("utf-8")
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(data))),
    ]
    start_response(status, headers)
    return [data]


TEXT = "text/plain; charset=utf-8"


def app(environ, start_response):
    route = environ.get("PATH_INFO", "/")
    if route == "/":
        with connect() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO visits DEFAULT VALUES")
            cur.execute("SELECT count(*) FROM visits")
            (count,) = cur.fetchone()
        host = socket.gethostname()
        text = f"{GREETING} from {host}: {count} visits so far.\n"
        return respond(start_response, "200 OK", TEXT, text)
    if route == "/health":
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT version()")
            (version,) = cur.fetchone()
        body = json.dumps({"database": "ok", "version": version}) + "\n"
        return respond(start_response, "200 OK", "application/json", body)
    return respond(start_response, "404 Not Found", TEXT, "not found\n")
```

### roles/web.fettle

nginx and the certificate. The first certificate has to exist before the HTTPS site that names it
can be written, so `certbot certonly --webroot` runs while nginx still serves its stock site, and
the site is written `after cert`. The stock site's link is removed (`present = false`); removals
run after everything else, so it is still there to answer the first challenge. It is removed
`after enabled`, so when the new site fails its `validate`, or anything before it fails, the stock
site stays too, and nginx still has a site to serve after a reboot.

Two language features show here. `acmeEmail` is optional (`string?`), and the `match` takes it
apart: `none`, or `Some(email)` with `email` a plain `string`. And the certbot command is a
`cmd"""…"""`, a command written over lines: its line ends are spaces between words, and a list
interpolated into it, `$contact`, is spliced in as separate words, so the one command serves
both cases.

The HTTPS site also differs by release: nginx 1.25.1 moved HTTP/2 from a word of `listen` to a
line of its own; Ubuntu 24.04 ships 1.24 and Debian 12 ships 1.22. The release is a fact (`host.distro`), so the
program picks the form the machine's nginx reads. `version(…)` compares two releases as dpkg
compares package versions, so a release published after this was written is placed by its number
and not missing from a list. Debian's release is a whole number, compared as one.

<!-- file: roles/web.fettle -->
```fettle
/* The front door: nginx serving the app over HTTPS, with a Let's Encrypt
   certificate from certbot that renews itself, and plain HTTP redirected to
   HTTPS.
   */
module roles

/* A public name proxied to the app on `upstreamPort`. `webroot` is the
   directory nginx serves Let's Encrypt's challenge files from.
   */
data Site(
  domain: string,
  upstreamPort: int,
  acmeEmail: string? = none,
  webroot: path = "/var/www/html",
)

role nginxSite(site: Site)
  package "nginx"
  package "certbot"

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
     while nginx still serves its stock site, whose root is `webroot` for
     every name on port 80. `creates` makes it run once; renewals are
     certbot's own (below). `contact`, a list, is spliced into the command as
     separate words.
     */
  val cert = command "certbot-${site.domain}"
    run = cmd"""
      certbot certonly --webroot -w ${site.webroot} -d ${site.domain}
        --non-interactive --agree-tos $contact
      """
    creates = certificate

  /* certbot.timer runs `certbot renew` twice a day; each certificate it
     renews runs this hook, and nginx picks the new one up.
     */
  file "/etc/letsencrypt/renewal-hooks/deploy/reload-nginx"
    content = "#!/bin/sh\nsystemctl reload nginx\n"
    mode = 0o755
    after cert

  service "certbot.timer"
    running = true
    enabled = true

  /* nginx 1.25.1 moved HTTP/2 from a word of `listen` to a line of its own,
     `http2 on`, and warns about the old form. Which nginx a release ships is
     known from the release, a fact fettle gathered on connecting: Ubuntu
     before 24.10 and Debian before 13 ship nginx 1.24 or older. `version`
     compares releases as dpkg compares versions, so 24.04 comes before 24.10.
     */
  val oldNginx = match host.distro
    Ubuntu(release) -> version(release) < version("24.10")
    Debian(release) -> release < 13
    _ -> false

  /* The site, written once the certificate is there (`after cert`). It keeps
     serving `webroot` for the challenges of each renewal. `validate` has
     nginx test the staged copy, inside a minimal configuration of its own,
     before it replaces the site in place: a mistake in the template stops
     the run here and the old site stays.
     */
  val conf = file "/etc/nginx/sites-available/${site.domain}"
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

  val enabled = symlink "/etc/nginx/sites-enabled/${site.domain}"
    target = conf.path

  /* The stock site goes: removals run after everything else, so it serves the
     first challenge before it is taken away. `after enabled` keeps it when
     the new site could not be put in place, so nginx always has a site.
     */
  val stock = symlink "/etc/nginx/sites-enabled/default"
    present = false
    after enabled

  // One reload for all three changes, after the last of them.
  service "nginx"
    running = true
    enabled = true
    on conf, enabled, stock -> reload
```

The site's template, with `@if` choosing the HTTP/2 form:

<!-- file: roles/nginx-site.conf.tmpl -->
```fettle-template-nginx
@params(site: Site, certificate: string, http2Line: bool)
@/* Port 80 for challenges and redirects, 443 proxied to the app. */
# Managed by fettle (roles/web.fettle).
upstream app {
    server 127.0.0.1:${site.upstreamPort};
}

# Port 80 answers Let's Encrypt's challenges and sends everything else to HTTPS.
server {
    listen 80;
    listen [::]:80;
    server_name ${site.domain};

    location /.well-known/acme-challenge/ {
        root ${site.webroot};
    }

    location / {
        return 301 https://$$host$$request_uri;
    }
}

server {
@if http2Line
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
@else
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
@end
    server_name ${site.domain};

    ssl_certificate $certificate;
    ssl_certificate_key /etc/letsencrypt/live/${site.domain}/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 1d;

    @/* Browsers that have seen this header use HTTPS for the name for a
        year, never asking over HTTP.
        */
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options nosniff always;

    access_log /var/log/nginx/${site.domain}.access.log;
    error_log /var/log/nginx/${site.domain}.error.log;

    @/* gunicorn trusts these headers from 127.0.0.1 (`forwarded_allow_ips`),
        so the app sees the client's address and scheme.
        */
    location / {
        proxy_pass http://app;
        proxy_set_header Host $$host;
        proxy_set_header X-Real-IP $$remote_addr;
        proxy_set_header X-Forwarded-For $$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $$scheme;
    }
}
```

## Applying it to a real machine

[= warning =]
The program allows only SSH keys for the accounts it names, and turns the firewall on. Keep your
session open, or the provider's console at hand, until you have logged in again as `deploy`.
[= /warning =]

This is the real output of running the program against a freshly installed Ubuntu 24.04 VPS, with
only its name and address replaced by the example's. Lines longer than 80 columns are shown
wrapped at column 80, as an 80-column terminal shows them.

### The first plan

`fettle plan` reads the machine (every probe of every resource, in one SSH round trip) and prints
what applying would do, changing nothing. `+` is a resource to create, `~` one to change, with a
diff where it is a file's lines, and `>` an action a trigger will run: Ansible's handlers, shown
before they happen.

```
web1 (ubuntu 24.04, amd64)
  + file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg  1 line
  ~ lineInFile /etc/hosts "127.0.1.1\tweb1"         1 line added
      @@ -11,0 +12 @@
      +127.0.1.1	web1
  ~ hostname web1                                   app -> web1
  …

Plan: 1 host; 30 to create, 16 to change, 0 to remove, 8 actions.
```

[= collapse "The whole plan" =]
```
web1 (ubuntu 24.04, amd64)
  + file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg  1 line
  ~ lineInFile /etc/hosts "127.0.1.1\tweb1"         1 line added
      @@ -11,0 +12 @@
      +127.0.1.1	web1
  ~ hostname web1                                   app -> web1
  ~ timezone America/Montreal                       Etc/UTC -> America/Montreal
  + package unzip                                   install 6.0-28ubuntu4.1
  > command swapfile                                /swapfile does not exist
  > command swapon                                  run (command swapfile)
  ~ lineInFile /etc/fstab "/swapfile none swap sw 0 0"  1 line added
      @@ -3,0 +4 @@
      +/swapfile none swap sw 0 0
  + sysctl vm.swappiness                            60 -> 10
  + sysctl vm.vfs_cache_pressure                    100 -> 50
  ~ file /etc/apt/apt.conf.d/20auto-upgrades
      @@ -2,0 +3 @@
      +APT::Periodic::AutocleanInterval "7";
  + file /etc/apt/apt.conf.d/52fettle-unattended    3 lines
  + user deploy                                     groups sudo, adm, shell /bin
/bash, 1 key
  + file /etc/sudoers.d/90-deploy                   1 line
  + file /etc/ssh/sshd_config.d/00-hardening.conf   10 lines
  > service ssh                                     reload (file /etc/ssh/sshd_c
onfig.d/00-hardening.conf)
  ~ ufwAllow OpenSSH                                allow OpenSSH
  ~ ufwAllow 80/tcp                                 allow 80/tcp
  ~ ufwAllow 443/tcp                                allow 443/tcp
  ~ ufwStatus active                                inactive -> active
  + package fail2ban                                install 1.0.2-3ubuntu0.1
  + file /etc/fail2ban/jail.d/sshd.local            9 lines (its directory /etc/
fail2ban/jail.d is to be made by `package fail2ban`)
  ~ service fail2ban                                start, enable (not installed
 yet)
  > service fail2ban                                reload (file /etc/fail2ban/j
ail.d/sshd.local)
  + package postgresql                              install 16+257build1.1
  ~ service postgresql                              start, enable (not installed
 yet)
  + directory /var/backups/postgresql               mode 0700, owner postgres:po
stgres
  + file /usr/local/bin/pg-backup                   7 lines
  + cron pg-backup                                  15 3 * * * as postgres (no u
ser `postgres` yet)
  ~ pgRole hello                                    (cannot run as `postgres` ye
t)
  ~ pgDatabase hello                                (cannot run as `postgres` ye
t)
  + package python3-psycopg2                        install 2.9.9-1build1
  + package gunicorn                                install 20.1.0-6ubuntu0.1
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
  + package nginx                                   install 1.24.0-2ubuntu7.15
  + package certbot                                 install 2.9.0-1
  > command certbot-app.example.com                 /etc/letsencrypt/live/app.ex
ample.com/fullchain.pem does not exist
  + file /etc/letsencrypt/renewal-hooks/deploy/reload-nginx  2 lines (its direct
ory /etc/letsencrypt/renewal-hooks/deploy is to be made by `package unzip` … `co
mmand certbot-app.example.com` (10 earlier resources))
  ~ service certbot.timer                           start, enable (not installed
 yet)
  + file /etc/nginx/sites-available/app.example.com  46 lines (its directory /et
c/nginx/sites-available is to be made by `package nginx`)
  + symlink /etc/nginx/sites-enabled/app.example.com  -> /etc/nginx/sites-availa
ble/app.example.com (its directory /etc/nginx/sites-enabled is to be made by `pa
ckage nginx`)
  ~ service nginx                                   start, enable (not installed
 yet)
  > service nginx                                   reload (file /etc/nginx/site
s-available/app.example.com, symlink /etc/nginx/sites-enabled/app.example.com)

Plan: 1 host; 30 to create, 16 to change, 0 to remove, 8 actions.
```
[= /collapse =]

`sysctl` shows the value it found and the one it will set, and `timezone` the zone. The project's
own kinds plan like the built-in ones: `ufwStatus` shows that the firewall is off. The env file's
content is `(secret)`, never a diff, and its change fires `pgRole`'s own action `setPassword`. A file whose directory is not on
the machine yet, such as `/etc/nginx/sites-available`, is left to the resources before it that may
make that directory: packages and commands, whose commands fettle cannot see into. The plan names
the likely one, the package named after a component of the directory's path (`package nginx`);
`/etc/letsencrypt` is named after no package, so its line names the first and the last of the
ten with their count. A project's own kind counts only when it names the directories it makes
with `makes`, and none of this project's kinds makes one. Just before making the file, apply
checks the directory is there, whichever of them made it. The
stock nginx site is not in the plan because nginx is not installed yet: fettle probes again as it
goes, so the link nginx's package makes is removed in the same run (below).

### Applying it

`fettle apply` prints the same plan, asks before going on (`--yes` answers), and reports each
resource as it is done. 50 changes in 74 seconds, most of it apt. The last count, `[55/55]`, is the
plan's 54 lines and one more, the link of the stock nginx site. The restart of `hello` is counted
and has no line of its own below: the service first started in this run, with its files in place,
so it was not restarted.

```
web1  changed file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg
web1  changed lineInFile /etc/hosts "127.0.1.1\tweb1"
web1  changed hostname web1
web1  changed timezone America/Montreal
web1  changed package unzip
  …
web1  [55/55]  changed 50
web1: done in 74 s. 50 changed, 0 failed, 0 unreachable.
```

[= collapse "The whole apply" =]
```
web1  changed file /etc/cloud/cloud.cfg.d/99-fettle-hostname.cfg
web1  changed lineInFile /etc/hosts "127.0.1.1\tweb1"
web1  changed hostname web1
web1  changed timezone America/Montreal
web1  changed package unzip
web1  changed command swapfile
web1  changed command swapon: run
web1  changed lineInFile /etc/fstab "/swapfile none swap sw 0 0"
web1  changed sysctl vm.swappiness
web1  changed sysctl vm.vfs_cache_pressure
web1  changed file /etc/apt/apt.conf.d/20auto-upgrades
web1  changed file /etc/apt/apt.conf.d/52fettle-unattended
web1  changed user deploy
web1  changed file /etc/sudoers.d/90-deploy
web1  changed file /etc/ssh/sshd_config.d/00-hardening.conf
web1  changed service ssh: reload
web1  changed ufwAllow OpenSSH
web1  changed ufwAllow 80/tcp
web1  changed ufwAllow 443/tcp
web1  changed ufwStatus active
web1  changed package fail2ban
web1  changed file /etc/fail2ban/jail.d/sshd.local
web1  changed service fail2ban: reload
web1  changed package postgresql
web1  changed directory /var/backups/postgresql
web1  changed file /usr/local/bin/pg-backup
web1  changed cron pg-backup
web1  changed pgRole hello
web1  changed pgDatabase hello
web1  changed package python3-psycopg2
web1  changed package gunicorn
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
web1  changed command certbot-app.example.com
web1  changed file /etc/letsencrypt/renewal-hooks/deploy/reload-nginx
web1  changed file /etc/nginx/sites-available/app.example.com
web1  changed symlink /etc/nginx/sites-enabled/app.example.com
web1  changed symlink /etc/nginx/sites-enabled/default
web1  changed service nginx: reload
web1  [55/55]  changed 50
web1: done in 74 s. 50 changed, 0 failed, 0 unreachable.
```
[= /collapse =]

### The second plan

Run again, the program finds nothing to do: every resource, the project's own kinds included,
reads as in place.

```
web1 (ubuntu 24.04, amd64)
  no changes

Plan: 1 host; 0 to create, 0 to change, 0 to remove, 0 actions.
```

### What the machine does now

The site answers over HTTPS with its Let's Encrypt certificate, and plain HTTP is redirected:

```sh
$ curl -sI https://app.example.com/
HTTP/2 200
server: nginx/1.24.0 (Ubuntu)
strict-transport-security: max-age=31536000
x-content-type-options: nosniff

$ curl -sI http://app.example.com/
HTTP/1.1 301 Moved Permanently
Location: https://app.example.com/

$ curl -s https://app.example.com/
Hello from web1: 4 visits so far.

$ curl -s https://app.example.com/health
{"database": "ok", "version": "PostgreSQL 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1) 
on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0,
 64-bit"}

$ echo | openssl s_client -connect app.example.com:443 2>/dev/null \
    | openssl x509 -noout -issuer
issuer=C=US, O=Let's Encrypt, CN=YE1
```

`fettle run` runs one command on the inventory's hosts, as `ansible -m command` does; here the
firewall and the services:

```sh
$ fettle run web1 --become -- \
    sh -c 'ufw status verbose; for s in nginx postgresql hello fail2ban \
    certbot.timer; do echo "$s $(systemctl is-active $s)"; done'
web1  exited with status 0
  | Status: active
  | Logging: on (low)
  | Default: deny (incoming), allow (outgoing), disabled (routed)
  | New profiles: skip
  |
  | To                         Action      From
  | --                         ------      ----
  | 22/tcp (OpenSSH)           ALLOW IN    Anywhere
  | 80/tcp                     ALLOW IN    Anywhere
  | 443/tcp                    ALLOW IN    Anywhere
  | 22/tcp (OpenSSH (v6))      ALLOW IN    Anywhere (v6)
  | 80/tcp (v6)                ALLOW IN    Anywhere (v6)
  | 443/tcp (v6)               ALLOW IN    Anywhere (v6)
  |
  | nginx active
  | postgresql active
  | hello active
  | fail2ban active
  | certbot.timer active

Run: 1 host; 1 succeeded, 0 failed, 0 unreachable.
```

## Tested on

| Distribution | Machine | Result |
|---|---|---|
| Ubuntu 24.04.4 LTS | a new VPS, the run recorded above, with fettle at commit ffbc0a4 | 50 changed, none failed, in 74 s; no changes on a second plan, nor on one after a reboot |
| Ubuntu 22.04 | a new VPS, with a wrong line put in the nginx site for the first apply | 46 changed, 1 failed; with the line put right, 4 changed, none failed; no changes on a second plan, nor on one after a reboot |
| Ubuntu 26.04 | a VPS already set up by another version of this program | 6 changed, none failed; no changes on a second plan, nor on one after a reboot |
| Debian 12 | a new VPS | 58 changed, none failed, in 68 s; no changes on a second plan, nor on one after a reboot |
| Debian 13 | a new VPS | 58 changed, none failed, in 155 s; no changes on a second plan, nor on one after a reboot |

Written for Ubuntu 22.04 and later and Debian 12 and 13. The program names no release-specific
package. The one difference between releases it knows of, nginx's HTTP/2 line, it chooses from the
release fact, so a later release of either is placed by its number. fettle's own tests evaluate it
for Ubuntu 22.04, 24.04 and 26.04 and Debian 12 and 13, and check that nothing else differs
between Ubuntu and Debian.
