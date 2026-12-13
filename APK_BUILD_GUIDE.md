# APK modification and installation guide (Termux + Shizuku)

This is the tested workflow used for the Sberbank acquiring app project on Android 16. Keep the untouched original APK. Never overwrite it.

## 1. Keep separate copies

Use separate files/folders for:
- `Оригинал/`: APK extracted directly from the installed app; never modify it.
- Working APK: the APK containing the modified DEX.
- `*-unsigned.apk`: repacked APK before alignment/signing.
- `*-aligned.apk`: aligned APK before signing.
- `*-aligned_sign.apk`: final signed APK.

Do not uninstall the currently installed app while preparing an update.

## 2. Inspect package and signing certificate

In Termux:

```bash
aapt dump badging "/path/to/original.apk" | head -n 2
aapt dump badging "/path/to/modified.apk" | head -n 2

apksigner verify --verbose --print-certs "/path/to/original.apk"
apksigner verify --verbose --print-certs "/path/to/modified.apk"
```

Compare package name, versionCode/versionName, and signer certificate SHA-256. For an in-place update, the new APK must be signed with the same signing identity as the installed app. Do not assume certificates match without comparing the output.

## 3. Check DEX contents

Extract a DEX for inspection:

```bash
unzip -p "/path/to/modified.apk" classes4.dex > "$HOME/classes4-test.dex"
file "$HOME/classes4-test.dex"
jadx -d "$HOME/dex-check" "$HOME/classes4-test.dex"
```

Search decompiled source for expected patch strings/classes, for example:

```bash
grep -R -n -E "pair_request|pair_ack|terminal_online|handshake_ack" "$HOME/dex-check"
```

Successful JADX decompilation is useful evidence that the DEX can be parsed, but it does not prove that the app will run correctly.

## 4. Preserve Android-required ZIP storage

Important: if the manifest contains:

```text
android:extractNativeLibs=false
```

then native libraries under `lib/**/*.so` must remain uncompressed (ZIP method `Stored`) and correctly aligned.

For apps targeting Android 11 / API 30 or newer, `resources.arsc` must also be uncompressed (`Stored`) and aligned to a 4-byte boundary.

Inspect the manifest setting:

```bash
aapt dump xmltree "/path/to/modified.apk" AndroidManifest.xml | grep -i -A 2 extractNativeLibs
```

Inspect ZIP compression:

```bash
unzip -lv "/path/to/modified.apk" | grep -E 'resources.arsc|lib/'
```

The relevant entries should show `Stored`, not `Defl`.

### Repack while preserving all entries

Set the source to the APK that already contains the intended modified DEX. This script preserves each ZIP entry and changes only the compression method of `resources.arsc` and native `.so` libraries:

```python
import zipfile
import copy

src = "/sdcard/apk extractor/Эквайринг сбербанк_sign.apk"
dst = "/sdcard/apk extractor/terminal-fixed-unsigned.apk"

with zipfile.ZipFile(src, "r") as zin:
    with zipfile.ZipFile(dst, "w") as zout:
        zout.comment = zin.comment
        for item in zin.infolist():
            info = copy.copy(item)
            if (
                item.filename == "resources.arsc"
                or (item.filename.startswith("lib/") and item.filename.endswith(".so"))
            ):
                info.compress_type = zipfile.ZIP_STORED
            zout.writestr(info, zin.read(item.filename))

print("Created:", dst)
```

Run it from Termux after saving it as a Python file. Adjust paths to the actual filenames. Do not use this script on an APK that does not contain the intended DEX changes.

## 5. Align before signing

Install zipalign if needed:

```bash
pkg install zipalign
```

Align the repacked APK:

```bash
zipalign -f -p 4 "/path/to/terminal-fixed-unsigned.apk" "/path/to/terminal-fixed-aligned.apk"
```

Verify alignment:

```bash
zipalign -c -v 4 "/path/to/terminal-fixed-aligned.apk"
```

Expected final line: `Verification successful`.

Also inspect ZIP storage again:

```bash
unzip -lv "/path/to/terminal-fixed-aligned.apk" | grep -E 'resources.arsc|lib/'
```

## 6. Sign after alignment

Sign `terminal-fixed-aligned.apk` using the same signing key/certificate as the currently installed app. In the tested workflow this was done with MT Manager.

The output may be named `terminal-fixed-aligned_sign.apk`.

**Never run zipalign after signing.** The required order is:

1. Repack with required entries Stored.
2. Run zipalign.
3. Sign the aligned APK.
4. Verify the signature.
5. Install.

Verify the final signature:

```bash
apksigner verify --verbose --print-certs "/path/to/terminal-fixed-aligned_sign.apk"
```

## 7. Install through Shizuku from Termux

The tested Shizuku terminal integration uses `rish` and `rish_shizuku.dex` in Termux home.

Check the connection:

```bash
chmod +x "$HOME/rish"
"$HOME/rish" -c id
```

Expected identity includes:

```text
uid=2000(shell)
context=u:r:shell:s0
```

On Android 14+, rish may report that app_process cannot load a writable DEX and remove its write permission automatically. If the command then returns the shell identity, rish is working.

The Android package manager may not be able to read an APK directly from shared storage (`/sdcard`) because of file access / SELinux context. Copy it to `/data/local/tmp/` through rish, then install:

```bash
"$HOME/rish" -c 'cp "/sdcard/apk extractor/terminal-fixed-aligned_sign.apk" /data/local/tmp/terminal.apk && chmod 644 /data/local/tmp/terminal.apk && pm install -r /data/local/tmp/terminal.apk'
```

Use the actual final APK path. Keep the existing app installed. The `-r` option requests an update/reinstall while preserving app data.

## 8. Error diagnosis

- `INSTALL_FAILED_INVALID_APK: Failed to extract native libraries, res=-2`: inspect `lib/**/*.so`; they may have been compressed. If `extractNativeLibs=false`, store native libraries uncompressed and align the APK.
- `Targeting R+ ... resources.arsc ... stored uncompressed and aligned on a 4-byte boundary`: store `resources.arsc` uncompressed, run `zipalign -f -p 4`, then sign.
- `Can't open file` / system_server cannot read a path under `/sdcard`: copy the APK to `/data/local/tmp/` using rish before running `pm install`.
- Generic UI message “App not installed”: prefer the full error returned by `pm install` through rish; it gives a more useful failure code.
- Signature / update-incompatible error: compare signer certificate digests with the currently installed APK. The new APK must use the same signing identity.

## 9. Known-good sequence summary

```text
Original APK kept untouched
    -> modify intended DEX
    -> repack with lib/**/*.so and resources.arsc as Stored
    -> zipalign -f -p 4
    -> zipalign -c -v 4
    -> sign with the installed app's existing key
    -> apksigner verify
    -> rish copies APK to /data/local/tmp/
    -> rish runs pm install -r
```

This sequence successfully installed the modified APK in the tested Android 16 workflow after correcting the compressed native libraries and compressed / unaligned `resources.arsc`.
