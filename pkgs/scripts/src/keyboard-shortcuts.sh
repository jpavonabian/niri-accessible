# keyboard-shortcuts: the list of shortcuts in a text box that can be reviewed
# with the arrow keys (Niri's own overlay is read as a single block). The
# lists are generated from the README at build time, one per language.

dir=@shortcutsdir@
file="$dir/shortcuts.$(speech_language).txt"
[ -e "$file" ] || file="$dir/shortcuts.en.txt"

# --show-cursor: without a caret in the (read-only) text, the arrow keys only
# scroll and Orca reads nothing
yad --text-info --show-cursor --wrap --filename="$file" \
  --title="$(gettext "Keyboard shortcuts")" \
  --width=700 --height=500 --center --button="$(gettext "Close"):0"
