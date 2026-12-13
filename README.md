# plugin.video.sc19

> **sc19 is no longer developed. Development continues in its successor SC: <https://github.com/aitschti/plugin.video.sc>**
>
> SC has everything from sc19 v26.12.12, plus an optional online account (your Stripchat favourites in Kodi, add and remove them from the context menu). SC has its own addon id, so it installs next to sc19.
>
> **Moving to SC:**
>
> - Set the keys (pkey & pdkey) again in SC, by hand or with "Import keys from file".
> - Favourites: run "Backup Favourites" in sc19, then "Restore Favourites" in SC with the same backup path. Both addons use the same backup file name, so a later backup from either addon overwrites the other one's backup in that folder.
> - SC uses proxy port 8098, sc19 uses 8099, so both can run side by side.

A kodi addon for streaming cams from Stripchat. Requires Kodi 21 or newer, tested with Kodi 21 and the Kodi 22 release candidate.
Integrates a proxy for decoding newly scrambled playlist segment URLs by Stripchat (see notes below).

Tested on Android (Fire TV), Windows and MacOS, should work fine with other Linux systems as well. Not available in a kodi repository, so use "Install from ZIP" in kodi and point to the zip file to install.

## Features

- Listing of cams for all main categories
- Pagination for listings (set cams per page and type of listing in settings)
- Search for cam (exact name and normal fuzzy search)
- Favourites list (with backup/restore function. **Set path in settings first!**)
- Check online state of favourite cams before listing them (with progress bar, takes some time, can be disabled in settings)
- View profile details of performer (Use context menu > videos and albums)
- Download profile videos and trailers (set a download path in settings)
- Shows cam states of performer (idle, private etc.)
- When streaming a cam use info button for additional info about the room like topic, goal, viewers etc. (if available)
- **Automatic player choice:** The stream player setting defaults to Automatic: Kodi's own player on Kodi 22 (no InputStream addon needed), InputStream Adaptive on Kodi 21, for which the proxy offers the sound as a separate track (Kodi 21's own player stops live streams after a few seconds). InputStream Adaptive, InputStream FFmpegDirect and the Kodi player can still be picked in settings (Stream options > Stream player engine). Profile videos and trailers always play with Kodi's own player
- Option to use my external standalone proxy solution for decoding (<https://github.com/aitschti/scp-standalone>)
- Option to use variants playlist (if you have issues with best quality only)
- CDN selection: automatic by default (uses the first domain that answers and skips blocked ones), or a fixed domain
- Import keys from text file for easy setup (format: pkey:pdkey)

## Usage

**First use**:

- Install the addon from the ZIP file in Kodi.
- **Proxy Setup (using internal proxy)**: The addon uses a proxy for streaming. Ensure the proxy port (default 8099) is available and not in use by other applications. You can configure the port in the addon settings.
- **Favourites**: Set a path for a backup location of the favourites database for easy backup and restore and sharing with other clients in your network.
- **Keys (pkey & pdkey)**: Both keys are required for decrypting stream URLs. Set them manually in settings (Proxy section) or import from a text file (format: `pkey:pdkey`). Access via Settings > Proxy > Import keys from file, or Tools menu. **Do not ask for keys here!** Check "documentation" issue for more info on how to obtain them yourself.

## Recommended settings / tips

- Tested with Estuary skin only
- "Info wall" is the recommended view for listings as you get a little more details about the cam
- Use variants (instead of best only quality) playlist, if you have issues. May be slower, though
- CDN in settings ("Other") is automatic by default. Pick a fixed domain only if automatic does not work for you

## Notes regarding Stripchat's streaming changes

As of late August 2025 Stripchat started implementing measures to prevent easy streaming of their content outside of their site by scrambling the stream URLs in the m3u8 playlist files.

By doing that, no normal HLS capable player can simply use the m3u8 URL to stream the content without first decrypting the segment filenames.

To solve this, we can use a proxy that takes the requested m3u8 file, decrypts the segment filenames and serves a modified m3u8 file to the player with the correct stream URLs.

The decryption requires two keys (pkey and pdkey), which must be set in addon settings. These can be entered manually or imported from a text file (format: `pkey:pdkey`). Keys may need updating if Stripchat changes their methods.

## License

For educational purposes only. Do not use for any commercial activities. Feel free to modify.
