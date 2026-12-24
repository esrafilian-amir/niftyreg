#!/bin/bash
# macOS: make the programs of a folder independent of the compiler's libraries.
#   bundle_macos.sh <folder with the programs>
# Every library that is not part of the system (the OpenMP and C++ libraries of gcc) is copied into the folder, the programs and the libraries find
# each other there (@loader_path), and everything is signed again: a program that was changed must be signed on the Apple chip, or macOS will not start it.
set -euo pipefail
cd "$1"

system_path() { case "$1" in /usr/lib/*|/System/*) return 0 ;; *) return 1 ;; esac; }

resolve() {                      # resolve <dependency as written> <file that asks for it>: the real file of a library
  local dep="$1" file="$2" name rp found=""
  case "$dep" in
    @rpath/*)
      name="${dep#@rpath/}"
      for rp in $(otool -l "$file" | awk '/cmd LC_RPATH/{getline; getline; print $2}') $(otool -l reg_aladin | awk '/cmd LC_RPATH/{getline; getline; print $2}'); do
        case "$rp" in @*) continue ;; esac
        if [ -f "$rp/$name" ]; then found="$rp/$name"; break; fi
      done
      if [ -z "$found" ]; then                                   # the compiler knows where its libraries are
        found="$(${CC_FOR_LIBS:-gcc-14} -print-file-name="$name" 2>/dev/null || true)"
        [ -f "$found" ] || found=""
      fi
      echo "$found" ;;
    /*) echo "$dep" ;;
    *) echo "" ;;
  esac
}

DONE=" "
bundle() {
  local f="$1" dep src name
  case "$DONE" in *" $f "*) return 0 ;; esac
  DONE="$DONE$f "
  for dep in $(otool -L "$f" | tail -n +2 | awk '{print $1}'); do
    if system_path "$dep"; then continue; fi
    case "$dep" in @loader_path/*) continue ;; esac
    src="$(resolve "$dep" "$f")"
    if [ -z "$src" ] || [ ! -f "$src" ]; then echo "Cannot find the library $dep (asked for by $f)" >&2; exit 1; fi
    name="$(basename "$src")"
    if [ ! -f "$name" ]; then
      cp -L "$src" "$name"; chmod u+w "$name"
      install_name_tool -id "@loader_path/$name" "$name"
    fi
    install_name_tool -change "$dep" "@loader_path/$name" "$f"
    bundle "$name"
  done
}

for f in reg_*; do bundle "$f"; done

for f in reg_* *.dylib; do
  [ -f "$f" ] || continue
  codesign --force --sign - "$f"
done

bad=0
for f in reg_* *.dylib; do
  [ -f "$f" ] || continue
  left="$(otool -L "$f" | tail -n +2 | awk '{print $1}' | grep -v -E '^(/usr/lib/|/System/|@loader_path/)' || true)"
  if [ -n "$left" ]; then echo "$f still asks for: $left" >&2; bad=1; fi
done
[ "$bad" = 0 ] || exit 1
echo "Bundled:"; ls -l
otool -L reg_aladin
