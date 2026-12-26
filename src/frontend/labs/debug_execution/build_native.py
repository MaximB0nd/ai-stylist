"""Build both actual x86-64 configurations inside the Linux toolchain stand."""

from pathlib import Path
import argparse
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[2] / "native"
    for mode, flags in (("debug", ["-O0", "-g"]), ("release", ["-O2", "-DNDEBUG"])):
        target = args.output.resolve() / mode
        target.mkdir(parents=True, exist_ok=True)
        commands = [
            ["nasm", "-f", "elf64", *(["-g", "-F", "dwarf"] if mode == "debug" else []),
             str(source / "count_byte.asm"), "-o", str(target / "count_byte.o")],
            ["gcc", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", *flags,
             str(source / "asset_bridge.c"), str(target / "count_byte.o"),
             "-o", str(target / "libfrontend_assets.so")],
        ]
        for command in commands:
            print(" ".join(command), flush=True)
            subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
