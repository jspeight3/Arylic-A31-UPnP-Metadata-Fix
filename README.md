# Arylic Up2Stream AMP 2.1 / Linkplay A31 — UPnP/DLNA Radio Metadata Firmware Fix

## Affected Hardware and Firmware

- **Manufacturer:** Rakoit Technology / Arylic
- **Model:** Up2Stream AMP 2.1
- **Platform:** Linkplay A31
- **Firmware:** 4.6.415156

## Problem

The existing firmware has limited support for dynamic
internet radio metadata over UPnP/DLNA.

When streaming internet radio, the firmware's native
metadata update function (`SetMedadata()`) updates only
the `CurrentTrackMetaData` property. The remaining UPnP
transport properties retain their original values, even
when the currently playing song changes.

Consequently, UPnP control applications may continue
displaying the original station name rather than the
current artist, song title and artwork.

Common symptoms include missing song titles, missing artist
information, missing album artwork and now-playing metadata
that does not update when the radio station changes songs.

Additionally, the native metadata parser supports
specialized iHeart metadata but does not properly
recognize standard ICY `StreamTitle` metadata used by
many Icecast and SHOUTcast internet radio streams.

## Solution

The modified firmware extends the native metadata update
operation to three additional UPnP properties:

- `AVTransportURIMetaData`
- `CurrentTrackURI`
- `AVTransportURI`

This expands dynamic updates from one to four existing
UPnP properties:

| UPnP Property | Original Firmware | Modified Firmware |
|---|---|---|
| `CurrentTrackMetaData` | Dynamic | Dynamic |
| `AVTransportURIMetaData` | Static | Dynamic |
| `CurrentTrackURI` | Static | Dynamic |
| `AVTransportURI` | Static | Dynamic |

The modification also introduces standard ICY metadata
normalization, corrects the DIDL-Lite metadata structure,
and generates dynamic reported track identifiers without
interrupting audio playback.

## Benefits

- Improved compatibility with UPnP/DLNA control applications,
  including Hi-Fi Cast, with potential benefits for BubbleUPnP,
  mconnect Player, USB Audio Player PRO (UAPP), foobar2000,
  and other compatible UPnP/DLNA players and controllers.
- Automatic artist and song title updates.
- Preservation of existing iHeart artwork support.
- Support for standard ICY radio metadata.
- Uninterrupted audio playback during metadata transitions.
- No external metadata relay, virtual renderer or
  application modification required.

## Validation

Successfully tested with Hi-Fi Cast 1.135 and Asset UPnP
across five internet radio stations, including two iHeart
stations providing artwork.

The modified firmware was permanently installed and
successfully tested after reboot.

Because the modification is implemented directly within
the device firmware, other UPnP applications may also
benefit without requiring application-specific
modifications.

## Recommended Firmware Installation Method

The recommended installation utility is **updateTool v1.18**
(`updateTool.exe`).

**[Download updateTool v1.18.zip](https://drive.google.com/file/d/16b-o3TUj3oYi0pnYFdJDE8OI3pbU40TI/view?usp=drive_link)**

This download is referenced in the original Arylic community
firmware discussion linked below.

This utility was successfully used to install both the
community-repacked firmware and the modified metadata firmware.

### Installation Procedure

1. Confirm that the hardware and firmware image are compatible.
2. Connect the computer and audio device to the same local network.
3. Stop audio playback.
4. Launch `updateTool.exe`.
5. Select the target audio device.
6. Select the appropriate firmware BIN file.
7. Start the firmware update.
8. Wait for the utility to report successful completion.
9. Allow the device to reboot.
10. Verify audio playback and dynamic metadata functionality.

Do not disconnect power or interrupt the firmware update.

The browser-based manual firmware update method was
unsuccessful during testing. updateTool v1.18 completed
the installation successfully and is therefore the
recommended method for this hardware and firmware.

Retain a compatible recovery firmware image before
installing modified firmware.

## Known Limitations

Dynamic metadata functionality is currently verified
for HTTP radio streams. HTTPS metadata handling remains
unchanged.

Album metadata and compatibility with additional UPnP
applications have not yet been independently tested.

## Firmware Reproduction

The modified firmware can be reproduced from the compatible
community firmware using the supplied Python scripts and
standard SquashFS tools.

- [Technical documentation and build instructions](TECHNICAL.md)
- [Automatic controller patch](patch_controller.py)
- [Automatic firmware builder](build_firmware.py)

The automated build has been tested to reproduce the successful
modified firmware byte-for-byte.

## Firmware Distribution

This repository provides technical documentation, a binary
patching script and a firmware reconstruction utility.
Complete proprietary firmware binaries are not distributed.

## Community Firmware Reference

The modification is based on the community-repacked
A31 firmware:

https://forum.arylic.com/t/repacked-firmware-update-for-a31-module-with-web-ui-fixes/5186
