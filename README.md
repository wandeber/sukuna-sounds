# Sukuna Sounds

[Download the sound effects ZIP](https://github.com/wandeber/sukuna-sounds/releases/latest/download/sfx.zip) · [View releases](https://github.com/wandeber/sukuna-sounds/releases) · [Check the credits](https://github.com/wandeber/sukuna-sounds/releases/latest/download/sfx-ATTRIBUTIONS.txt)

500 sound effects in PCM WAV, ready to use in video edits. All recordings in this collection carry [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). You can use them in commercial videos without a credit line. The source information remains available if you want to acknowledge the creators. CC0 does not grant trademark or publicity rights.

## Where each sound comes from

- 400 effects by [rubberduck](https://opengameart.org/users/rubberduck) from seven OpenGameArt packs.
- 100 [Interface Sounds](https://kenney.nl/assets/interface-sounds) by Kenney.

[Source collections](catalog/sources.json) lists publisher pages and the exact mirror revisions used. The original notices are in [licenses](licenses). Each WAV has a metadata file at `catalog/sfx/.sukuna/metadata/<sha256>/asset.json`, where `<sha256>` is the lowercase 64-character digest of the WAV. See [Bell 01](catalog/sfx/.sukuna/metadata/80ae0bcc11f8309676503ee6ca052355f8305c51e91a686bc6dcf03be90e090b/asset.json) for an example. The metadata records the author, publisher page, original download, license, credit text, conversion, original and WAV checksums, and audio measurements. The editorial suggestions are based on filenames and categories. They have not been independently auditioned.

## Release formats

Unzip `sfx.zip` to browse the WAVs in `Starter Sound Effects/`. Show hidden files to find the metadata at `Starter Sound Effects/.sukuna/metadata/<sha256>/asset.json`. Sukuna uses the same paths and bytes via the version 2 manifest `sfx.sound-pack.json` and `sfx-001.soundpack`. Each part concatenates the files in the exact order, byte lengths and SHA-256 digests in the manifest. For an offline installation put the manifest and part together in one folder. Both formats include `ATTRIBUTIONS.txt` and `licenses/` at the package root.

## Building

Use Python 3.10 or later with its standard library. Run `python3 tools/build.py 1.1.0` from the repository root with an empty or absent `dist` directory. To keep an existing build, pass an empty output directory as the second argument. The build runs offline. It checks the source, identity, CC0 terms, credits and checksums for every recording before packaging anything.

Review the original publisher's license and confirm redistribution rights before adding a source. The build validates the recorded evidence and cannot do a legal review. Tag a reviewed commit with `vX.Y.Z` to build and publish a GitHub Release. `SHA256SUMS` covers the downloads. `release-pins.json` gives the manifest hashes and sizes for use by Sukuna.
