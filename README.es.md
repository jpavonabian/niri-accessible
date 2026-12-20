# niri-accessible

*[Read in English](README.md)*

Un escritorio [Niri](https://github.com/niri-wm/niri) accesible para NixOS,
pensado para el lector de pantalla Orca, y voz en la consola de texto como
extra opcional.

Niri es solo un gestor de ventanas: se ocupa de las ventanas, el teclado y
las pantallas, y deja todo lo demás (terminal, lanzador, notificaciones,
bloqueo de pantalla, gestor de archivos...) en tus manos. Este flake es ese
"todo lo demás", con cada pieza elegida y probada para usarla con lector de
pantalla.

> **Estado: beta.** Construido y probado en una máquina virtual con NixOS. La
> siguiente prueba es una instalación limpia en un equipo real. Se agradecen
> los avisos de fallos.

## Qué incluye

- **Orca**, que arranca con la sesión y guarda sus preferencias (dconf).
- **Un speech-dispatcher que no se queda mudo.** Tal como viene, Orca se calla
  tras reiniciarse PipeWire (por ejemplo, con un `nixos-rebuild` que lo
  actualiza) o tras cambiar de sesión. Aquí speech-dispatcher usa su salida de
  PipeWire y se reinicia junto con él. Si aun así Orca se queda mudo,
  Super+Alt+V le devuelve la voz.
- **Notificaciones que Orca lee** (xfce4-notifyd, como en I38).
- **Un bloqueo de pantalla accesible**: physlock cambia a una consola de texto
  y pide ahí la contraseña, donde la lee el lector de la consola. También
  bloquea al suspender. (swaylock no da ninguna respuesta audible, y si se
  cuelga te deja fuera.)
- **Un agente de polkit**: el diálogo de contraseña de administrador, que Orca
  lee.
- **Un gestor de Bluetooth** (Super+Alt+W): blueman, como en I38. Solo se
  instala si `hardware.bluetooth.enable` está activado.
- **Un panel de red** (Super+Alt+R), adaptado del de I38.
- **Un menú de apagado** (Super+Alt+A): apagar, reiniciar, suspender, cerrar
  sesión.
- **Batería hablada**: Super+Alt+B dice la carga, y avisa al enchufar o
  desenchufar el cargador y al bajar del 20, 10 y 5 %.
- **Volumen hablado**: las teclas de volumen cambian el volumen y dicen cómo
  queda; la de silenciar el micrófono dice si queda silenciado. Super+Alt+M
  silencia o quita el silencio desde cualquier teclado.
- **Ajustes de sonido** (Super+Alt+P): pavucontrol, con el volumen y el
  silencio de cada salida, micrófono y programa.
- **Un sonido al arrancar**, para saber que Niri está listo antes de que hable
  Orca.
- **Un sonido al terminar de arrancar el equipo** (módulo de voz en consola),
  distinto del anterior, cuando el sistema ya espera a que inicies sesión.
- **Una lista de atajos que se puede revisar** (Super+Alt+H): un cuadro de
  texto que se recorre
  con las flechas. La de Niri se lee de un tirón.
- **Programas que funcionan con Orca**: mate-terminal, Caja (gestor de
  archivos, Super+E), Pluma (editor de textos), xfce4-appfinder (lanzador,
  Super+D).
- **Traducido**: mensajes en inglés y en español (gettext).

Y, como módulo aparte, **voz en la consola de texto** (speakup con espeakup),
que comparte la tarjeta de sonido con PipeWire para que ninguno deje mudo al
otro.

## Requisitos

- **NixOS con nixos-unstable** (o una versión cuyo Niri sea 25.11 o
  posterior: la configuración usa `include`, que los Niri anteriores no
  entienden).
- **Flakes activados**, para la instalación con flakes de más abajo. Nix los
  trae desactivados. Añade esto a tu configuración y reconstruye una vez:

  ```nix
  nix.settings.experimental-features = [ "nix-command" "flakes" ];
  ```

  O, solo para un comando:

  ```bash
  sudo NIX_CONFIG="experimental-features = nix-command flakes" nixos-rebuild switch --flake .
  ```

  Si no usas flakes, mira [Sin flakes](#sin-flakes).

## Primeros pasos

Añade el flake al `flake.nix` de tu sistema:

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
    nixosConfigurations.mi-equipo = nixpkgs.lib.nixosSystem {
      modules = [
        ./configuration.nix
        niri-accessible.nixosModules.default
        {
          niri-accessible.desktop = {
            enable = true;
            keyboardLayout = "es";
            speechLanguage = "es";
            lockMessage = "Pantalla bloqueada. Escribe tu contraseña.";
          };
          niri-accessible.consoleSpeech = {
            enable = true;
            voice = "es";
          };
        }
      ];
    };
  };
}
```

Reconstruye, desde la carpeta donde está tu `flake.nix`:

```bash
sudo nixos-rebuild switch --flake .#mi-equipo
```

(`.#mi-equipo` es el nombre en `nixosConfigurations`; si coincide con el
nombre de la máquina, basta con `.`.) Después entra en la consola de texto y
arranca Niri con:

```bash
niri-session
```

Suena el aviso de inicio y luego habla Orca. Niri solo ofrece accesibilidad
cuando se ejecuta como sesión completa, así que arráncalo con `niri-session`
(o con un gestor de inicio de sesión), no con `niri`.

En una máquina virtual, activa la aceleración 3D: Niri la necesita.

### Actualizar

```bash
nix flake update niri-accessible
sudo nixos-rebuild switch --flake .#mi-equipo
```

`nix flake update` a secas actualiza todas las entradas, nixpkgs incluido.
Nix guarda una hora cuál es la última versión en GitHub; si una
actualización no trae un cambio publicado hace unos minutos, añade
`--option tarball-ttl 0`.

### Sin flakes

Los módulos no dependen del flake: solo usan tu `pkgs`. En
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

y reconstruye con `sudo nixos-rebuild switch`. Así siempre coge la última
versión; Nix guarda la descarga una hora, y
`sudo nixos-rebuild switch --option tarball-ttl 0` la vuelve a descargar.

## Opciones

### `niri-accessible.desktop`

| Opción | Por defecto | Qué hace |
|---|---|---|
| `enable` | `false` | El escritorio Niri accesible |
| `keyboardLayout` | `"us"` | Distribución de teclado (XKB) |
| `speechLanguage` | `"en"` | Idioma por defecto de speech-dispatcher, para los programas que no eligen uno (Orca elige el suyo) |
| `lockOnSuspend` | `true` | Bloquear con physlock al suspender e hibernar |
| `lockMessage` | `"Screen locked. Type your password."` | Texto que se muestra, y se lee, al bloquear |
| `disableTouchpad` | `false` | Desactivar el touchpad en Niri (ver "Conviene saber") |
| `textEditorDefault` | `true` | Pluma abre los archivos de texto, Markdown y configuración |

### `niri-accessible.consoleSpeech`

| Opción | Por defecto | Qué hace |
|---|---|---|
| `enable` | `false` | Voz en la consola de texto |
| `voice` | `"en"` | Voz de espeak-ng |
| `volume` | `9` | Volumen de speakup, de 0 a 9 |
| `sharePipewire` | `true` | Compartir la tarjeta de sonido entre espeakup y PipeWire (con un dmix de ALSA en `/etc/asound.conf`) |
| `soundCard` | `0` | Número de la tarjeta ALSA que se comparte (ver `/proc/asound/cards`) |
| `unmuteOnBoot` | `true` | Activar el sonido de las tarjetas al arrancar (80 %) |
| `bootSound` | `true` | Un sonido cuando el sistema termina de arrancar y está listo para iniciar sesión |
| `bootSoundFile` | el sonido "complete" de freedesktop | Archivo WAV para `bootSound` |

Los módulos también se pueden usar por separado:
`niri-accessible.nixosModules.desktop` y
`niri-accessible.nixosModules.console-speech`.

## Personalizar Niri

El módulo instala la configuración en `/etc/niri/`, que Niri usa cuando no
tienes un `~/.config/niri/config.kdl` propio. Para cambiar algo, crea ese
archivo. Su primera línea trae toda la configuración accesible, distribución
de teclado incluida:

```kdl
include "/etc/niri/config.kdl"
```

Después de esa línea, escribe solo lo que quieras cambiar: los ajustes y
atajos que van detrás sustituyen a los incluidos. Un ejemplo completo:

```kdl
include "/etc/niri/config.kdl"

binds {
    // Un atajo nuevo: Super+B abre Firefox
    Mod+B { spawn "firefox"; }

    // Cambiar uno existente: Super+T abre otra terminal.
    // Escribe las teclas exactamente como están en
    // /etc/niri/niri-accessible.kdl (allí, Mod+T) para que el tuyo lo sustituya.
    Mod+T { spawn "gnome-terminal"; }

    // Un atajo que ejecuta una orden de la shell
    Super+Alt+N { spawn-sh "notify-send \"$(date +%H:%M)\""; }
}

// Arrancar otro programa con la sesión
spawn-at-startup "thunderbird"

// Otra distribución de teclado, o dos (se cambia con Super+Espacio)
input {
    keyboard {
        xkb {
            layout "es,us"
            options "grp:win_space_toggle"
        }
    }
}
```

Conviene saber:

- **No hace falta reconstruir.** Niri recarga su configuración en cuanto
  guardas el archivo. Si hay un error, Niri lo dice (Orca lo lee) y sigue con
  la configuración anterior.
- **Para ver qué se puede cambiar**, lee `/etc/niri/niri-accessible.kdl`:
  están todos los atajos y ajustes, comentados (en inglés).
- **La lista de atajos que se revisa con flechas** (Super+Alt+H)
  muestra los de este proyecto, no los que añadas tú.
- **Los `include` necesitan Niri 25.11 o posterior.**
- Con tu propio `config.kdl`, la opción `keyboardLayout` sigue valiendo,
  porque la pone `/etc/niri/config.kdl`; si pones una distribución en tu
  archivo, la sustituye.

<!-- shortcuts:start -->
## Atajos de teclado

Super es la tecla de Windows. Super+Alt+H abre esta lista en un cuadro que se
recorre con las flechas. (Super+Mayúsculas+/ también, pero solo en teclados
con la barra en una tecla propia, como el inglés; en el español, que es
Mayúsculas+7, Niri no lo reconoce.)

### Programas

| Atajo | Qué hace |
|---|---|
| Super+T | Terminal (mate-terminal) |
| Super+E | Gestor de archivos (Caja) |
| Super+D | Lanzador de aplicaciones (xfce4-appfinder) |
| Super+Q | Cerrar la ventana |
| Alt+Tab | Cambiar de ventana por uso reciente (Niri dice el título; Super+Flechas es más rápido) |

### niri-accessible (Super+Alt)

| Atajo | Qué hace |
|---|---|
| Super+Alt+H | Esta lista de atajos (keyboard-shortcuts) |
| Super+Alt+S | Arrancar o parar Orca |
| Super+Alt+V | Devolver la voz a Orca si se queda mudo (restart-speech) |
| Super+Alt+R | Panel de red (network-panel) |
| Super+Alt+W | Dispositivos Bluetooth (blueman; si no hay Bluetooth, lo dice) (bluetooth-manager) |
| Super+Alt+B | Decir el estado de la batería (battery-status) |
| Super+Alt+A | Menú de apagado: apagar, reiniciar, suspender, cerrar sesión (power-menu) |
| Super+Alt+L | Bloquear la pantalla (physlock; la contraseña se pide en una consola de texto) |
| Super+Alt+M | Silenciar o quitar el silencio, y decirlo (volume-control) |
| Super+Alt+P | Ajustes de sonido: salidas, micrófonos y programas (pavucontrol) |

### Sesión

| Atajo | Qué hace |
|---|---|
| Super+Mayúsculas+E o Ctrl+Alt+Supr | Cerrar la sesión de Niri (pide confirmación) |
| Super+Mayúsculas+P | Apagar la pantalla (sin bloquear) |
| Super+Escape | Desactivar o reactivar los atajos de Niri (para programas que necesitan esas teclas, como un escritorio remoto) |

### Ventanas y escritorios

Niri pone cada ventana nueva en su propia columna, las columnas una al lado
de otra, y tiene varios escritorios uno debajo de otro. En una columna caben
varias ventanas **apiladas** una encima de otra: junta lo que va junto (dos
terminales en una columna, el navegador en otra) y con Super+Flecha
izquierda / derecha saltas entre grupos y con Super+Flecha arriba / abajo te
mueves dentro de uno. Moverse así es instantáneo, más rápido que Alt+Tab con
algunos programas (Firefox, Thunderbird).

| Atajo | Qué hace |
|---|---|
| Super+Flecha izquierda / derecha | Columna de al lado |
| Super+Flecha arriba / abajo | Ventana de arriba o de abajo en la misma columna |
| Super+Coma | Apilar debajo de la actual la ventana de la columna de la derecha |
| Super+Punto | Sacar de la columna la ventana de abajo a una columna propia |
| Super+W | Ver la columna como pestañas (una ventana cada vez, la columna entera; Super+Flecha arriba / abajo cambian de pestaña) |
| Super+Ctrl+Flecha izquierda / derecha | Mover la columna a la izquierda o a la derecha |
| Super+Ctrl+Flecha arriba / abajo | Mover la ventana arriba o abajo dentro de su columna |
| Super+Inicio / Fin | Primera o última columna |
| Super+1 … 9 | Escritorio 1 … 9 (Niri dice el número) |
| Super+Ctrl+1 … 9 | Llevar la ventana al escritorio 1 … 9 |
| Super+AvPág / RePág | Escritorio siguiente o anterior |
| Super+F | Maximizar la columna |
| Super+Mayúsculas+F | Pantalla completa |
| Super+V | Ventana flotante o en columna |
| Super+O | Vista general (Niri avisa al abrirla) |

### Teclas especiales

| Atajo | Qué hace |
|---|---|
| Teclas de volumen y silencio | Volumen del escritorio, y decirlo (no afecta a la voz de la consola) |
| Tecla de silenciar el micrófono | Silenciar o activar el micrófono, y decirlo |
| Teclas de reproducción | Reproducir, pausar, anterior, siguiente |
| Teclas de brillo | Brillo de la pantalla |
| Impr Pant / Alt+Impr Pant | Captura de la pantalla entera / de la ventana, guardada en `~/Pictures/Screenshots` y copiada al portapapeles |

### En el gestor de archivos (Caja)

| Atajo | Qué hace |
|---|---|
| Ctrl+L | Escribir una ruta (también smb://servidor o sftp://servidor) |
| F2 | Renombrar |
| Supr / Mayúsculas+Supr | A la papelera / borrar del todo |
| Alt+Arriba | Carpeta superior |
| Ctrl+H | Mostrar u ocultar archivos ocultos |
| F6 | Saltar entre el panel de carpetas y la lista |
<!-- shortcuts:end -->

## Conviene saber

- **Los dos sonidos:** uno cuando el sistema termina de arrancar (ya puedes
  iniciar sesión) y otro cuando Niri termina de arrancar. Para quitar el del
  arranque del sistema:

  ```nix
  niri-accessible.consoleSpeech.bootSound = false;
  ```

  Para usar otro sonido, indica un archivo WAV:
  `niri-accessible.consoleSpeech.bootSoundFile = ./mi-sonido.wav;`

- **Si Orca se queda mudo:** Super+Alt+V, o `restart-speech` en una terminal
  (también funciona por SSH). `restart-speech --all` reinicia también
  PipeWire, para cuando no suena nada de nada.
- **Copiar la salida de un comando:** `comando | wl-copy` (con errores:
  `comando 2>&1 | wl-copy`), y se pega con Ctrl+V. Para una línea suelta,
  Orca puede copiar lo que hay bajo la revisión plana: asigna un atajo a
  "Copia el contenido bajo la revisión plana al portapapeles" en las
  preferencias de Orca.
- **¿Se te ha pasado una notificación?** Orca guarda un historial, pero sus
  órdenes vienen sin atajo. En las preferencias de Orca (Orca+Espacio),
  pestaña de atajos, asigna teclas a "Presentar el último mensaje de
  notificación" y "Presentar la lista de todos los mensajes de
  notificación". En la lista, Arriba y Abajo para moverte, Escape para salir.
- **Aplicaciones Electron** (Discord, Bitwarden...): si Orca no las lee,
  lánzalas con `--force-renderer-accessibility`.
- **Emparejar cascos Bluetooth (Super+Alt+W):** en blueman, abre el menú
  del dispositivo (tecla de menú o Mayús+F10) y elige **Configurar…**:
  empareja, lo marca como de confianza y lo conecta de una vez. **Emparejar**
  a secas no lo marca como de confianza, así que ni se conecta ni se
  reconecta solo; se arregla desde el mismo menú con **De confianza** y
  **Conectar**. Algunos cascos solo se dejan ver en modo emparejamiento
  (normalmente, manteniendo pulsado su botón de Bluetooth).
- **Voz de la consola y Bluetooth:** la voz de la consola sale directamente
  por la tarjeta de sonido, así que no llega a los cascos Bluetooth. Orca sí.
- **No hay cortina de pantalla:** Niri no puede apagar la imagen mientras
  sigues trabajando, así que en sitios públicos la pantalla enseña lo que
  haces. Super+Mayúsculas+P la apaga.
- **Desactivar el touchpad:** si no lo usas, plantéate
  `niri-accessible.desktop.disableTouchpad = true;`. Apoyar la palma o la
  muñeca mientras escribes puede mover el puntero o hacer clic con un toque
  sin que te enteres, y algunas versiones de libinput fallan con ello: se cae
  la sesión entera (Niri, Orca, todo) en mitad de lo que escribes. Si te ha
  pasado, `coredumpctl info niri` muestra `tp_tap_handle_state` en libinput.
  El trackpoint, sus botones y los ratones externos siguen funcionando.
- **Atajos de Niri con símbolos y teclados no ingleses:** Niri busca el
  símbolo, no la tecla. Los que en tu teclado salen con Mayúsculas o AltGr
  pueden no funcionar: en el español, Super+[ y Super+] (meter o sacar la
  ventana de la columna de al lado) o Super+Mayúsculas+/. Para lo mismo están
  Super+Coma, Super+Punto y Super+Alt+H.
- **Las preferencias de Orca son tuyas:** este flake no las toca. Cámbialas en
  Orca (Orca+Espacio).

## Créditos

- [I38](https://git.stormux.org/storm/I38), de Storm Dragon: el panel de red
  está adaptado de su `network.py`, y el menú de apagado y la forma de
  gestionar las notificaciones siguen su ejemplo.
- La configuración por defecto de Niri, en la que se basa
  `niri/niri-accessible.kdl`.
- Los desarrolladores de AccessKit y de Niri, por el soporte de lectores de
  pantalla en Niri.

## Cómo contribuir

Las contribuciones son bienvenidas. Cada commit de una pull request tiene que
ir firmado (`git commit -s`), certificando el
[Developer Certificate of Origin](DCO): ver
[CONTRIBUTING.es.md](CONTRIBUTING.es.md).

## Licencia

GPL-3.0 o posterior. Ver [LICENSE](LICENSE).
