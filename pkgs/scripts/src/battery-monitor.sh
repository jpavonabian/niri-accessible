# battery-monitor: watches the battery and speaks when the charger is plugged
# in or out and when the charge drops below 20 %, 10 % and 5 %. Run as a user
# service with the graphical session; does nothing without a battery.

find_battery
if [ -z "$bat" ]; then
  gettext "No battery: nothing to watch."; echo
  exit 0
fi

previous=""
last=100   # last threshold announced (100 = none)
while true; do
  charge=$(cat "$bat/capacity" 2>/dev/null || true)
  state=$(cat "$bat/status" 2>/dev/null || true)

  if [ -n "$charge" ] && [ -n "$state" ]; then
    # Charger: only when it goes from discharging to not discharging or back
    if [ -n "$previous" ] && [ "$previous" != "$state" ]; then
      if [ "$state" = Discharging ]; then
        say "$(eval_gettext "Charger disconnected. Battery at \$charge %")"
      elif [ "$previous" = Discharging ]; then
        say "$(eval_gettext "Charger connected. Battery at \$charge %")"
      fi
    fi
    previous="$state"

    if [ "$state" = Discharging ]; then
      threshold=100
      if [ "$charge" -le 5 ]; then threshold=5
      elif [ "$charge" -le 10 ]; then threshold=10
      elif [ "$charge" -le 20 ]; then threshold=20
      fi
      if [ "$threshold" -lt "$last" ]; then
        say "$(eval_gettext "Battery low: \$charge %")" important
        last="$threshold"
      fi
    else
      last=100
    fi
  fi
  sleep 10
done
