# niri-accessible

*[Leer en español](README.es.md)*

An accessible [Niri](https://github.com/niri-wm/niri) desktop for NixOS,
built around the Orca screen reader, plus optional speech on the text console.

Niri is only a window manager: it handles windows, the keyboard and the
screens, and leaves everything else (terminal, launcher, notifications,
screen lock, file manager...) to you. This flake is that "everything else",
with each piece chosen and tested for screen reader use.

> **Status: beta.** Built and tested in a NixOS virtual machine. A clean
> install on real hardware is the next test. Reports are welcome.

## What you get

- **Orca**, started with the session, with its preferences saved (dconf).
- **A speech-dispatcher that does not go silent.** Out of the box, Orca goes
  quiet after PipeWire restarts (for example, a `nixos-rebuild` that updates
  PipeWire) or after a session change. Here speech-dispatcher uses its
  PipeWire output and restarts together with PipeWire. If Orca ever goes
  silent anyway, Super+Alt+V brings it back.
- **Notifications Orca reads** (xfce4-notifyd, as in I38).
- **An accessible screen lock**: physlock switches to a text console and asks
  for your password there, where the console screen reader reads it. It also
  locks on suspend. (swaylock gives no feedback at all, and if it crashes you
  are locked out.)
- **A polkit agent**: the administrator password dialog, read by Orca.
- **A network panel** (Super+Alt+R), adapted from I38's.
- **A Bluetooth manager** (Super+Alt+W): blueman, as in I38, installed only
  when `hardware.bluetooth.enable` is set.
- **A power menu** (Super+Alt+A): power off, reboot, suspend, log out.
- **Spoken battery**: Super+Alt+B tells the charge; you are told when the
  charger is plugged in or out and when the charge drops below 20, 10 and 5 %.
- **Spoken volume**: the volume keys change the volume and say the result;
  the microphone mute key says whether the microphone is muted. Super+Alt+M
  mutes or unmutes from any keyboard.
- **Sound settings** (Super+Alt+P): pavucontrol, with the volume and mute of
  every output, microphone and program.
- **A startup sound**, so you know Niri is ready before Orca speaks.
- **A boot sound** (console speech module), a different one, when the system
  has finished booting and is waiting for you to log in.
- **A reviewable shortcut list** (Super+Alt+H): a text box you move through
  with the arrow keys. Niri's own overlay is read as a single block.
- **Programs that work with Orca**: mate-terminal, Caja (file manager,
  Super+E), Pluma (text editor), xfce4-appfinder (launcher, Super+D).
- **Translated**: messages in English and Spanish (gettext).

And, as a separate module, **speech on the text console** (speakup with
espeakup) that shares the sound card with PipeWire, so neither silences the
other.

## Requirements

- **NixOS on nixos-unstable** (or a release whose Niri is 25.11 or later:
  the configuration uses `include`, which older Niri does not understand).
- **Flakes enabled**, for the flake setup below. Nix ships with them off. Add
  this to your configuration and rebuild once:

  ```nix
  nix.settings.experimental-features = [ "nix-command" "flakes" ];
  ```

  Or, just for one command:

  ```bash
  sudo NIX_CONFIG="experimental-features = nix-command flakes" nixos-rebuild switch --flake .
  ```

  If you do not use flakes, see [Without flakes](#without-flakes).

## Quick start

Add the flake to your system's `flake.nix`:

```nix
{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    niri-accessible = {
      url = "github:jpavonabian/niri-accessible";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = { nixpkgs, niri-accessible, ... }: {
    nixosConfigurations.my-machine = nixpkgs.lib.nixosSystem {
      modules = [
        ./configuration.nix
        niri-accessible.nixosModules.default
        {
          niri-accessible.desktop = {
            enable = true;
            keyboardLayout = "us";
          };
          niri-accessible.consoleSpeech.enable = true;
        }
      ];
    };
  };
}
```

Rebuild, from the folder that holds your `flake.nix`:

```bash
sudo nixos-rebuild switch --flake .#my-machine
```

(`.#my-machine` is the name in `nixosConfigurations`; if it matches the
machine's hostname, `.` is enough.) Then log in on the text console and start
Niri with:

```bash
niri-session
```

The startup sound plays, then Orca speaks. Niri only exposes accessibility
when it runs as a full session, so start it with `niri-session` (or a display
manager), not with `niri`.

In a virtual machine, enable 3D acceleration: Niri needs it.

### Updating

```bash
nix flake update niri-accessible
sudo nixos-rebuild switch --flake .#my-machine
```

`nix flake update` alone updates every input, nixpkgs included. Nix caches
for an hour which version is the latest on GitHub; if an update does not
bring a change published minutes ago, add `--option tarball-ttl 0`.

### Without flakes

The modules do not depend on the flake: they only use your `pkgs`. In
`/etc/nixos/configuration.nix`:

```nix
{ ... }:
let
  niri-accessible = builtins.fetchTarball
    "https://github.com/jpavonabian/niri-accessible/archive/main.tar.gz";
in
{
  imports = [
    "${niri-accessible}/modules/desktop.nix"
    "${niri-accessible}/modules/console-speech.nix"
  ];

  niri-accessible.desktop.enable = true;
  niri-accessible.consoleSpeech.enable = true;
}
```

and rebuild with `sudo nixos-rebuild switch`. This always takes the latest
version; Nix caches the download for an hour, and
`sudo nixos-rebuild switch --option tarball-ttl 0` fetches it again.

## Options

### `niri-accessible.desktop`

| Option | Default | What it does |
|---|---|---|
| `enable` | `false` | The accessible Niri desktop |
| `keyboardLayout` | `"us"` | XKB keyboard layout |
| `speechLanguage` | `"en"` | Default speech-dispatcher language, for programs that do not choose one (Orca chooses its own) |
| `lockOnSuspend` | `true` | Lock with physlock on suspend and hibernate |
| `lockMessage` | `"Screen locked. Type your password."` | Text shown, and read, when locking |
| `disableTouchpad` | `false` | Turn the touchpad off in Niri (see "Good to know") |
| `textEditorDefault` | `true` | Pluma opens text, Markdown and configuration files |

### `niri-accessible.consoleSpeech`

| Option | Default | What it does |
|---|---|---|
| `enable` | `false` | Speech on the text console |
| `voice` | `"en"` | espeak-ng voice |
| `volume` | `9` | speakup volume, 0 to 9 |
| `sharePipewire` | `true` | Share the sound card between espeakup and PipeWire (through an ALSA dmix in `/etc/asound.conf`) |
| `soundCard` | `0` | ALSA card number to share (see `/proc/asound/cards`) |
| `unmuteOnBoot` | `true` | Unmute sound cards at boot (80 %) |
| `bootSound` | `true` | A sound when the system has finished booting and the login prompt is ready |
| `bootSoundFile` | the freedesktop "complete" sound | WAV file for `bootSound` |

The modules can also be used one at a time:
`niri-accessible.nixosModules.desktop` and
`niri-accessible.nixosModules.console-speech`.

## Customising Niri

The module installs the configuration in `/etc/niri/`, which Niri uses when
you have no `~/.config/niri/config.kdl` of your own. To change something,
create that file. Its first line brings in the whole accessible
configuration, keyboard layout included:

```kdl
include "/etc/niri/config.kdl"
```

After that line, write only what you want to change: settings and shortcuts
that come later replace the included ones. A complete example:

```kdl
include "/etc/niri/config.kdl"

binds {
    // A new shortcut: Super+B opens Firefox
    Mod+B { spawn "firefox"; }

    // Change an existing one: Super+T opens another terminal.
    // Write the keys exactly as they are in /etc/niri/niri-accessible.kdl
    // (Mod+T there), so that yours replaces it.
    Mod+T { spawn "gnome-terminal"; }

    // A shortcut that runs a shell command
    Super+Alt+N { spawn-sh "notify-send \"$(date +%H:%M)\""; }
}

// Start something else with the session
spawn-at-startup "thunderbird"

// A different keyboard layout, or two (switch with Super+Space)
input {
    keyboard {
        xkb {
            layout "es,us"
            options "grp:win_space_toggle"
        }
    }
}
```

Good to know:

- **No rebuild needed.** Niri reloads its configuration as soon as you save
  the file. If there is a mistake, Niri says so (Orca reads it) and keeps the
  previous configuration.
- **To see what you can override**, read `/etc/niri/niri-accessible.kdl`:
  every shortcut and setting is there, commented.
- **The reviewable shortcut list** (Super+Alt+H) shows the shortcuts of
  this project, not the ones you add.
- **Includes need Niri 25.11 or later.**
- Once you have your own `config.kdl`, the `keyboardLayout` option still
  applies, because `/etc/niri/config.kdl` sets it; a layout in your file
  replaces it.

<!-- shortcuts:start -->
## Keyboard shortcuts

Super is the Windows key. Super+Alt+H opens this list in a text box you can
review with the arrow keys (Super+Shift+/ too, on keyboards where / is a key
of its own).

### Programs

| Shortcut | What it does |
|---|---|
| Super+T | Terminal (mate-terminal) |
| Super+E | File manager (Caja) |
| Super+D | Application launcher (xfce4-appfinder) |
| Super+Q | Close the window |
| Alt+Tab | Switch windows by recent use (Niri says the title; Super+arrows are faster) |

### niri-accessible (Super+Alt)

| Shortcut | What it does |
|---|---|
| Super+Alt+H | This list of shortcuts (keyboard-shortcuts) |
| Super+Alt+S | Start or stop Orca |
| Super+Alt+V | Give Orca its voice back if it goes silent (restart-speech) |
| Super+Alt+R | Network panel (network-panel) |
| Super+Alt+W | Bluetooth devices (blueman; says so if there is no Bluetooth) (bluetooth-manager) |
| Super+Alt+B | Say the battery status (battery-status) |
| Super+Alt+A | Power menu: power off, reboot, suspend, log out (power-menu) |
| Super+Alt+L | Lock the screen (physlock; the password is asked on a text console) |
| Super+Alt+M | Mute or unmute, and say it (volume-control) |
| Super+Alt+P | Sound settings: outputs, microphones and programs (pavucontrol) |

### Session

| Shortcut | What it does |
|---|---|
| Super+Shift+E or Ctrl+Alt+Delete | Log out of Niri (asks for confirmation) |
| Super+Shift+P | Turn the screen off (without locking) |
| Super+Escape | Turn Niri's shortcuts off or on (for programs that need those keys, such as a remote desktop) |

### Windows and workspaces

Niri places each new window in a column of its own, the columns side by
side, and has several workspaces one below the other. A column can hold
several windows **stacked** one above the other: put together what belongs
together (two terminals in one column, the browser in another), then
Super+Left / Right jumps between groups and Super+Up / Down moves inside
one. Moving like this is instant, faster than Alt+Tab with some programs
(Firefox, Thunderbird).

| Shortcut | What it does |
|---|---|
| Super+Left / Right | Next column to the left or right |
| Super+Up / Down | Window above or below in the same column |
| Super+Comma | Stack the window of the column on the right under the current one |
| Super+Period | Take the bottom window out of the column into a column of its own |
| Super+W | Show the column as tabs (one window at a time, the whole column; Super+Up / Down change tab) |
| Super+Ctrl+Left / Right | Move the column left or right |
| Super+Ctrl+Up / Down | Move the window up or down in its column |
| Super+Home / End | First or last column |
| Super+1 … 9 | Workspace 1 … 9 (Niri says the number) |
| Super+Ctrl+1 … 9 | Move the window to workspace 1 … 9 |
| Super+Page Down / Page Up | Next or previous workspace |
| Super+F | Maximise the column |
| Super+Shift+F | Full screen |
| Super+V | Floating or tiled window |
| Super+O | Overview (Niri says when it opens) |

### Special keys

| Shortcut | What it does |
|---|---|
| Volume and mute keys | Desktop volume, and say it (console speech is not affected) |
| Microphone mute key | Mute or unmute the microphone, and say it |
| Media keys | Play, pause, previous, next |
| Brightness keys | Screen brightness |
| Print / Alt+Print | Screenshot of the whole screen / of the window, saved to `~/Pictures/Screenshots` and copied to the clipboard |

### In the file manager (Caja)

| Shortcut | What it does |
|---|---|
| Ctrl+L | Type a path (also smb://server or sftp://server) |
| F2 | Rename |
| Delete / Shift+Delete | Move to the trash / delete for good |
| Alt+Up | Parent folder |
| Ctrl+H | Show or hide hidden files |
| F6 | Move between the folder pane and the file list |
<!-- shortcuts:end -->

## Good to know

- **The two sounds:** one when the system has finished booting (the login
  prompt is ready) and another when Niri has finished starting. To turn off
  the boot sound:

  ```nix
  niri-accessible.consoleSpeech.bootSound = false;
  ```

  To use another sound instead, give a WAV file:
  `niri-accessible.consoleSpeech.bootSoundFile = ./my-sound.wav;`

- **If Orca goes silent:** Super+Alt+V, or `restart-speech` in a terminal
  (it also works over SSH). `restart-speech --all` restarts PipeWire too,
  for when nothing sounds at all.
- **Copying a command's output:** `command | wl-copy` (with errors:
  `command 2>&1 | wl-copy`), then paste with Ctrl+V. For a single line, Orca
  can copy what is under flat review: assign a key to "Copy the contents under
  flat review to the clipboard" in Orca's preferences.
- **Missed a notification?** Orca keeps a history, but its commands come
  without keys. In Orca's preferences (Orca+Space), Key Bindings, assign keys
  to "Present the last notification message" and "Present list of all
  notification messages". In the list, Up and Down move, Escape leaves.
- **Electron applications** (Discord, Bitwarden...): if Orca does not read
  them, start them with `--force-renderer-accessibility`.
- **Pairing Bluetooth headphones (Super+Alt+W):** in blueman, open the
  device's menu (Menu key or Shift+F10) and choose **Setup…**: it pairs,
  trusts and connects in one go. **Pair** alone does not trust the device,
  so it neither connects nor reconnects by itself; fix that from the same
  menu with **Trust** and **Connect**. Some headphones only become visible
  in pairing mode (usually holding their Bluetooth button).
- **Console speech and Bluetooth:** console speech plays straight to the sound
  card, so it does not reach Bluetooth headphones. Orca does.
- **No screen curtain:** Niri cannot blank the screen while you keep working,
  so in public the screen shows what you do. Super+Shift+P turns it off.
- **Turning the touchpad off:** if you do not use it, consider
  `niri-accessible.desktop.disableTouchpad = true;`. Resting a palm or wrist
  on it while typing can move the pointer or click by tapping without you
  noticing, and some libinput versions crash on it: the whole session goes
  down (Niri, Orca, everything) in the middle of typing. If that happened,
  `coredumpctl info niri` shows `tp_tap_handle_state` in libinput. The
  trackpoint, its buttons and external mice keep working.
- **Niri shortcuts with symbols on non-English keyboards:** Niri matches the
  symbol, not the key. Those that need Shift or AltGr on your keyboard may
  not work: on a Spanish one, Super+[ and Super+] (move the window into or
  out of the column beside it) or Super+Shift+/. Super+Comma, Super+Period
  and Super+Alt+H do the same.
- **Orca's preferences are yours:** this flake does not set them. Change them
  in Orca (Orca+Space).

## Credits

- [I38](https://git.stormux.org/storm/I38), by Storm Dragon: the network
  panel is adapted from its `network.py`, and the power menu and the
  notification approach follow its lead.
- Niri's default configuration, on which `niri/niri-accessible.kdl` is based.
- The AccessKit and Niri developers, for screen reader support in Niri.

## Contributing

Contributions are welcome. Every commit of a pull request must be signed off
(`git commit -s`), certifying the [Developer Certificate of Origin](DCO): see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
