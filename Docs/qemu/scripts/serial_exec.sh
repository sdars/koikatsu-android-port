#!/bin/bash
# usage: serial_exec.sh <port> <command...>
# Sends a command to the guest serial console and prints response.
PORT="$1"; shift
CMD="$*"
{
  sleep 1
  printf '%s\n' "$CMD"
  sleep 3
  printf 'echo __DONE__\n'
  sleep 1
} | timeout 10 nc 127.0.0.1 "$PORT"
