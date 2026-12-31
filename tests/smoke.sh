#!/bin/sh
set -eu
image=${1:?Pass a local egg image}
runtime=${RUNTIME:-docker}
run_image() {
    "$runtime" run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
        --pids-limit 64 -e STARTUP=openbhd -e SERVER_PORT=28492 "$@" "$image"
}
expect_error() {
    expected=$1
    shift
    if result=$(run_image "$@" 2>&1); then
        echo "Expected startup to fail without game data" >&2
        exit 1
    fi
    printf '%s\n' "$result"
    printf '%s\n' "$result" | grep -Fq "$expected"
}
expect_error 'Upload your installed game archives'
expect_error 'Upload your installed game archives' --user 12345:12345
expect_error 'Run the game as an unprivileged Wings user' --user 0:0
expect_error 'Use the egg startup command' -e STARTUP=shell
