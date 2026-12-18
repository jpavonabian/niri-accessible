# Speech on the text console (speakup with espeakup), sharing the sound
# card with PipeWire so neither silences the other.
#
# espeakup runs as root and plays straight to ALSA, so it speaks from boot
# and even if PipeWire fails. That only works if PipeWire does not take the
# card for itself: here PipeWire plays through ALSA's "default" device (dmix,
# a software mixer), which espeakup uses too, and WirePlumber is told not to
# open the card directly.
#
# Consequence: console speech does not go to Bluetooth headphones (Orca, in
# the desktop, does).
#
# The espeakup service is defined here by hand; nixpkgs has no
# services.espeakup module yet (see NixOS/nixpkgs#596609).
{ config, lib, pkgs, ... }:

let
  cfg = config.niri-accessible.consoleSpeech;
in
{
  options.niri-accessible.consoleSpeech = {
    enable = lib.mkEnableOption "speech on the text console (speakup with espeakup)";

    voice = lib.mkOption {
      type = lib.types.str;
      default = "en";
      example = "es";
      description = "espeak-ng voice for the console.";
    };

    volume = lib.mkOption {
      type = lib.types.ints.between 0 9;
      default = 9;
      description = "speakup volume (0 to 9).";
    };

    sharePipewire = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = ''
        Configure PipeWire to share the sound card with espeakup through
        ALSA's dmix. Without it, PipeWire takes the card and the console goes
        silent once the desktop sound starts.
      '';
    };

    unmuteOnBoot = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = ''
        Unmute every sound card and set Master, PCM, Speaker and Headphone to
        80 % at boot, so a fresh install speaks. The volume you set later is
        kept across reboots (ALSA state is saved).
      '';
    };
  };

  config = lib.mkIf cfg.enable (lib.mkMerge [
    {
      boot.kernelModules = [ "speakup_soft" ];
      systemd.packages = [ pkgs.espeakup ];

      systemd.services.espeakup = {
        wantedBy = [ "sound.target" ];   # systemd.packages ignores [Install]
        environment.default_voice = cfg.voice;
        serviceConfig = {
          ExecStartPre = [ "" ];         # boot.kernelModules already loads it
          ExecStartPost = "${pkgs.bash}/bin/sh -c 'echo ${toString cfg.volume} > /sys/accessibility/speakup/soft/vol'";
        };
      };

      # Keep the volume across reboots
      hardware.alsa.enablePersistence = true;
      environment.systemPackages = [ pkgs.alsa-utils ];

      # Restore the ALSA state once the card is ready. The "-" keeps it from
      # counting as a failure when there is no saved state yet.
      systemd.services.niri-accessible-alsa-restore = {
        description = "Restore ALSA state once the sound card is up";
        wantedBy = [ "sound.target" ];
        after = [ "sound.target" ] ++ lib.optional cfg.unmuteOnBoot "niri-accessible-unmute.service";
        serviceConfig = {
          Type = "oneshot";
          ExecStart = "-${pkgs.alsa-utils}/bin/alsactl restore -gU";
        };
      };
    }

    (lib.mkIf cfg.unmuteOnBoot {
      systemd.services.niri-accessible-unmute = {
        description = "Unmute sound cards for console speech";
        wantedBy = [ "sound.target" ];
        after = [ "sound.target" ];
        serviceConfig.Type = "oneshot";
        script = ''
          for card in /proc/asound/card[0-9]*; do
            n=''${card##*card}
            for ctl in Master PCM Speaker Headphone; do
              ${pkgs.alsa-utils}/bin/amixer -q -c "$n" sset "$ctl" 80% unmute || true
            done
          done
        '';
      };
    })

    (lib.mkIf cfg.sharePipewire {
      services.pipewire = {
        enable = true;
        # Essential: if PipeWire takes ALSA, espeakup goes silent
        alsa.enable = false;
        pulse.enable = true;
      };
      security.rtkit.enable = true;

      # A PipeWire output on ALSA's "default" (dmix), shared with espeakup
      services.pipewire.extraConfig.pipewire."90-niri-accessible-shared-output" = {
        "context.objects" = [
          {
            factory = "adapter";
            args = {
              "factory.name" = "api.alsa.pcm.sink";
              "node.name" = "shared-output";
              "node.description" = "Output shared with speakup";
              "media.class" = "Audio/Sink";
              "api.alsa.path" = "default";
              # Without mmap: with dmix, mmap access causes "broken pipe"
              # errors, stutter and an output that ends up stuck
              "api.alsa.disable-mmap" = true;
            };
          }
        ];
      };

      # WirePlumber must not open the card directly
      services.pipewire.wireplumber.extraConfig."51-niri-accessible-no-direct-output" = {
        "monitor.alsa.rules" = [
          {
            matches = [ { "node.name" = "~alsa_output.*"; } ];
            actions = { update-props = { "node.disabled" = true; }; };
          }
        ];
      };
    })
  ]);
}
