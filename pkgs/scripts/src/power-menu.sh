# power-menu: power off, reboot, suspend or log out, with a confirmation
# before anything that closes the session. A yad list, as in I38's power.sh.

choice=$(yad --list --title="$(gettext "Power")" --text="$(gettext "What do you want to do?")" \
  --column=id:HD --column="$(gettext "Option")" \
  poweroff "$(gettext "Power off")" \
  reboot "$(gettext "Reboot")" \
  suspend "$(gettext "Suspend")" \
  logout "$(gettext "Log out")" \
  --print-column=1 --separator="" \
  --button="$(gettext "OK"):0" --button="$(gettext "Cancel"):1" \
  --width=300 --height=250 --center) || exit 0
[ -n "$choice" ] || exit 0

confirm() {
  yad --title="$(gettext "Confirm")" --text="$1" --center \
    --button="$(gettext "Yes"):0" --button="$(gettext "No"):1"
}

case "$choice" in
  poweroff)
    confirm "$(gettext "Are you sure you want to power off?")" && systemctl poweroff ;;
  reboot)
    confirm "$(gettext "Are you sure you want to reboot?")" && systemctl reboot ;;
  suspend)
    systemctl suspend ;;
  logout)
    confirm "$(gettext "Are you sure you want to log out?")" \
      && niri msg action quit --skip-confirmation ;;
esac
