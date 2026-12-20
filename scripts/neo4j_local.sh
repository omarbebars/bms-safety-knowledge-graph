#!/usr/bin/env bash
# Run Neo4j Community without Docker, using tarballs unpacked in .tools/ (gitignored).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="$ROOT/.tools"
PASS="${NEO4J_PASSWORD:-change-me}"
JDK_HOME="$(ls -d "$TOOLS"/jdk-21*/Contents/Home 2>/dev/null | head -1 || true)"
[ -z "$JDK_HOME" ] && JDK_HOME="$(ls -d "$TOOLS"/jdk-21* 2>/dev/null | head -1 || true)"
NEO_HOME="$(ls -d "$TOOLS"/neo4j-community-* 2>/dev/null | grep -v '\.tgz$' | head -1)"
export JAVA_HOME="$JDK_HOME"
export PATH="$JAVA_HOME/bin:$PATH"

setup() {
  if [ ! -d "$NEO_HOME" ]; then tar -xzf "$TOOLS/neo4j.tgz" -C "$TOOLS"; fi
  if [ -z "$JDK_HOME" ]; then tar -xzf "$TOOLS/jdk.tgz" -C "$TOOLS"; fi
}
cmd="${1:-start}"
case "$cmd" in
  start)
    setup
    NEO_HOME="$(ls -d "$TOOLS"/neo4j-community-* | grep -v '\.tgz$' | head -1)"
    JDK_HOME="$(ls -d "$TOOLS"/jdk-21*/Contents/Home | head -1)"
    export JAVA_HOME="$JDK_HOME"; export PATH="$JAVA_HOME/bin:$PATH"
    if [ ! -f "$NEO_HOME/data/.pw_set" ]; then
      "$NEO_HOME/bin/neo4j-admin" dbms set-initial-password "$PASS" && touch "$NEO_HOME/data/.pw_set"
    fi
    "$NEO_HOME/bin/neo4j" start
    ;;
  stop)
    NEO_HOME="$(ls -d "$TOOLS"/neo4j-community-* | grep -v '\.tgz$' | head -1)"
    JDK_HOME="$(ls -d "$TOOLS"/jdk-21*/Contents/Home | head -1)"
    export JAVA_HOME="$JDK_HOME"; export PATH="$JAVA_HOME/bin:$PATH"
    "$NEO_HOME/bin/neo4j" stop
    ;;
  *) echo "usage: $0 start|stop"; exit 1;;
esac
