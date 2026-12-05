# Boot animation

The format contract is `frameworks/base/cmds/bootanimation/` (`FORMAT.md`,
`BootAnimation.cpp`) on the target branch. Read it there rather than from memory.

## Package and install

- Find what actually installs the zip: the product's boot animation variable or copy
  rule versus vendor modules or `soong_config` switches that install another one.
  Disabling a shared module can also drop the product's own zip. Confirm with the hash
  of the file on the device.
- Store entries uncompressed (`zip -0`), end `desc.txt` with a newline, and size frames
  to the panel resolution; wider frames clip.
- `p` parts stop when boot completes; a `c` part plays to its end. A count of 0 loops
  until boot completes. End the final part on a black frame.

## Loop and seams

- Make the loop part a whole number of source cycles. Measure the last-to-first frame
  difference; it should fall within the range of neighbouring-frame differences.
- The loop is cut at whatever frame is showing, so expect a small jump into the outro.
- Keep palette and typography identical across parts to avoid boundary pops.

## Rendering

- Prototype a few frames and look at them (contact sheet) before a full render.
- Size versus quality: unless the user or a partition limit sets a budget, prefer full
  quality and label any size target you chose yourself. Keep the raw frames so a
  different trade-off is a re-encode, not a re-render.
- Palette quantisation controls size; re-quantise or recolour existing frames for
  small changes.
- Keep the renderer and the font licence next to the zip so it is reproducible.
  Resolve paths from the script's location, not an inherited `ANDROID_BUILD_TOP`.

For playback smoothness on the device, see `performance-tuning.md`.
