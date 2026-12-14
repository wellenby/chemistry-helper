#!/bin/sh
# Build the pinned USGS release from its official tarball, online or offline.
set -eu
umask 077
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
f=iphreeqc-3.9.0-17591
sha=d1878aa8dad2bbba0971fbbeb630be140bbfd908d572b91115427a5f91c1f809
if [ "$#" -gt 1 ]; then
    echo "Usage: sh tools/build_engine.sh [$f.tar.gz]" >&2
    exit 2
fi
jobs=${JOBS:-3}
case "$jobs" in
    *[!0-9]*|0*|???*) echo 'JOBS must be between 1 and 99' >&2; exit 2 ;;
esac
work=$(mktemp -d)
work=$(CDPATH='' cd -- "$work" && pwd -P)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 1' HUP INT TERM
if [ "$#" -eq 1 ]; then
    test -f "$1" || { echo "Missing source archive" >&2; exit 1; }
    cp -- "$1" "$work/source.tar.gz"
else
    curl -fLSs --proto '=https' --proto-redir '=https' --retry 2 --max-time 180 \
        "https://github.com/phreeqc-dev/iphreeqc/releases/download/v3.9.0/$f.tar.gz" \
        -o "$work/source.tar.gz"
fi
(
    cd "$work"
    echo "$sha  source.tar.gz" | sha256sum --check
    tar -xzf source.tar.gz --no-same-owner
    cd "$f"
    cmp doc/NOTICE "$root/chemistry/native/NOTICE"
    cmp database/minteq.v4.dat "$root/chemistry/native/minteq.v4.dat"
    ./configure --prefix="$work/build" --enable-shared --disable-static \
        CPPFLAGS="${CPPFLAGS:--D_FORTIFY_SOURCE=2}" \
        CFLAGS="${CFLAGS:--O2} -fPIC -fstack-protector-strong" \
        CXXFLAGS="${CXXFLAGS:--O2} -fPIC -fstack-protector-strong" \
        LDFLAGS="${LDFLAGS:-} -Wl,-z,relro,-z,now"
    make -j"$jobs"
    make check
    strip --strip-unneeded -o "$work/engine.so" src/.libs/libiphreeqc-3.9.0.so
)
python3 -I -B "$root/tools/stage_engine.py" "$work/engine.so"
