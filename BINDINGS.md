# Keybindings

**Super** is the key Hyprland sees as the logo modifier, typically **Windows** or **Command**. These are the bindings shipped by the repository. Local overrides and keyboard remappers can change the physical keys.

## Apps and desktop controls

| Shortcut | Action |
| --- | --- |
| Super+Enter | Open Ghostty |
| Super+Space or Super+D | Open the application launcher |
| Super+C | Open VS Code |
| Super+S | Open Spotify |
| Super+E | Open Files |
| Super+L | Lock the session |
| Super+Shift+E | Open the system menu |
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

## Quickshell and dock

| Control | Action |
| --- | --- |
| Super+F9 | Take a screenshot or start or stop recording |
| Super+F10 | Select a display mode with timed rollback |
| Alt+Tab or Alt+Shift+Tab | Cycle forward or backward and release Alt to focus |
| Escape | Close the active widget |
| Ubuntu icon | Open settings and session actions |
| Clock | Open the calendar |
| Bell | Open notification history, or right-click for Do Not Disturb |
| Tray | Open app menus or activate a tray app |
| Speaker | Adjust volume or select an output, or right-click to mute |
| Spotify title | Open controls, middle-click to play or pause, right-click for next track |
| Dock launcher | Open the same launcher as Super+Space |

## Optional scrolling layout

Run `bash enable-scrolling.sh` from a Hyprland 0.53.3 session to add the official scrolling plugin. With the existing OmniWM Toshy keymap, run the same installer with `--toshy` to use physical Control+Option. New columns use 85% of the display width. Super+Left/Right and the OmniWM Option+Left/Right shortcuts focus the adjacent column and stop at the ends.

| Shortcut | Action |
| --- | --- |
| Option+Shift+Minus or Ctrl+Alt+Minus | Narrow the focused column by 10% of the display width |
| Option+Shift+Plus or Ctrl+Alt+Equals | Widen the focused column by 10% of the display width |
| Ctrl+Alt+Shift+Equals | Reset the focused column to 85% of the display width |

To set an exact width of 70% from a terminal, run `hyprctl dispatch layoutmsg 'colresize 0.70'`. Width changes apply to the whole column if windows are stacked together. To resize a floating window, use Super+right mouse drag.

With the OmniWM Toshy keymap, Option+Shift+Left/Right moves the focused window horizontally and can split it out of a vertical stack.
