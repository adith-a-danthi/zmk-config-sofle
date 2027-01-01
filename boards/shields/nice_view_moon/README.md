# nice!view moon

A status screen for split keyboards with nice!view displays: night waves under a full moon.

| Left (central) | Right (peripheral) |
| :-- | :-- |
| Mac or Windows logo in the moon | Battery percentage in the moon, which goes dark when it's low |
| Bluetooth, Bluetooth not connected or USB | Link to the left half |
| Battery, with a bolt on USB power | Bolt on USB power |
| Active layer and Bluetooth profile | |

Nothing is animated, and the panel is only redrawn when something on it changes.

## Usage

Use it in place of `nice_view` in `build.yaml`:

```yaml
shield: sofle_left nice_view_adapter nice_view_moon
```

| Setting | Default | |
| :-- | :-- | :-- |
| `CONFIG_NICE_VIEW_MOON_WINDOWS_LAYER` | `-1` | Layer that shows the Windows logo while it's active. `-1` always shows the Mac logo |
| `CONFIG_NICE_VIEW_MOON_LOW_BATTERY` | `20` | Battery percentage at which the moon goes dark |
| `CONFIG_NICE_VIEW_MOON_LIGHT` | `n` | Draw dark on a light background |

Layer names up to six characters use the large font. Longer ones use the small font and are cut off after eleven.

## Credits

Based on ZMK's [nice!view shield](https://github.com/zmkfirmware/zmk/tree/main/app/boards/shields/nice_view). License notices are in the [LICENSE](../../../LICENSE) file.
