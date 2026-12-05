# GTK widgets for Waybar

Waybar remains the desktop bar. The standalone GTK 4 notification history panel opens from the bar. It uses the Waybar GitHub Dark palette, Inter, and
the GTK icon theme. Mako supplies notification history and continues to show
toasts. Left-click the Waybar bell to toggle the GTK panel. Right-click continues to
toggle Mako’s Do Not Disturb mode. Opening the panel leaves keyboard focus
in the current app. Click inside the panel before using Tab or Escape.

Click an active notification to run its default app action when supplied. For
other notifications the panel opens the sender’s installed desktop entry when
it can identify one. Mako history does not preserve the original actionable
target, so archived entries can reopen the app but may not reopen the exact
message or document.

## Preview notification history

The preview uses Ubuntu’s `python3-gi`, `gir1.2-gtk-4.0`,
`libgtk4-layer-shell0`, and `gir1.2-gtk4layershell-1.0`. Set
`GI_TYPELIB_PATH` to the extracted typelib directory when testing with an
isolated copy of the Layer Shell binding.

From this directory, launch a fixture on the output under the pointer.

```bash
./preview --fixture --inherit-notification-layer --seconds 60
```

Omit `--fixture` to read live Mako history. In that mode, DND, dismiss, and
actions affect active notifications in Mako. Dismissing an archived entry removes it from the centre and the pending count. Use `--output eDP-1` or `--output HDMI-A-1` to select an output.
Supply `--anchor-x` as a logical pixel coordinate measured from the left of
that output. The visual preview defaults to a point near the right edge.

For visual review, `--inherit-notification-layer` uses the existing
`notifications` blur rule and compositor layer fade. The default namespace is
`desktop-widget-notification-preview`. A separate rule for that namespace is in
`preview-layer.conf` for later integration. The prototype reserves no screen
space.

Review the backdrop on both displays, verify Escape and outside-click
dismissal, and test the fade in and out by eye. Check placement against the actual button bounds on each display.

## Preview the Ubuntu menu

```bash
./preview-ubuntu --fixture --output eDP-1 --seconds 60
```

The fixture simulates system actions and lists sample windows. The preview
opens at the left of the chosen display, below Waybar, and uses the existing
blur and fade. The Waybar Ubuntu button toggles the GTK menu. If it fails to start, Waybar opens the original power menu.

Settings opens Ubuntu’s GNOME Control Center in live mode. Log out, Restart,
Power off, and Force Quit ask for confirmation. Force Quit rechecks the
selected Hyprland window and its process before dispatching the command.
The panel leaves keyboard focus in the current app until clicked inside.

## Preview the window switcher

```bash
./preview-window-switcher --fixture --output eDP-1 --seconds 60
```

Omit `--fixture` to list and focus real windows. The switcher keeps the
existing order by output, workspace, and app name, with the current window
marked. The popup centers on the selected display and puts keyboard focus in
Search immediately. Enter selects the highlighted or first matching window.
Escape or clicking anywhere outside it dismisses the switcher.

The Waybar window button opens the GTK switcher and falls back to the original
menu if it cannot start. The switcher reserves no screen space.

Alt+Tab opens the same switcher in app mode on the focused display. Keep Alt
held and tap Tab to advance through apps in recent-use order. Alt+Shift+Tab
goes backward. Release Alt to select the highlighted app, or press Escape to
cancel. The Waybar button continues to show every open window.

## Preview the app launcher

```bash
./preview-app-launcher --fixture --seconds 60
```

Omit `--fixture` to search and launch installed desktop apps. Type to filter,
use the arrow keys to select, and press Enter to launch. Escape or an outside
click dismisses the launcher. Super+D opens the GTK launcher on the focused
display. If it cannot start, the shortcut opens Fuzzel.

## Preview Change Display Type

```bash
./preview-display-mode --fixture --seconds 60
```

The fixture shows Extend, Internal only, External only, and Duplicate, and
simulates the confirmation. The live preview uses the existing local display
mode script for a built-in display and one external display, with a 15-second rollback and external-display recovery. Escape or an outside click at confirmation
reverts the change.

Super+F10 opens the GTK menu.

## Preview Caffeinate

```bash
./preview-caffeinate --fixture --seconds 60
```

The menu offers Off, 15 minutes, 30 minutes, 1 hour, and Until turned off.
The fixture simulates state and expiry. Omit `--fixture` to acquire a logind
idle inhibitor respected by Hypridle. The inhibitor stays active after the
menu closes and is released on expiry or when switched Off. Manual lock
and suspend remain available.

The Waybar coffee button opens this menu. Its icon changes color while
Caffeinate is active.

## Audio, Calendar, and Spotify

Left-click Waybar's audio control for volume, mute, output selection, and the
sound mixer. Right-click still toggles mute. Click the clock for the monthly
calendar with ISO weeks, previous and next month, and Today.

Click the centred media control to open Spotify beneath it. The widget prefers Spotify and can
use another MPRIS player. Mini puts playback controls beside the track.
Compact adds seeking, shuffle, and repeat. Large adds bigger artwork, player
volume, and output selection for matching active streams. Waybar keeps its
middle-click, right-click, and scroll actions. Audio and Spotify fall back to
the original menus if the GTK launcher fails.

## Tray, Wi-Fi, and Capture

Tray opens the registered StatusNotifier applications while the native Waybar
host stays hidden. Wi-Fi has a separate connection summary, radio switch, and
button to open GNOME Wi-Fi Settings.

Capture opens from Waybar or Super+F9. Choose Screenshot or Record, then a
Display, Window, or Selection. The picker uses the same screenshot and
recording backend as the regular capture script.

## Outside-click dismissal

Click anywhere outside an open widget to dismiss it, including on another
connected display. That click closes the widget and is absorbed. Click again
to interact with what was behind the widget. The dismiss area takes no
keyboard focus and reserves no screen space.

## Opening latency

Waybar starts each widget on its first click. After closing, a widget stays
idle for up to five minutes. A repeat click calls it over the session bus
without starting GTK again. The Waybar launchers use Cairo for the widget
contents. Hyprland still provides the blur and fade.

## Development order

1. Notification history and Mako toast styling
2. Ubuntu menu
3. Window switcher
4. Workspaces
5. Cmd+Space app menu and Change Display Type menu
6. Caffeinate menu and audio controls
7. Calendar
8. Spotify
