<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/keyboard-dark.svg">
  <img src="./assets/keyboard-light.svg" width="100%" alt="A Sofle split keyboard typing: Sofle keymap. nice!nano &amp; nice!view.">
</picture>

[ZMK](https://zmk.dev) config for a wireless Sofle with nice!nano v2 controllers and nice!view displays running a custom [moon status screen](./boards/shields/nice_view_moon). ZMK Studio is enabled on the left half.

## Layers

| Layer | Hold | What's on it |
| :-- | :-- | :-- |
| Mac | | QWERTY |
| Win | Toggle with Adjust + Backspace | Same as Mac, with the Windows screenshot shortcut |
| Lower | Left thumb | F-keys, numbers and symbols |
| Raise | Right thumb | Arrows, page up and down, word and line jumps, undo, cut, copy, paste, media keys, Bluetooth profiles |
| Raise win | Right thumb, in Windows mode | Windows versions of the Raise shortcuts |
| Adjust | Both thumbs | Bluetooth profiles, external power, Ctrl+Alt+Gui letter shortcuts, Windows mode toggle and bootloader |

The keyboard starts in Mac mode. The logo in the moon on the left display shows the mode, and the name below it shows the active layer.

The left encoder controls volume and mutes when pressed. The right one controls brightness and plays or pauses when pressed. While Raise is held, it pages up and down.

The full keymap is in [`config/sofle.keymap`](./config/sofle.keymap).
