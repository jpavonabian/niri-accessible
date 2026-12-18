# Accessible NetworkManager panel (Super+Alt+R), adapted from I38's network.py.
# Installed as the "network-panel" command. Translations are compiled here
# from src/po/*.po. Authorisation goes through the session's polkit agent.
{ lib
, stdenvNoCC
, python3
, gettext
, wrapGAppsHook3
, gobject-introspection
, gtk3
, networkmanager
}:

let
  python = python3.withPackages (ps: [ ps.pygobject3 ]);
in
stdenvNoCC.mkDerivation {
  pname = "network-panel";
  version = "0.1.0";
  src = ./src;

  nativeBuildInputs = [ gettext wrapGAppsHook3 gobject-introspection ];
  buildInputs = [ gtk3 networkmanager ];

  dontBuild = true;

  installPhase = ''
    runHook preInstall

    dir=$out/share/network-panel
    install -Dm644 network.py network_backend.py -t $dir

    for po in po/*.po; do
      idioma=$(basename "$po" .po)
      mkdir -p $dir/locale/$idioma/LC_MESSAGES
      msgfmt --check -o $dir/locale/$idioma/LC_MESSAGES/i38-network.mo "$po"
    done

    mkdir -p $out/bin
    printf '#!%s\nexec %s %s "$@"\n' \
      "${stdenvNoCC.shell}" "${python}/bin/python3" "$dir/network.py" \
      > $out/bin/network-panel
    chmod +x $out/bin/network-panel

    runHook postInstall
  '';

  meta = {
    description = "Accessible NetworkManager panel, adapted from I38";
    license = lib.licenses.gpl3Plus;
    mainProgram = "network-panel";
  };
}
