# Keybindings

**Super** is the key Hyprland sees as the logo modifier, typically **Windows** or **Command**. These are the bindings shipped by the repository. Local overrides and keyboard remappers can change the physical keys.

## Apps and desktop controls

| Shortcut | Action |
| --- | --- |
| Super+Enter | Open Ghostty |
| Super+Space or Super+D | Open Fuzzel |
| Super+C | Open VS Code |
| Super+S | Open Spotify |
| Super+E | Open Files |
| Super+L | Lock the session |
| Super+Shift+E | Open the power menu |
| Super+Shift+V | Browse clipboard history |
| Super+Shift+Tab | Search and focus windows across monitors and workspaces |
| Print or Super+Shift+S | Select an area and copy a screenshot |

## Windows and workspaces

| Shortcut | Action |
| --- | --- |
| Super+Q | Close the focused window |
| Option+Shift+F (Alt+Shift+F) | Toggle floating for the focused window |
| Option+Shift+H (Alt+Shift+H) | Send the focused window to the hidden workspace |
| Super+Shift+H | Show or dismiss the hidden workspace |
| Super+F | Toggle fullscreen |
| Super+V | Toggle floating |
| Super+Left / Right / Up / Down | Focus a window in that direction |
| Super+Left mouse drag | Move a window |
| Super+Right mouse drag | Resize a window |
| Super+1 through Super+9 | Switch to that workspace |
| Super+Shift+1 through Super+Shift+9 | Move the focused window to that workspace and follow it |

## Media keys

| Key | Action |
| --- | --- |
| Play/Pause | Toggle Spotify playback |
| Next track | Skip to the next Spotify track |
| Previous track | Go to the previous Spotify track |
| Volume Up / Down | Change output volume by 5 percentage points |
| Mute | Toggle output mute |

## Waybar and dock

The Ubuntu menu has a **Reload Hyprland** action. It reloads the config inside the current session.

Left-click the focused window title to open its window menu. Middle-click to close that window. Right-click to open the window switcher. Both bars show the same focused window title.

Click the moon near the clock to pause or resume Night Light. At Hyprland login, wlsunset starts in scheduled mode and uses the reference city for the system timezone to calculate sunrise and sunset.

The left cluster starts with the Ubuntu power menu, then the window picker and workspaces.

| Control | Action |
| --- | --- |
| Workspace number | Switch to that workspace |
| Window picker | Search open windows |
| Tray | Open Wi-Fi, Bluetooth, or a running app's tray menu |
| Mail | Open or focus Thunderbird |
| Volume | Left-click to switch output or open the mixer. Right-click to mute |
| Coffee cup | Toggle Caffeinate. Amber means idle locking is paused |
| Clipboard | Left-click for history. Right-click to clear it with confirmation |
| Spotify track | Left-click for playback, shuffle and repeat. Middle-click to play or pause, right-click for next, scroll to seek by 10 seconds |
| Capture | Screenshot or silently record a display, focused window region, or selection. Click **Rec** to stop |
| Notifications | Left-click for active and recent notifications. Right-click to toggle Do Not Disturb |
| Clock | Hover to see the calendar |
| Power | Open Lock, Suspend, Log out, Restart, and Power off |
| Bottom center edge | Reveal the auto-hiding dock |

## Optional scrolling layout

Run `bash enable-scrolling.sh` from a Hyprland 0.53.3 session to add the official scrolling plugin. With the existing OmniWM Toshy keymap, run the same installer with `--toshy` to use physical Control+Option. New columns use 85% of the display width. Super+Left/Right and the OmniWM Option+Left/Right shortcuts focus the adjacent column and stop at the ends.

| Shortcut | Action |
| --- | --- |
| Option+Shift+Minus or Ctrl+Alt+Minus | Narrow the focused column by 10% of the display width |
| Option+Shift+Plus or Ctrl+Alt+Equals | Widen the focused column by 10% of the display width |
| Ctrl+Alt+Shift+Equals | Reset the focused column to 85% of the display width |

To set an exact width of 70% from a terminal, run `hyprctl dispatch layoutmsg 'colresize 0.70'`. Width changes apply to the whole column if windows are stacked together. To resize a floating window, use Super+right mouse drag.

With the OmniWM Toshy keymap, Option+Shift+Left/Right moves the focused window horizontally and can split it out of a vertical stack.

## Waybar widgets

| Shortcut | Action |
| --- | --- |
| Super+D | Open the GTK app launcher |
| Alt+Tab / Alt+Shift+Tab | Cycle apps in the centred switcher, then release Alt to select |
| Super+F9 | Open Screenshot and Record controls |
| Super+F10 | Open display mode controls for one built-in and one external display |

Toshy mappings can forward Cmd+Space to Super+D, Cmd+Tab to Alt+Tab,
and Cmd+Shift+5 to Super+F9. Configure those mappings per machine.
