# volume-control: changes the desktop volume and says the result.
#   volume-control up | down | mute
# Bound to the volume keys and to Super+Alt+Up / Down / M, for keyboards
# without volume keys.

usage() {
  gettext "Usage: volume-control up|down|mute"; echo
}

sink=@DEFAULT_AUDIO_SINK@
case "${1:-}" in
  up) wpctl set-volume -l 1.0 "$sink" 5%+ ;;
  down) wpctl set-volume "$sink" 5%- ;;
  mute) wpctl set-mute "$sink" toggle ;;
  *) usage >&2; exit 2 ;;
esac

# wpctl get-volume says, for example: "Volume: 0.45" or "Volume: 0.45 [MUTED]"
status=$(wpctl get-volume "$sink")
# shellcheck disable=SC2034  # used through eval_gettext
volume=$(awk '{ printf "%d", $2 * 100 + 0.5 }' <<< "$status")
if [[ "$status" == *MUTED* ]]; then
  # TRANSLATORS: $volume is a percentage
  text="$(eval_gettext "Muted, volume \$volume %")"
else
  text="$(eval_gettext "Volume \$volume %")"
fi
say "$text"
