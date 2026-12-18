# battery-status: says the battery charge and whether it is plugged in.

find_battery
# $charge and $state are used through eval_gettext
# shellcheck disable=SC2034
if [ -z "$bat" ]; then
  text="$(gettext "No battery")"
else
  charge=$(cat "$bat/capacity")
  case "$(cat "$bat/status")" in
    Charging) state="$(gettext "charging")" ;;
    Discharging) state="$(gettext "discharging")" ;;
    Full) state="$(gettext "full")" ;;
    "Not charging") state="$(gettext "plugged in, not charging")" ;;
    *) state="$(gettext "unknown state")" ;;
  esac
  # TRANSLATORS: $charge is a number (percentage) and $state one of the
  # battery states above.
  text="$(eval_gettext "Battery at \$charge %, \$state")"
fi
echo "$text"
say "$text"
