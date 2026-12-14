#!/bin/sh
# Use a clean user profile. The GTK suite needs a running display.
set -eu
cd "$(dirname "$0")/.."
py=${PYTHON:-/usr/bin/python3}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export XDG_DATA_HOME="$tmp/data" XDG_CONFIG_HOME="$tmp/config" GSETTINGS_BACKEND=memory
export PYTHONDONTWRITEBYTECODE=1
"$py" -B -m unittest discover -s tests
"$py" -B tests/smoke_gui.py
"$py" -B tools/build_database.py --verify
"$py" -B tools/check_pairs.py
desktop-file-validate data/*.desktop
appstreamcli validate --no-net --strict data/*.metainfo.xml
"$py" -B tools/install_tree.py "$tmp/stage"
"$tmp/stage/bin/chemistry-helper" --version
