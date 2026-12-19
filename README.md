# Casa de Stallion WebCPS & Flasher

A web flasher and codeplug editor (CPS) for the **Baofeng DM-32UV** running **Open25-DM32**, the P25/NXDN
derivative of RadioFoundry. It is a static site and everything runs in the browser: your radio, your backups and
your files never leave your computer.

Live site: <https://jgrant50.github.io/dm32-web-cps-flasher/>

To pick firmware and set up automatic digital receive, see the [per-radio table, settings and AUTO tests](firmware/AUTO.md).

- **Flasher** (`en/flash/`): back up, install, update and restore the firmware over the programming cable.
- **Codeplug editor** (`en/codeplug/`): FM, AM, DMR, P25, NXDN and P25 trunked channels, AES-256 keys, zones, contacts
  and the ID database. It reads and writes the radio or saves files (.bin, CSV, qdmr YAML).

The site supports the Baofeng DM-32UV only.

Both tools have a practice mode that needs no radio: `en/flash/#sim=dm32-stock` (DM-32UV on stock firmware),
`en/flash/#sim=dm32` (on RadioFoundry) and `en/codeplug/#sim`.

> **17 Nov 2026: new base.** The firmware is now built on current RadioFoundry (DMR Tier III, AM, NXDN96, AES-256 on
> DMR, P25 and NXDN, Motorola-style talk-permit tones). AES keys live in the codeplug keyring: load them again after
> updating. Details in [DM32-nxdn-p25](https://github.com/jgrant50/DM32-nxdn-p25).

> **Experimental firmware.** P25 and NXDN voice were verified both ways on the previous base. On the new base the
> image boots on the radio, but voice and encryption have not yet been tested on the air. Always keep the backup the
> flasher offers. Use it at your own risk, on frequencies you are licensed for.

## P25 when installing or updating

On the DM-32UV, **P25 Phase 2** is the experimental profile the flasher offers by default when it is
available. It also receives P25 Phase 1. To compare **Install** and **Update**, check the selected profile and the full
version when it finishes. The `-p25p2` suffix marks the image with TDMA voice. **Full** keeps DMR call repeat. You can change
profile from **Update**.

P25 Phase 1 echo compensation is on automatically in the P25 profiles from
[this revision](https://github.com/donttellmeimcute/DM32-nxdn-p25/commit/3ee1a6abc2a8c3526ecbd24df56886e49f9ba23c) on. The codeplug needs no change. It works on the discriminator audio. The improvement was
checked with simulated echoes and may vary by simulcast site.

The editor shows **P25 ADP (ARC4-40)** when the firmware advertises `P25_ADP`. On P25 trunked channels with that key,
only Phase 1 receive is enabled.

## Large codeplugs on the DM-32UV

The web editor can split the RFKV settings across two 4 KiB sectors. The second holds only per-channel mode tags;
systems and keys stay in the main sector. The combined usable space reaches 8,160 bytes, depending on record sizes.

Save a full backup before programming. Use firmware and an editor that support continuation and full cable access.
Large files can be saved and opened offline. Firmware that does not report support cannot receive them from the
editor. To change the channel tags of an extended file, use the editor. Once extended, shrink the file back to one
sector before going back to an older version.

The first extra sector is at `0xF000`. To change its records the editor alternates with `0xD000` and stops if that
space holds foreign data. It checks the new block before changing the link in the main sector at `0xE000`. Recovery
after a disconnect protects the RFKV settings. The rest of the codeplug is programmed in independent blocks.

## Requirements

- **Chrome or Edge on a desktop computer** (Windows, macOS or Linux). The flasher and the editor use **Web Serial**,
  which Firefox and Safari don't have.
- The DM-32UV programming cable. The flasher and the editor accept the RT Systems USB-K4Y USB ID (`2100:9E5D`). Close
  the editor before opening the same port in the flasher.
- The site must be served over `https://` or from `localhost` (Web Serial does not work on `file://`).

## DM-32UV update mode

1. Switch the radio off and connect the programming cable.
2. Hold **PTT** and **SK1** while switching it on.
3. The **green LED** shows it is in update mode; release the keys.

The flasher tells you what to do at each step; usually you only need to switch the radio off and on when it asks (the
page loads its loader through the boot ROM). Update mode is the fallback path through the factory loader.

## AMBE codec policy

This repository **does not contain** the AMBE codec (owned by DVSI), `rfoundry_dm32.codec.bin`, or any Baofeng stock
firmware (`DM32.01.01.0xx.bin`, `BFUV32…`). The image in `firmware/dm32/` is the **codec-free** build
(`tools/release.py` refuses it if it carries the codec slot). The codec reaches the radio the same way as in
RadioFoundry: the flasher reads it from your radio's program memory during the backup, or extracts it from a stock
firmware file you choose, and merges it with the image **inside the browser**. It is never uploaded anywhere.

The codec is only needed for **DMR and NXDN** voice (AMBE+2). **P25** voice uses the firmware's own IMBE vocoder (GPL),
so FM and P25 work even on an install without the codec; the flasher says so.

**Getting the stock file:** the Codec step offers "Download original firmware", which opens the
[official Baofeng DM-32UV v1.01.048 ZIP](https://baofeng.s3.amazonaws.com/Baofeng_DM-32UV_Firmware_v1.01.048.zip),
published on the [manufacturer's download page](https://www.baofengradio.com/pages/download). Select that ZIP in the
flasher; you don't need to install the factory firmware first. The `DM32_L01_048_20250821.bin` file inside it is
recognized by its SHA-256. We don't host the ZIP or a standalone codec. The
[DVSI public license, section 2.3](https://www.dvsinc.com/papers/DVSI%20End%20User%20Product%20Liceanse%20Agreement.pdf),
requires written permission to redistribute its software. The manufacturer's download does not grant that permission;
the applicable license terms still apply.

The Baofeng file names in `data/flash-boards.json` and in the scripts are only there to recognize (by name and SHA-256)
the file the user picks; none of those files' bytes are here.

## Migrating DMR AES-256 keys from the stock CPS

Open the Baofeng `.data` file in the editor. If it matches the
[format from #42](https://github.com/donttellmeimcute/DM32-nxdn-p25/issues/42), you'll see the AES-256 keys tied to
encrypted channels. Look up the **Encryption ID** under **Digital Encrypt Systems** and enter it on each row you want
to migrate. Blank rows stay receive-only.

Use **Write to Radio** over USB in the same session to transfer the keys. If the radio holds a different key with the
same ID, the editor stops the write. Drafts, exported files and diagnostic attachments leave the keys out.

## Dual watch and the radio's look

From Home, press `*` then **7** to enable **Dual Watch**. Press **#** then **1** to switch between A and B, or **#**
then **3** to pick a different B channel. Under **Settings → Display**, leave **Hide second watch pane** off to see both
channels. Select **RadioFoundry** under **Visual style** for that look with the multimode modes. These settings are
changed on the radio.

## How the image is installed

Version `2026.11.15-dv-monitor` adds the **digital monitor on P25 and NXDN** as on DMR (short SK1: every NAC/RAN and
group on the channel, `DMon` on screen; another press, Back or changing channel clears it), "any RAN" per channel on
NXDN (OK without typing in the RAN row), F7E/F7F as "any" RX on P25, and listening to **DMR repeaters with RAS** with
the digital monitor (the call shows as an unknown group, TG/ID 0). The editor accepts `any` in RX RAN, and converting
the stock codeplug keeps airband channels as RX-only. It includes `2026.11.14-p25-nac` (P25 NAC written to the radio)
and the P25 hiss fix. It passes the automated tests and builds without warnings; testing on a physical radio is still
pending.

`data/releases.json` lists the Full, Multimode and DMR + FM variants of each release. The flasher downloads the chosen
variant's `firmware/dm32/<image>.bin` and its `rfoundry-release/1` manifest (`.json`) from this same site, and checks
size, SHA-256, ranges and that it does not touch the codec before writing. Picking individual features generates a
command to build in the firmware repository. **Use my own firmware build** installs the resulting `rfoundry_dm32.bin`
with its optional manifest.

Install logging and sending reports and files to the RadioFoundry backend are disabled. "Report a problem" only
downloads the report so you can attach it to an issue.

## Updating the image when there is a new build

The flasher reads its firmware list (`data/releases.json`) and every image only from this site.

The `Sync and publish` action checks the latest release of
[jgrant50/DM32-nxdn-p25](https://github.com/jgrant50/DM32-nxdn-p25) (`FIRMWARE_REPO` at the top of
`.github/workflows/sync-firmware.yml`) when the firmware repository asks for it, hourly, and on every push to main. It
then deploys the site to GitHub Pages when the sync committed something or main changed. A release needs the firmware images and manifests,
`SHA256SUMS`, `dm32-codeplug-editor.zip` and `dm32-languages.zip`; until one has the language packs, the site keeps the
firmware it has.

For each DM-32 release, the sync checks the SHA-256 of the firmware and of the CPS ZIP, matches the version and image the editor declares, and tests the codeplug before publishing both in
the same commit. It also regenerates the downloadable editor and the PWA cache. If the firmware is already installed,
the digest in `data/cps-release.json` detects a pending CPS. The editor pages load the release's modules from
`static/cps/<sha256>/js/`. The site's editor changes are applied after the ZIP is verified: `digest` keeps that file's SHA-256
and `editor_digest` identifies the resulting modules, including the local changes.

You can start the sync from Actions › Sync and publish › Run workflow. To request it from the firmware repository, set
`RELEASE_TOKEN` there with Actions permission on the site repository.

By hand:

1. In the firmware tree, package the codec-free image with RadioFoundry's tool (same `CONFIG_*` variables as the
   build, so the feature list is the real one):

   ```sh
   MAKEFLAGS="CONFIG_P25=y CONFIG_NXDN=y ..." python3 tools/release.py --board dm32 \
       --version <version> --bin build/<dir>/rfoundry_dm32.bin --git <commit> --out dist
   ```

2. In this repository:

   ```sh
   python tools/set_firmware.py path/to/dist/rfoundry-dm32-*.json
   ```

   This copies the image and its manifest to `firmware/dm32/` (removing the old ones), rewrites `data/releases.json`
   and `firmware/dm32/SHA256SUMS`, and refuses if the manifest is not for the DM-32, says it includes the codec, or the
   image does not match.
3. Also publish the corresponding source code at <https://github.com/jgrant50/DM32-nxdn-p25> (GPL).

After changing pages or static files, run `python tools/make_pwa.py` to rebuild the service worker, and
`python tools/offline_zip.py` if the codeplug editor page changed.

## Test locally

From the folder **that contains** this repository (to reproduce the GitHub Pages subpath):

```sh
python -m http.server 8000
```

and open <http://localhost:8000/dm32-web-cps-flasher/>.

## Publishing (GitHub Pages)

Settings → Pages → Build and deployment → Source: **Deploy from a branch**, Branch: **main**, folder **/ (root)**.
The `.nojekyll` file makes Pages serve the files as they are. All paths are relative.

## Desktop editor (Windows and Linux)

`electron/` packages the editor's single offline HTML file as a native app with Web Serial enabled (it reads and writes
the radio over the cable, which the standalone HTML file can't). The installers are built by
`.github/workflows/desktop.yml` (NSIS installer and portable .zip for Windows, AppImage and .deb for Linux).

```sh
cd electron && npm install && npx electron-builder --win   # or --linux
```

## Credits and licenses

- **RadioFoundry**: the original web flasher, codeplug editor and site generator. MIT, © 2026 The RadioFoundry
  Authors. <https://github.com/radiofoundry/radiofoundry>
- **Open25-DM32** by tylerwatt12: the firmware base (GPL-3.0). <https://github.com/tylerwatt12/Open25-DM32>
- **P25/NXDN derivative** by lyra XE1POC: the firmware and the original adaptation of this site.
  <https://github.com/donttellmeimcute/DM32-nxdn-p25>

The site code is MIT (`LICENSE`); each file keeps its SPDX header. The firmware image is GPL-3.0-or-later (a combined
work; parts MIT, ISC, BSD-2-Clause, OFL-1.1): texts in `firmware/LICENSES/`. See `NOTICE`.
