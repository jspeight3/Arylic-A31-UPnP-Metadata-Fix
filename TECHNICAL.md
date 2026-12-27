# Technical documentation — A31 UPnP radio metadata fix

## 1. Scope and verified target

Arylic Up2Stream AMP 2.1, Rakoit/Linkplay A31, community firmware 4.6.415156. The tested control point is Hi-Fi Cast 1.135 with Asset UPnP User Radio Stations. The patch is version-specific; do not apply offsets to other builds without reverse engineering and validation.

Base firmware: [community repack discussion](https://forum.arylic.com/t/repacked-firmware-update-for-a31-module-with-web-ui-fixes/5186). Obtain the original image independently. Neither complete firmware image is required in this repository.

## 2. Automatic reproduction (recommended)

Use Linux, Python 3.8 or later and standard `unsquashfs` and `mksquashfs` version 4.6.1 on PATH. The Debian amd64 package of that version was used in the verified build. Other versions are not validated. No Python dependencies or root privileges are required for the builder.

Place `patch_controller.py`, `build_firmware.py` and the independently obtained base firmware in one directory. Run:

```sh
python3 build_firmware.py a31rakoit-4.6.415156-b1-c3bddec5-20240816.bin a31rakoit-4.6.415156-radio-metadata.bin
```

The builder checks the source hash, tool versions, controller hash, filesystem allocation and final image hash. It refuses existing output files and does not flash hardware. A hash mismatch is a failure, not permission to bypass verification.

| Artifact | SHA256 |
|---|---|
| Base firmware | `0f4de8352091b7d688a4040e57cacc230c4bfa789454269c2546b2aaa4565ffa` |
| Original controller | `835d646bb83d3cf8d26c2ce1a3d115aaa323f781e0e2e102a62f8a42520a283b` |
| Modified controller | `4dece62bcdb8a74a6ca93c2ee1cd701e18724e356e4b0833b16208fe96aa4e91` |
| Output firmware | `cf2c46b12997d0d052b98d2da527aace109e8e08bd6777dc75819793db9b79b9` |

Install only on the verified compatible hardware using the procedure in README.md. Keep the original image and a recovery plan; do not interrupt power. A successful build is not a guarantee of compatibility with other hardware.

## 3. Why the modification is needed

The original renderer receives ICY metadata but its native parser expects an iHeart-style title marker such as `Artist - text="Title"`. Ordinary `Artist - Title` metadata was not handled correctly in the tested DLNA path. Native `SetMedadata` updates CurrentTrackMetaData alone. Hi-Fi Cast also uses transport metadata and associates the reported URI with its static local queue entry.

Development experiments established that updating both metadata properties alone was insufficient. Changing reported track identifiers, correcting DIDL-Lite nesting and preventing the static queue identifier from matching were required in the successful implementation. The `_mcpm_iid` parameter is renamed to `xmcpm_iid` in the reported URI; a metadata-derived `metadata_track` value distinguishes songs. The actual audio stream URL is not replaced or restarted by these reporting changes. This is a compatibility workaround for the tested control point, not a universal UPnP requirement.

The final implementation runs natively in the renderer. No proxy, virtual renderer, modified Android application or continuously running external service is required.

## 4. Native controller implementation

The executable is `/system/workdir/bin/a01controller`, ELF32 little-endian MIPS32r2. The following addresses refer only to the exact base hash above. Function names and behavior are from the development reverse engineering; the patch bytes are the authoritative reproducible implementation.

| Function or structure | Virtual address | Role |
|---|---:|---|
| `Get_M_MODE` | `0x41a170` | Playback mode (2 = DLNA) |
| `iHeartRadioParseIceCastMetadata` | `0x446764` | Native metadata parser |
| `iHeart_RecvSCastthread` | `0x446c18` | Metadata receiver |
| `SetMedadata` | `0x483228` | Original single-property setter |
| `upnp_set_station_song_info` | `0x482f2c` | Existing station metadata update path |
| UPnP property value table | `0x582f70` | Stored property values |
| UPnP property flag table | `0x58f14c` | Property change flags |

Property IDs: 1 CurrentTrackMetaData, 21 AVTransportURIMetaData, 13 CurrentTrackURI, 16 AVTransportURI. The extension uses the existing update path rather than replacing the playback engine. Preserve native locking, calling conventions, GP handling and delay slots when adapting this implementation.

### Hook locations

| File offset | Virtual address | Modification |
|---|---|---|
| `0x134`–`0x152` | ELF program header | Convert unused program header into executable PT_LOAD |
| `0x46bcc` | `0x446bcc` | Redirect GOT load to station metadata setter |
| `0x46bd0` | `0x446bd0` | Call extension at `0x5b0000` |
| `0x46ca0` | `0x446ca0` | Jump to bounded receiver trampoline `0x5b04e0` |
| `0x46cd0` | `0x446cd0` | Call normalization wrapper `0x5b0450` |
| `0x83038` | `0x483038` | Call extension at `0x5b0008` |
| `0x12be41`–`0x12be87` | `.rodata` | Move DIDL class inside item |

The normalization wrapper retains native-compatible input, restricts normalization to DLNA mode and converts supported ordinary titles to the native parser format. The final normalizer at `0x5b04f0` recognizes the ICY field terminator rather than treating every apostrophe as an end marker. It rejects unsupported or excessive input instead of blindly copying it. The receiver trampoline ensures bounded termination of the incoming message. Native artwork handling is retained; do not invent missing metadata.

### Exact manual binary reproduction

`patch_controller.py` contains all 19 contiguous replacement ranges, their expected old bytes, their replacement bytes, and the complete 1,652-byte executable extension as hexadecimal. It is also a machine-readable specification for independent implementations. To reproduce without the patcher's execution logic:

1. Extract the original controller and verify its hash and length (1,614,888 bytes).
2. For each tuple in `PATCHES`, verify the old bytes at the specified **file offset** and replace them with the new bytes. Exactly 100 existing bytes change.
3. Append 23,512 zero bytes, reaching file offset `0x190000`.
4. Append the bytes represented by `EXECUTABLE_SEGMENT` exactly as supplied. The new PT_LOAD maps these at VA `0x5b0000`, size `0x674`, flags 5 (read/execute), alignment `0x10000`.
5. Verify final length 1,640,052 and the modified controller SHA256 above.

Alternatively execute `python3 patch_controller.py ORIGINAL_CONTROLLER MODIFIED_CONTROLLER`. The output must not already exist.

For adaptation, disassemble the extension and original functions with a MIPS little-endian capable disassembler. Re-evaluate register use, GOT offsets, free virtual address space, message bounds, mode gating and metadata property IDs. The exact patch is provided, but a portable high-level source implementation and cross-version adaptation have not been validated.

## 5. Firmware reconstruction internals

The image is 8,852,383 bytes. The kernel header starts at zero; its payload starts at `0x40`. Preserve all bytes before `0x1e035f` unchanged. The rootfs U-Boot header occupies `0x1e035f` through `0x1e039e`. The SquashFS payload starts at `0x1e039f` and has a fixed allocation of 6,885,376 bytes.

Use `unsquashfs -pf original.pseudo root.sq` to export filesystem metadata and regular-file data. This preserves device nodes, ownership, permissions, symlinks and timestamps without requiring privileged extraction. The builder replaces the controller in the pseudo-file data section, changes its size record and adjusts later regular-file data offsets by 25,164 bytes. The exact source has no whitespace in regular-file paths. This parser is not a general-purpose pseudo-file editor.

Rebuild from an empty directory and the modified pseudo-file:

```sh
mksquashfs empty new.sq -pf patched.pseudo -noappend -comp xz -b 524288 -mkfs-time 1723804071 -root-time 1704513336 -root-mode 775 -root-uid 0 -root-gid 0 -processors 1
```

Unset `SOURCE_DATE_EPOCH` for this build. Preserve root directory attributes explicitly. The resulting filesystem has 580 inodes, 334 regular files, 103 symlinks, 68 device nodes, 75 directories and 22 fragments. Original bytes used: 6,882,848; modified: 6,884,268. Zero padding fills the remaining allocation. The modified unpadded filesystem SHA256 is `376de1c3eaa0110c3bb4deccd7580a4c761c80b07421e66045357728a7e0502e`.

Recalculate the rootfs payload CRC32 over the entire padded allocation, store it big-endian at header-relative offset 24, zero the header CRC field at offset 4, then calculate CRC32 over the complete 64-byte header and store it big-endian at offset 4. Keep all other header fields unchanged. Concatenate the original kernel region, updated rootfs header and padded filesystem. Verify the complete target hash before writing an output image.

## 6. Validation and limitations

The exact repository scripts were rerun using SquashFS tools 4.6.1 on Linux. The generated image matched the retained, successfully flashed production image byte-for-byte. The controller patch rejected truncated, corrupted, unrelated and already modified inputs during development.

Hardware testing established live artist/title updates with five HTTP stations (I Love Workout, I Love Sugar Radio, I Love X-Mas, iHeart Christmas and iHeart Christmas Classics), including artwork on the two iHeart stations. The native modification survived reboot. HTTPS playback was possible but dynamic metadata was not verified working; the cause was not conclusively isolated. Album metadata and other control points are not validated. Rollback from the final firmware was not tested. No claim is made about other firmware versions, AirPlay or Bluetooth.

## 7. Distribution

This documentation and patch do not establish permission to redistribute proprietary firmware or derived code. Review applicable licenses and permissions before public distribution. Keep full firmware images, private network information and credentials out of the repository.
