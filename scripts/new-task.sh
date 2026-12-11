#!/bin/sh
set -eu

if [ "$#" -gt 1 ]; then
    printf 'Usage: %s [task-slug]\n' "$0" >&2
    exit 2
fi

task_slug=${1-task}
case "$task_slug" in
    ''|*[!a-z0-9-]*)
        printf 'Task slug must contain only lowercase letters, digits and hyphens.\n' >&2
        exit 2
        ;;
esac

repo_root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
umask 077
mkdir -p "$repo_root/tmp/tasks"
task_dir=$(mktemp -d "$repo_root/tmp/tasks/$(date -u +%Y%m%dT%H%M%SZ)-${task_slug}-XXXXXX")
mkdir "$task_dir/work"
printf '%s\n' "$task_dir"
