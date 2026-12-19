# The small commands behind the shortcuts: restart-speech, power-menu,
# battery-status, battery-monitor, startup-sound, keyboard-shortcuts,
# volume-control and bluetooth-manager.
#
# Each one is src/common.sh followed by src/<name>.sh, with the programs it
# needs on its PATH. Messages are translated with gettext (po/*.po). The
# shortcut lists come from the READMEs, between the shortcuts markers.
{ lib
, stdenvNoCC
, makeWrapper
, gettext
, coreutils
, gnused
, gawk
, procps
, util-linux
, systemd
, yad
, speechd
, pipewire
, wireplumber
, niri
, orca
, sound-theme-freedesktop
, shellcheck
, readmes ? { en = ../../README.md; es = ../../README.es.md; }
}:

let
  runtimePath = lib.makeBinPath [
    gettext coreutils gnused gawk procps util-linux systemd yad speechd
    pipewire wireplumber niri orca
  ];
  scripts = [
    "restart-speech" "power-menu" "battery-status" "battery-monitor"
    "startup-sound" "keyboard-shortcuts" "volume-control" "bluetooth-manager"
  ];
in
stdenvNoCC.mkDerivation {
  pname = "niri-accessible-scripts";
  version = "0.1.0";
  src = ./.;

  nativeBuildInputs = [ makeWrapper gettext gawk shellcheck ];

  dontConfigure = true;

  buildPhase = ''
    runHook preBuild

    mkdir -p build
    for name in ${lib.concatStringsSep " " scripts}; do
      {
        echo '#!${stdenvNoCC.shell}'
        echo 'set -euo pipefail'
        cat src/common.sh
        echo
        cat "src/$name.sh"
      } > "build/$name"
      substituteInPlace "build/$name" \
        --replace-fail @localedir@ "$out/share/locale" \
        --replace-quiet @startupsound@ \
          "${sound-theme-freedesktop}/share/sounds/freedesktop/stereo/service-login.oga" \
        --replace-quiet @shortcutsdir@ "$out/share/niri-accessible"
      shellcheck --shell=bash "build/$name"
    done

    # Shortcut lists: the README section between the markers, with the
    # Markdown tables turned into "Shortcut: what it does" lines.
    ${lib.concatStrings (lib.mapAttrsToList (lang: readme: ''
      sed -n '/<!-- shortcuts:start -->/,/<!-- shortcuts:end -->/p' ${readme} \
        | grep -v '<!-- shortcuts' \
        | awk '
            # A table row is buffered: if the next line is the separator,
            # it was the header and is dropped.
            function flush() { if (pending != "") print pending; pending = "" }
            /^\|[ :-]*-[-: |]*\|$/ { pending = ""; next }
            /^\|/ {
              flush()
              split($0, c, "|")
              gsub(/^ +| +$/, "", c[2]); gsub(/^ +| +$/, "", c[3])
              pending = c[2] ": " c[3]; next
            }
            /^#+ / { flush(); sub(/^#+ /, ""); print ""; print $0; next }
            { flush(); print }
            END { flush() }
          ' \
        | sed 's/`//g' > build/shortcuts.${lang}.txt
    '') readmes)}

    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall

    for name in ${lib.concatStringsSep " " scripts}; do
      install -Dm755 "build/$name" "$out/bin/$name"
      wrapProgram "$out/bin/$name" --prefix PATH : ${runtimePath}
    done

    install -Dm644 build/shortcuts.*.txt -t $out/share/niri-accessible

    for po in po/*.po; do
      lang=$(basename "$po" .po)
      mkdir -p "$out/share/locale/$lang/LC_MESSAGES"
      msgfmt --check -o "$out/share/locale/$lang/LC_MESSAGES/niri-accessible.mo" "$po"
    done

    runHook postInstall
  '';

  meta = {
    description = "Helper commands for the niri-accessible desktop";
    license = lib.licenses.gpl3Plus;
    platforms = lib.platforms.linux;
  };
}
