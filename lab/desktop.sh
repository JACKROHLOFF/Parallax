#!/bin/bash
# desktop.sh start|stop: a hidden desktop the size of the MacBook's screen, so tests don't touch your windows or sound
. "$(dirname "$0")/env.sh"
stop() {
  if [[ -f $DEVDIR/desktop.env ]]; then
    "$DARLING/bin/darling" shutdown > /dev/null 2>&1
    kill $DESKTOP_JOBS 2> /dev/null
    [[ -n $DESKTOP_SOUND ]] && pactl unload-module "$DESKTOP_SOUND" 2> /dev/null
    rm -f "$DEVDIR/desktop.env" "$DEVDIR/input"
  fi
}
case ${1:-} in
  stop) stop ;;
  start)
    stop
    cat > "$DEVDIR/sway.conf" << CONF
output HEADLESS-1 resolution 3456x2234@60Hz scale 2
output * bg #dfe8ef solid_color
default_border none
focus_on_window_activation focus
for_window [app_id=".*"] floating enable
xwayland disable
exec echo "\$WAYLAND_DISPLAY" > $DEVDIR/display
CONF
    rm -f "$DEVDIR/display" "$DEVDIR/input"
    render=()
    compgen -G "/dev/dri/renderD*" > /dev/null || render=(WLR_RENDERER=pixman)
    SWAYSOCK=$(mktemp -u "$XDG_RUNTIME_DIR/lab.XXXX.sock")
    env -u WAYLAND_DISPLAY -u DISPLAY WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 SWAYSOCK="$SWAYSOCK" "${render[@]}" \
      setsid sway -c "$DEVDIR/sway.conf" > "$DEVDIR/sway.log" 2>&1 &
    sway=$!
    for ((i = 0; i < 50; i++)); do [[ -s $DEVDIR/display ]] && break; sleep 0.2; done
    [[ -s $DEVDIR/display ]] || { echo "The hidden desktop didn't start: $DEVDIR/sway.log" >&2; exit 1; }
    WAYLAND_DISPLAY=$(< "$DEVDIR/display")
    export WAYLAND_DISPLAY
    mkfifo "$DEVDIR/input"
    setsid sleep infinity > "$DEVDIR/input" &
    hold=$!
    setsid lab-input < "$DEVDIR/input" > "$DEVDIR/input.log" 2>&1 &
    input=$!
    sound=$(pactl load-module module-null-sink sink_name=darling_dev 2> /dev/null)
    printf 'export WAYLAND_DISPLAY=%q SWAYSOCK=%q\nunset DISPLAY\nDESKTOP_JOBS="%s %s %s" DESKTOP_SOUND=%s\n' \
      "$WAYLAND_DISPLAY" "$SWAYSOCK" "$input" "$hold" "$sway" "$sound" > "$DEVDIR/desktop.env"
    echo "size 1728 1117" > "$DEVDIR/input"
    echo "The hidden desktop is $WAYLAND_DISPLAY."
    ;;
  *) echo "desktop.sh start|stop" >&2; exit 2 ;;
esac
