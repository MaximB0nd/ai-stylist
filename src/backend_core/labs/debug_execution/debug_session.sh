#!/bin/sh
set -eu
mode=${1:-debug}
length=${2:-8}
case "$mode" in
  debug) flags='-O0 -g' ;;
  release) flags='-O2 -g -DNDEBUG' ;;
  *) echo 'Use debug or release' >&2; exit 2 ;;
esac
mkdir -p /tmp/pz05-interactive
nasm -f elf64 -g -F dwarf src/backend_core/native/png_signature.asm -o /tmp/pz05-interactive/signature.o
# Intentional word splitting expands the fixed compiler flags above.
gcc $flags -Wall -Wextra -Werror -fPIC -shared src/backend_core/native/png_bridge.c /tmp/pz05-interactive/signature.o -o /tmp/pz05-interactive/library.so
exec gdb -q -ex 'set breakpoint pending on' -ex 'break stylist_is_png' --args python src/backend_core/labs/debug_execution/abi_driver.py /tmp/pz05-interactive/library.so --length "$length"
