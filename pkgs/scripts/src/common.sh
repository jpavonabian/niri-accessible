# Shared by every niri-accessible script (sourced, not run).
# @localedir@ is replaced with the package's locale directory at build time.
export TEXTDOMAIN=niri-accessible
export TEXTDOMAINDIR=@localedir@
# shellcheck disable=SC1091
. gettext.sh

# The language speech-dispatcher should speak in, from the locale:
# es_ES.UTF-8 -> es. Falls back to English.
speech_language() {
  local lang="${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}"
  lang="${lang%%.*}"
  lang="${lang%%_*}"
  case "$lang" in
    "" | C | POSIX) echo en ;;
    *) echo "$lang" ;;
  esac
}

# Say something through speech-dispatcher. $1: text, $2: priority
# (message by default; important interrupts whatever is being spoken).
say() {
  spd-say -l "$(speech_language)" -P "${2:-message}" -- "$1" || true
}

# Leaves the path of the first battery in $bat (empty if there is none).
# shellcheck disable=SC2034  # $bat is read by the scripts that call this
find_battery() {
  bat=""
  local b
  for b in /sys/class/power_supply/BAT*; do
    if [ -e "$b/capacity" ]; then
      bat="$b"
      return
    fi
  done
}
