#!/bin/sh
set -eu
: "${PLUGIN_ROOT:?Missing Codex plugin directory}"
case "$(command -p uname -s)" in
    Darwin) os=darwin ;;
    Linux) os=linux ;;
    *) echo "Unsupported data-platform hook OS" >&2; exit 1 ;;
esac
case "$(command -p uname -m)" in
    x86_64|amd64) arch=amd64 ;;
    arm64|aarch64) arch=arm64 ;;
    *) echo "Unsupported data-platform hook architecture" >&2; exit 1 ;;
esac
exec "$PLUGIN_ROOT/hooks/bin/$os-$arch" "$@"
