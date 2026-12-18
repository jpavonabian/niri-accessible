# restart-speech: gives Orca its voice back if it goes silent.
#   restart-speech        restarts speech-dispatcher and Orca
#   restart-speech --all  restarts PipeWire too (and speech-dispatcher with it)
# Works from a terminal in Niri and over SSH.

usage() {
  gettext "Usage: restart-speech [--all]"; echo
  gettext "Restarts speech-dispatcher and Orca. --all restarts PipeWire too."; echo
}

all=no
case "${1:-}" in
  "") ;;
  --all) all=yes ;;
  -h | --help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac

gettext "Closing Orca…"; echo
pkill -x orca || true

if [ "$all" = yes ]; then
  gettext "Restarting PipeWire and speech-dispatcher…"; echo
  systemctl --user restart pipewire pipewire-pulse wireplumber
else
  gettext "Restarting speech-dispatcher…"; echo
fi
# In case one was started outside systemd
pkill -f speech-dispatcher || true
systemctl --user restart speech-dispatcher.service
sleep 1

gettext "Starting Orca…"; echo
if [ -n "${WAYLAND_DISPLAY:-}" ]; then
  # From the Niri session itself (shortcut or terminal)
  setsid -f orca --replace > /dev/null 2>&1 < /dev/null
else
  # From outside (for example over SSH): ask Niri to start it
  sock=""
  for s in "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"/niri*.sock; do
    if [ -S "$s" ]; then sock="$s"; break; fi
  done
  if [ -n "$sock" ]; then
    NIRI_SOCKET="$sock" niri msg action spawn -- orca --replace
  else
    gettext "There is no Niri session running: Orca was not started."; echo
    exit 1
  fi
fi
gettext "Done."; echo
