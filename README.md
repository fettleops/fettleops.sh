# fettleops.sh

The documentation site for [fettle](https://github.com/fettleops/fettle), served at
[fettleops.sh](https://fettleops.sh). It is a [juicer](https://github.com/edadma/juicer) site, built
and deployed to GitHub Pages by GitHub Actions.

The wordmark is set in [Iceberg](https://fonts.google.com/specimen/Iceberg) by Cyreal, used under the SIL Open Font License 1.1 (`docs/static/fonts/Iceberg-OFL.txt`).

`docs/grammars/fettle*.tmLanguage.json` are copies of fettle's own grammars (CI checks they match).
`sh.tmLanguage.json` and `yaml.tmLanguage.json` are copied from juicer's docs; they come from
[better-shell-syntax](https://github.com/jeff-hykin/better-shell-syntax) and VS Code's YAML
grammar (converted from [textmate/yaml.tmbundle](https://github.com/textmate/yaml.tmbundle)), both
permissively licensed.
