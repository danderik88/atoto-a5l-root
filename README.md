# ATOTO A5L root guide (MT8163)

Unofficial, tested guide to rooting the **ATOTO A5L** Android head unit with
**Magisk**, using only free tools (`mtkclient` + `Magisk`) and the MediaTek
preloader.

> **Disclaimer.** Not affiliated with, or endorsed by, ATOTO, HCN or Digiland.
> Rooting modifies your unit, voids its commercial warranty and can brick it.
> The procedure below is verified on **one unit, one firmware build** (details
> below). If your images do not match the checksums, stop: do not flash.
> You proceed entirely at your own risk.
>
> Modifying a device you own and publishing a technical guide is legal in the
> EU. This repository contains **no proprietary firmware, no APKs and no
> dumps**; the scripts only work on images you dump from your own unit.

## Verified on

| | |
|---|---|
| Brand / model | ATOTO A5L (ATOTO is only the brand; the firmware is HCN on a Digiland DL1023 base) |
| Board | ALPS `tb8163p3_bsp`, model `AJ002-OB` (AJ002-MB-VER1.6) |
| SoC / OS | MediaTek MT8163, Android 9 (API 28, 32-bit userspace), kernel 4.9.117+ |
| Build tested | `DS_2024.09.20.16_3_2226` |
| MCU (not touched) | `CVD1810-WJ_24.09.19_399` (CMS8S6990) |

Same MT8163 platform as the Digiland DL1023 and Junsun V1/V1 Pro, but the
images are **not** interchangeable: use only your own unit's stock images.

## How it works

1. **Fake-unlock `lk` (little kernel bootloader).** The preloader is not
   verified (`SBC/SLA/DAA` off), so a patched `lk` is loaded. Two small
   Thumb-2 patches make `lk` report the device as unlocked and force
   `ALLOW_VERIFICATION_ERROR` in AVB. No OEM key is needed.
2. **Magisk-patched `recovery`.** This unit's `boot.img` has no ramdisk
   (`ramdisk_size=0`), so Magisk patches **`recovery`** in Recovery Mode.
3. **BCB in `para`.** The GPT has no `misc` partition; `lk` reads the
   bootloader message from `para`. Writing `command="boot-recovery"` there
   makes every boot pass through the Magisk-patched recovery, so root is
   active on every boot.

Nothing else is flashed. `preloader`/`boot1`, `seccfg`, `vbmeta`, `boot`,
`nvram`, `persist`, `proinfo`, `tee1/2` and the MCU are left untouched.

## Requirements (bill of materials)

| Part | Qty | Notes | Link |
|---|---|---|---|
| Linux host with Python 3 | 1 | Any x86_64/ARM Linux PC; tested on a Raspberry Pi 3B with `mtkclient` tuned (4 KB usbread, 64 KB packetsize, 80 ms timeout) | [mtkclient](https://github.com/bkerler/mtkclient) |
| USB cable to the radio's rear **4-pin USB connector** | 1 | Use the 4-pin connector (BROM/preloader), **not** the USB-A host ports. Some USB-A-to-USB-A cables do not carry 5 V. | check the connector of your unit |
| Powered USB hub with per-port power switching | 1 | Optional with a PC (unplug the USB cable instead). Needed on our single-board setup to leave DA mode | [uhubctl](https://github.com/mvp/uhubctl) |
| Way to power-cycle the radio | 1 | Smart plug or 12 V switch; radio must be completely off 45-65 s between attempts | any |
| Storage for the backup | 1 | 32 GB or more (userdata alone was ~27 GB) | any |
| Magisk Manager APK | 1 | Official release, v31.1 tested | [Magisk releases](https://github.com/topjohnwu/Magisk/releases) |

## Safety rules

- **Full backup first**, and verify every file's SHA-256 before writing
  anything.
- Only write `lk`, `lk2`, `recovery` and `para`, exactly as described here.
- Never flash `preloader`/`boot1`, `seccfg`, `nvram`, `nvrom`, `proinfo`,
  `persist`, `protect1/2`, `secro`, `tee1/2`, or the MCU. Never erase
  partitions (`mtk e`), especially on `userdata`.
- The preloader has a ~5 minute watchdog: keep long operations short or split
  them into resumed sessions.
- `scripts/patch_lk.py` refuses any image that is not the exact stock `lk`
  from the tested build (size 393216, SHA-256 `29accd52...`). Do not bypass
  this check.

## Step 0 - Enter preloader and back up

Preloader mode only lasts ~2.5 s at power-on, so start `mtkclient` first and
wait for USB ID `0e8d:2000`:

```bash
cd ~/mtkclient
./venv/bin/python mtk.py printgpt
```

At the same time:

1. Power the radio completely off for 45-65 s.
2. Connect the USB cable to the rear 4-pin connector.
3. Start the `mtk.py` command (it waits in a loop for `0e8d:2000`).
4. Power the radio on. The preloader appears for ~2.5 s and `mtk.py` connects.

### Back up (mandatory)

Dump every partition from `printgpt`, at least `boot`, `recovery`, `vbmeta`,
`lk`, `lk2`, `para`, `seccfg`, `logo`, with one command per partition, for
example:

```bash
./venv/bin/python mtk.py r lk backup/lk.img
```

Each read needs the radio to come up into preloader: power-cycle it and
relaunch the command for the next partition. Store `backup/` somewhere safe
and record SHA-256 sums. Also dump the other GPT partitions if you can;
`userdata` (~27 GB) is optional but useful for a full restore.
`preloader`/`boot1` are outside the GPT and must not be written.

To check system properties from Android, enable Developer options first:
Settings -> About, tap Build number 8 times; the password is today's date in
`YYYY.MM.DD` format (confirmed on the tested unit).

Reference SHA-256 for the tested build (check yours before continuing):

| Partition | Size | SHA-256 |
|---|---|---|
| `lk` / `lk2` (identical) | 393216 | `29accd52063f5b4ade2a54303bfb5ab3b7e5d4b8a96fb7b939d14c0392d2a78f` |
| `recovery` | 16 MiB | `e95f5592a714fa95ebfb8c3349bc4eabd2795b58f91ca89707a89458b056e21a` |
| `boot` | - | `57a224c942f9e48667acfbb7e699fd0fc2dedf3f7c82fdc4a080ac626b627171` |
| `para` (stock, all zeros) | 524288 | `07854d2fef297a06ba81685e660c332de36d5d18d546927d30daad6d7fda1541` |
| `vbmeta` | - | `18edbdea2a65317c9bfe4427a1f27e8923a9ab89d0ec03a7529abf243af0df83` |

### Leaving preloader / DA mode

After an `mtk.py` session, `mtk.py reset` alone may leave the SoC in DA mode
(USB ID `0e8d:2001`) and the radio will not boot. On our Pi setup, the power
relay alone did not reset it either because VBUS from the USB hub kept the
SoC alive. Cut **both** supplies for ~25-60 s:

```bash
sudo uhubctl -l 1-1 -p 4 -a off     # hub SMSC9514, port 4 = radio
# relay OFF 45-65 s, then:
sudo uhubctl -l 1-1 -p 4 -a on
# relay ON
```

On a PC, unplug the USB cable as well as cutting radio power. If a stuck
`mtk.py` process remains: `pkill -9 -x python3` (never `pkill -f mtk.py`, it
matches its own command line).

## Step 1 - Patch and flash `lk`

Patch your own stock `lk.img`:

```bash
python3 scripts/patch_lk.py backup/lk.img lk-patched.img
# optional: also silence the 5 s "Orange State" warning
python3 scripts/patch_lk.py backup/lk.img lk-patched.img --nobanner
```

Expected output hashes:

- `lk-patched.img`: `5231bd2e5cbe8a9dc7bd550053d43738e6989da5ad1e18c77b2fee1d5062f1ad`
- with `--nobanner`: `ef27f01db044c920031cf10fcadd37076959afbe077a0e1435959374826d78fe`

Flash `lk` and `lk2` (identical stock images) in one preloader session:

```bash
./venv/bin/python mtk.py w lk,lk2 lk-patched.img,lk-patched.img
```

Read them back (`mtk.py r lk ...`) and compare SHA-256 with `lk-patched.img`.
Leave DA with a full power cycle (see above) and let the radio boot. Check:

```
ro.boot.verifiedbootstate=orange
ro.boot.flash.locked=0
ro.boot.vbmeta.device_state=unlocked
ro.boot.veritymode=enforcing
sys.oem_unlock_allowed=1
```

If `lk` still boots but something is wrong, or the radio does not start at
all: the preloader is untouched. Power off, enter preloader again and write
the original `lk.img` and `lk2.img` back.

## Step 2 - Build a Magisk-patched recovery

Patch **your own** stock `recovery.img` with the official Magisk app
(Install -> Select and Patch a File, enable **Recovery Mode**, because
`boot.img` has no ramdisk). With Magisk v31.1 the result was:

- size 16 MiB, SHA-256
  `a72e186e8ad8ef8edc5fcfc9591f5df5823484751d98146e6941a104ce90e30f`
  (another Magisk version will give a different hash: that is fine).

Do **not** use pre-rooted images found online (for example Junsun MT8163
boot images): the kernel and AVB key do not match this unit.

On our unit the patch was produced with Magisk v31.1 `magiskboot` and the
official `boot_patch.sh` on Linux x86_64 (`RECOVERYMODE=true`); the Magisk
app's "Select and Patch a File" does the same step.

## Step 3 - Write `para` BCB and flash recovery

Create the `para` image with the boot-recovery BCB:

```bash
python3 scripts/make_para_bcb.py para-bcb.img
# sha256 6cbcf9c3046983cd4738c9c1caf52a2f0640e3b48e7ae3935bb2e494bbcc310e
```

It is 524288 zero bytes with `command = "boot-recovery"` at offset 0. Check
that your stock `para.img` is all zeros (SHA-256 `07854d2f...`) before
writing.

In preloader mode, write `recovery` and `para` (we did two sessions):

```bash
./venv/bin/python mtk.py w recovery magisk-patched-recovery.img
./venv/bin/python mtk.py w para para-bcb.img
```

Read both back and verify SHA-256. Full power cycle and boot the radio. The
boot now goes through the patched recovery into Android with Magisk active;
on the tested unit the BCB survived power cycles and Magisk stayed active on
every boot. First boot after the patch is slower than usual (~50 s on our
unit; the `--nobanner` lk patch saves the 5 s Orange State wait).

If the radio does not boot after writing `recovery`/`para`: the preloader is
still available. Enter preloader and restore `backup/recovery.img` and
`backup/para.img`, then power cycle.

## Step 4 - Magisk Manager and root grant

Install Magisk Manager (official APK). If ADB works on your unit,
`adb install Magisk.apk` is the easy way. On our unit ADB was not usable; we
installed it through the built-in updater (`com.hcn.appupdate`) serving the
APK from a local HTTP server after a temporary DNS override of
`www.hcn2000.com` on our own router (removed afterwards). Use whichever
method works for you.

To grant root: open Magisk Manager -> Superuser and add the app that needs
root. On our unit with Magisk v31.1 there was no on-screen prompt that could
be accepted remotely; the daemon grants root only when a row exists in
`/data/adb/magisk.db` (`policies` table, `policy=2`). The Superuser tab
creates it with one tap on the screen.

### Optional: headless grant without touch

This is what we used on a unit with no touch access. Add two files to the
recovery ramdisk under `overlay.d/` (Magisk injects `*.rc` files from
`overlay.d` into `init.rc`):

`overlay.d/a5l.rc`

```
on property:sys.boot_completed=1
    exec_background u:r:magisk:s0 0 0 -- /system/bin/sh /sbin/a5l.sh
```

`overlay.d/sbin/a5l.sh` (replace `10080` with your app's UID; find it with
`pm list packages -U <package>`):

```sh
#!/system/bin/sh
/sbin/magisk --sqlite "REPLACE INTO policies (uid, policy, until, logging, notification) VALUES (10080, 2, 0, 1, 1)"
```

Repack with `magiskboot unpack`, add the files, then `magiskboot repack`.
**Important:** delete the `kernel` file from the working directory before
`repack`, so `magiskboot` reuses the original compressed kernel. Recompressing
it produced two non-booting images on our unit; a normal boot takes ~50 s
when `kernel` is removed. After the first boot, verify root with
`su -c id` (`uid=0(root)`, context `u:r:magisk:s0`); the grant persists in
`/data/adb/magisk.db`, so you can flash back the clean patched recovery
afterwards.

## Step 5 - Boot speed tweaks (optional, userspace only)

All of these are ordinary files in Magisk's `/data/adb` directories or Android
`settings`. Nothing is flashed, nothing touches bootloader, MCU or preloader,
and every tweak is undone by deleting the file (or setting the value back to
`1`). Measured on our A5LG211T (cold boot, kernel start to first home frame):
**27.6 s -> 21.8 s**; Wi-Fi default network **28.4 s -> 22.2 s**.

**1. Keep `post-fs-data.d` light.** Magisk runs `post-fs-data.d` before zygote
starts; our own dmesg dump script there cost ~2.2 s on every cold boot. Only
keep what is really needed before boot completes.

**2. Performance governor during boot + skip the boot animation.**
Install `scripts/boot-perf.sh` as `/data/adb/post-fs-data.d/10-boot-perf.sh`
and `scripts/boot-perf-restore.sh` as
`/data/adb/service.d/10-boot-perf-restore.sh` (`chmod 755`).
The first switches the CPU governor to `performance` while the system boots
and sets `debug.sf.nobootanimation=1`; the second restores `interactive`
30 s after `sys.boot_completed`. Log: `/data/local/tmp/a5l-boot-perf.log`.
Skipping the boot animation saves ~2.5 s but leaves the screen black from the
car logo to the home screen; delete the `resetprop` line if you want the
animation back.

**3. Disable the Wi-Fi scan-only start (fixes an MTK HAL restart).**

```bash
settings put global wifi_scan_always_enabled 0
```

On our firmware, leaving it enabled made `WifiStateMachinePrime` boot in
ScanOnlyMode, then switch to ClientMode: the mode change removed `wlan0`,
stopped the legacy Wi-Fi HAL, and creating the client interface failed
(`Should have at least 1 chip!`), retrying ~3.6 s later. Result: Wi-Fi
associated at ~25.9 s instead of ~21.6 s. With the setting at `0` the HAL
starts once. Side effect: no background Wi-Fi scans while Wi-Fi is off.

**4. Early HOME launch.**
Install `scripts/early-home.sh` as `/data/adb/service.d/20-early-home.sh`
(`chmod 755`). It waits for `sys.boot_completed=1`, then sends the HOME
intent right away instead of waiting for the framework's late home launch:
~0.8-0.9 s earlier first frame on our unit. Log:
`/data/local/tmp/a5l-early-home.log`.

What we measured and did **not** gain from: `cmd package compile -m speed -f
<package>` (dexopt to speed) did not change cold start time; CPU governor
alone was only ~0.3-0.4 s (most of step 2's gain is the skipped animation).

**Antenna note.** On the A5LG211T the Wi-Fi and Bluetooth antennas are built
in (the official A5L series manual says "no wiring needed" for both); there
is no external antenna lead behind the unit. Received signal can still be
modest (we measure about -75 dBm at 3 m from the access point) because of the
internal antenna placement; this is not something software fixes.

## Restore to stock

From preloader mode, write back your own backups:

```bash
./venv/bin/python mtk.py w lk,lk2 backup/lk.img,backup/lk2.img
./venv/bin/python mtk.py w recovery backup/recovery.img
./venv/bin/python mtk.py w para backup/para.img
```

Full power cycle. `preloader` was never touched, so preloader mode remains
available even if Android does not boot.

## What did not work (do not repeat)

- `mtk.py da seccfg unlock`: after the `v3` prompt it hangs in
  `SecCfgV3.__init__` -> `sej_set_otp` -> DA `WRITE_REG32 (0x7B)` with no ACK
  (endless usbread). The radio stays stuck in DA until a physical power cut.
- Fastboot: the bootloader supports `flashing unlock`, but fastboot is not
  reachable from a stock unit (no reboot-to-bootloader without root, no
  key-combo procedure we could test).
- Patching `boot.img`: the stock boot image has no ramdisk, so Magisk must
  patch `recovery.img` in Recovery Mode instead.
- Pre-rooted Junsun MT8163 images: different kernel and AVB key.
- The Tec4Sho TWRP device tree for `tb8163p3_bsp` targets the same board but
  is signed with a different AVB chain; it is rejected until `lk` is patched,
  and we did not test it after the unlock.
- Using a Banana Pi M2 Zero as a USB ADB host (discarded): the radio never
  enumerated (missing VBUS / powered hub on that setup).
- `mtk.py reset` right after a write: it left the device in DA mode; a full
  power cycle of radio **and** USB port is needed.

## Credits and references

- [bkerler/mtkclient](https://github.com/bkerler/mtkclient) - MediaTek
  preloader/DA tool used for backup and flashing.
- [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) - Magisk and
  `magiskboot`.
- [Tec4Sho/android_device_alps_tb8163p3_bsp](https://github.com/Tec4Sho/android_device_alps_tb8163p3_bsp)
  - TWRP device tree for the same board (`tb8163p3_bsp` / `AJ002-OB`).
- [mwmw1221/junsun-mt8163-root](https://github.com/mwmw1221/junsun-mt8163-root)
  - MT8163 root files for Junsun units (reference only, images not
    compatible).
- [JTech Forums - Filter android based head unit](https://d.offlinesoftware.solutions/t/filter-android-based-head-unit/4296/8)
  - identifies the `tb8163p3_bsp` platform and locked bootloader.
- [diary0.blog.jp - ATOTO A5L developer options](https://diary0.blog.jp/tag/%e9%96%8b%e7%99%ba%e8%80%85%e5%90%91%e3%81%91%e3%82%aa%e3%83%97%e3%82%b7%e3%83%a7%e3%83%b3)
  - developer options password: today's date in `YYYY.MM.DD` format (we
    confirmed this on the tested unit).

## License

MIT - see [LICENSE](LICENSE).
