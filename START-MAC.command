#!/bin/bash
# Starts this hackathon on a Mac (or with: bash START-MAC.command). Without Python it still opens the guide.
cd "$(dirname "$0")" || exit 1
if [ ! -f start/start.py ]; then
  echo "  The other files are missing. Unpack the whole zip first, then start this file in the new folder."
  exit 2
fi
# uv may have to download Python first. Without internet that fails, and an installed Python is used instead.
for u in uv "$HOME/.local/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
  if command -v "$u" >/dev/null 2>&1 && "$u" run --no-project --python 3.13 python -c "" 2>/dev/null; then
    "$u" run --no-project --python 3.13 python start/start.py
    exit $?
  fi
done
# On a Mac without developer tools, "python3" only opens an installer: xcode-select tells whether it is real.
if [ "$(uname)" != "Darwin" ] || xcode-select -p >/dev/null 2>&1; then
  if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    python3 start/start.py
    exit $?
  fi
fi
echo "  Python was not found. It is free, and the start file needs it: install it from"
echo "  https://www.python.org/downloads/ with the suggested settings, then start this file again."
echo "  You cannot install programs here? The guide opens now, and it says how to go on without the start file."
[ -n "$HACKATHON_NO_BROWSER" ] || open LEARN.docx
