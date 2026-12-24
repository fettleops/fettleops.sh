# fettleops.sh

The documentation site for [fettle](https://github.com/fettleops/fettle), served at
[fettleops.sh](https://fettleops.sh). It is a [juicer](https://github.com/sysl-lang/juicer) site, built
and deployed to GitHub Pages by GitHub Actions.

The wordmark is set in [Iceberg](https://fonts.google.com/specimen/Iceberg) by Cyreal, used under the SIL Open Font License 1.1 (`docs/static/fonts/Iceberg-OFL.txt`).

CI also fails when a line of any page's code block is over 80 columns (`scripts/check-code-width.py`),
when an example page's quoted files differ from fettle's example (`examples/ubuntu-vps`,
`examples/rhel-vps`; `scripts/check-quoted-files.py`), and when the command line page's synopsis
differs from the forms `fettle --help` prints (fettle's `tests/golden/synopsis.txt`;
`scripts/check-synopsis.py`); run each with `python3` from the repository's root.

`docs/grammars/fettle.tmLanguage.json` and `fettle-template.tmLanguage.json` are copies of fettle's
own grammars (CI checks they match). `jinja-nginx` and `fettle-template-nginx` are this site's own,
for a template of an nginx configuration: each holds its own copy of the template rules and of a
small nginx grammar, as juicer does not yet resolve an `include` of another grammar.
`sh.tmLanguage.json` and `yaml.tmLanguage.json` are copied from juicer's docs; they come from
[better-shell-syntax](https://github.com/jeff-hykin/better-shell-syntax) and VS Code's YAML
grammar (converted from [textmate/yaml.tmbundle](https://github.com/textmate/yaml.tmbundle)), both
permissively licensed. `ini.tmLanguage.json` is VS Code's INI grammar (MIT, converted from
[textmate/ini.tmbundle](https://github.com/textmate/ini.tmbundle)). `jinja.tmLanguage.json` is this
site's own small grammar for the Jinja templates on the Ansible comparison page: it marks `{{ }}`,
`{% %}` and `{# #}` and leaves the surrounding text plain.
