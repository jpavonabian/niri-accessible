# bluetooth-manager: opens blueman-manager (Super+Alt+W), or says that there
# is no Bluetooth, instead of failing silently. The module installs blueman
# only where hardware.bluetooth.enable is set.

if command -v blueman-manager > /dev/null 2>&1; then
  exec blueman-manager "$@"
fi
text="$(gettext "Bluetooth is not enabled on this computer")"
echo "$text"
say "$text"
