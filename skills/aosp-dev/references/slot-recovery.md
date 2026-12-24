# Slot Repair, Wiping & Sideload (Virtual A/B)

Goal: a phone that can still reach recovery or bootloader fastboot after every
single step. Read the state first and change nothing until it is explained.

## 1. Read the State

```sh
fastboot getvar current-slot
fastboot getvar is-userspace              # yes = fastbootd
fastboot getvar snapshot-update-status
fastboot getvar slot-successful:a         # also :b, slot-unbootable:a, :b
fastboot getvar partition-size:system_a   # also _b, vendor, product
```

- **An empty inactive slot is normal.** After the merge only the running slot
  keeps its logical partitions. Compare their sum with `super` before calling a
  slot broken.
- `slot-successful: no` on the running slot has several causes. Read recovery logs
  before blaming the slot.
- Never `set_active` a slot whose logical partitions are missing or 0 bytes.

## 2. What May Be Written

| Partitions | Rule |
|---|---|
| `boot`, `init_boot`, `vendor_boot`, `dtbo`, `recovery`, `vbmeta*` | Overwrite with images from one build on both slots. Do not erase |
| `super` | `fastboot wipe-super super_empty.img`, only when a full zip is ready. Removes both systems and every `_cow` |
| `userdata`, `metadata` | Factory reset. `metadata` holds the keys to `userdata`. Explicit consent only |
| `xbl*`, `abl`, `uefi*`, `tz`, `hyp`, `devcfg`, `ddr`, `cdt` | Leave to the full OTA. A bad write can end fastboot itself |
| `modemst1`, `modemst2`, `fsg`, `fsc`, `persist`, `frp`, `devinfo`, vendor reserve | Never. IMEI, calibration and lock state cannot be rebuilt |

- With `BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE := true`, recovery takes its
  kernel from `boot`. Erasing `boot` kills recovery and fastbootd.
- Keep kernel, `vendor_boot` and `recovery` from the same build, or modules such
  as touch may not load.
- Get matching images with `ota_extractor --payload payload.bin --output_dir DIR
  --partitions boot,init_boot`. Check size and `ANDROID!` magic before flashing.

## 3. Order

1. **Copy a zip that has booted out of `out/` before the next build.** Dated zips
   there can be hard links to one file, so a new build replaces the old one too.
2. Write the boot images on both slots, then wipe `super` if it was asked for.
3. Read sizes and `current-slot` back.
4. Boot recovery and `adb sideload` the full zip. The host may stop near 47 %;
   the phone's own message decides.
5. Reboot, let the merge finish, and flash nothing before that.

Patched root images are replaced by this; tell the owner.

## 4. Bootloader Locking

Do not lock with `--flags 3`, public AVB test keys, or an unproven custom key slot
(`avb_custom_key`). Locking and unlocking normally wipe the data. An own key gives
a yellow state, not green, so it is no Play Integrity fix.
