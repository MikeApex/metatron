#!/usr/bin/env bash
# Local test of scripts/metatron-backup.sh record.db snapshotting (plan step 1.7).
# Builds a FAKE tree under a throwaway dir, points HOME at it, and replaces gcloud
# with a shim that runs the remote command locally. Never touches real data or the VM.
# On macOS (bsdtar) a tar shim translates GNU --transform to bsdtar -s; on Linux the
# real GNU tar is used.
#   bash tests/test_metatron_backup_snapshot.sh
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SC="$HERE/scripts/metatron-backup.sh"
T="$(mktemp -d /private/tmp/metatron-backup-test.XXXXXX 2>/dev/null || mktemp -d)"
mkdir -p "$T/bin"
cat > "$T/bin/gcloud" <<'EOF'
#!/bin/bash
while [[ $# -gt 0 ]]; do [[ "$1" == "--command" ]] && { shift; exec bash -c "$1"; }; shift; done
exit 2
EOF
if [[ "$(uname)" == "Darwin" ]]; then
cat > "$T/bin/tar" <<'EOF'
#!/bin/bash
# bsdtar needs options before file args (GNU permutes them), so hoist -s to the front
pre=(); args=(); for a in "$@"; do case "$a" in --transform=*) pre+=("-s" "${a#--transform=s}");; *) args+=("$a");; esac; done
exec /usr/bin/tar "${pre[@]}" "${args[@]}"
EOF
fi
chmod +x "$T"/bin/*

mk() {
  local H="$T/home_$1" R="$T/home_$1/multi-model-mcp"
  mkdir -p "$R/data/personas/mike/a" "$R/data/personas/iva" "$R/config/personas/mike" \
           "$R/data/baselines" "$R/data/conversations" "$H/Desktop/multi-model-mcp"
  for i in 1 2 3 4 5 6; do echo $i > "$R/data/personas/mike/a/f$i.txt"; done
  echo x > "$R/data/personas/mike/credentials.yaml"; echo y > "$R/data/personas/iva/n.txt"
  echo c > "$R/config/personas/mike/c.md"; echo b > "$R/data/baselines/b.json"
  sqlite3 "$R/data/conversations/metatron.db" "create table m(x); insert into m values(1),(2),(3),(4);"
}
mk nodb; mk good; mk bad; mk badconv; mk noconv
rm -f "$T/home_noconv/multi-model-mcp/data/conversations/metatron.db"
sqlite3 "$T/home_good/multi-model-mcp/data/personas/mike/record.db" "create table t(x); insert into t values(1),(2);"
sqlite3 "$T/home_good/multi-model-mcp/data/personas/mike/record.db" "pragma journal_mode=wal; insert into t values(3);" >/dev/null
BADDB="$T/home_bad/multi-model-mcp/data/personas/mike/record.db"
sqlite3 "$BADDB" "create table t(x); with recursive c(n) as (select 1 union all select n+1 from c where n<5000) insert into t select n from c;"
BADCONV="$T/home_badconv/multi-model-mcp/data/conversations/metatron.db"
rm -f "$BADCONV"
sqlite3 "$BADCONV" "create table t(x); with recursive c(n) as (select 1 union all select n+1 from c where n<5000) insert into t select n from c;"
python3 - "$BADDB" "$BADCONV" <<'EOF'
import sys
for p in sys.argv[1:]:
    b = bytearray(open(p, 'rb').read())
    for i in range(4096 * 2, len(b) - 1, 7): b[i] = 0xFF
    open(p, 'wb').write(b)
EOF

fail=0
run() { HOME="$T/home_$1" PATH="$T/bin:$PATH" bash "$SC" >"$T/out_$1.txt" 2>&1; echo $?; }
LATEST() { echo "$T/home_$1/Desktop/multi-model-mcp/backups/vm/metatron-vm-latest.tgz"; }

rc=$(run nodb); l="$(tar -tzf "$(LATEST nodb)" | sort | tr '\n' ' ')"
if [[ $rc == 0 && "$l" != *record.db* && "$l" == *iva/n.txt* && "$l" != *credentials* ]]; then echo "PASS no-db: unchanged behaviour (exit 0, no record.db, credentials excluded)"; else echo "FAIL no-db rc=$rc"; cat "$T/out_nodb.txt"; fail=1; fi

rc=$(run good)
X="$T/x"; mkdir -p "$X"; tar -xzf "$(LATEST good)" -C "$X" 2>/dev/null
n="$(sqlite3 "$X/data/personas/mike/record.db" 'select count(*) from t; pragma integrity_check;' 2>&1 | tr '\n' ' ')"
cn="$(sqlite3 "$X/data/conversations/metatron.db" 'select count(*) from m; pragma integrity_check;' 2>&1 | tr '\n' ' ')"
if [[ $rc == 0 && "$n" == "3 ok " && "$cn" == "4 ok " && ! -e "$X/data/personas/mike/credentials.yaml" ]]; then echo "PASS good db: exit 0, record.db and metatron.db snapshots open, integrity ok"; else echo "FAIL good rc=$rc n=$n cn=$cn"; cat "$T/out_good.txt"; fail=1; fi

rc=$(run bad)
if [[ $rc != 0 && ! -e "$(LATEST bad)" ]] && grep -qi "pull failed" "$T/out_bad.txt"; then echo "PASS corrupt db: loud failure (exit $rc, no archive kept)"; else echo "FAIL corrupt rc=$rc"; cat "$T/out_bad.txt"; fail=1; fi
rc=$(run badconv)
if [[ $rc != 0 && ! -e "$(LATEST badconv)" ]] && grep -qi "pull failed" "$T/out_badconv.txt" \
   && grep -q "metatron.db" "$T/home_badconv/Desktop/multi-model-mcp/backups/vm/.last-run-stderr.log"; then echo "PASS corrupt metatron.db: loud failure (exit $rc, no archive kept)"; else echo "FAIL corrupt metatron.db rc=$rc"; cat "$T/out_badconv.txt"; fail=1; fi
# 12-17 Fable review: with the live name excluded, a missing chat history used to pass silently.
rc=$(run noconv)
if [[ $rc != 0 && ! -e "$(LATEST noconv)" ]] && grep -q "metatron.db is missing" "$T/home_noconv/Desktop/multi-model-mcp/backups/vm/.last-run-stderr.log"; then echo "PASS missing metatron.db: loud failure (exit $rc, no archive kept)"; else echo "FAIL missing metatron.db rc=$rc"; cat "$T/out_noconv.txt"; fail=1; fi
X2="$T/x2"; mkdir -p "$X2"
if tar -tzf "$(LATEST good)" | grep -q '^snap'; then echo "FAIL good: stray snap/ entries in the archive"; fail=1; else echo "PASS good: no stray snap/ entries in the archive"; fi
cat "$T/home_bad/Desktop/multi-model-mcp/backups/vm/.last-run-stderr.log" 2>/dev/null | head -3
[[ $fail != 0 && -n "${KEEP:-}" ]] || rm -rf "$T"
exit $fail
