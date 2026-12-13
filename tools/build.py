"""Build the Sukuna sound effects download from the reviewed local collection."""

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Starter Sound Effects"
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
NOTICES = {
    "CC0-1.0.txt": "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499",
    "Kenney-Interface-Sounds.txt": "f7966c773bbed0eca6a9c75081c44a178b38eae112724dbb5fdfbd4192d118a9",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    require(path.is_file() and path.resolve() == path, f"Expected a regular file at {path}")
    return path.read_bytes()


def validate(asset, name, data, audio_sha256, sources):
    source, author, license = asset["source"], asset["author"], asset["license"]
    folder, original = source["sourceId"].rsplit("/", 1)
    item = sources[folder]
    require(license["id"] == item["license"] == "CC0-1.0"
            and license["url"] == item["licenseUrl"] == CC0
            and license["requiresAttribution"] is False, f"{name} requires license review")
    require(author["name"] == item["author"] and author["url"] == item["authorUrl"]
            and source["pageUrl"] == item["pageUrl"] and source["pageUrl"].startswith("https://")
            and source["revision"] == item["revision"] and re.fullmatch("[0-9a-f]{40}", item["revision"])
            and re.fullmatch("[0-9a-f]{64}", source["originalSha256"]), f"Invalid source for {name}")
    repo = item["mirror"].removeprefix("https://github.com/")
    url = f"https://raw.githubusercontent.com/{repo}/{item['revision']}/{quote(source['sourceId'])}"
    require(original and original[0] != "." and source["downloadUrl"] == url
            and source["mirrorUrl"] == item["mirror"] + "/tree/" + item["revision"],
            f"Missing pinned original for {name}")
    require(asset["kind"] == "sound-effect" and asset["title"].strip()
            and all(key in license["creditText"] for key in
                    [author["name"], asset["title"], source["pageUrl"], CC0]), f"Invalid credits for {name}")
    media = asset["file"]
    require(media["path"] == f"{TITLE}/{name}" and media["sizeBytes"] == len(data)
            and data.startswith(b"RIFF") and data[8:12] == b"WAVE"
            and audio_sha256 == media["sha256"] == asset["signalAnalysis"]["sourceSha256"],
            f"Audio does not match the reviewed file for {name}")


def build(version, out):
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "Expected a version like 1.0.0")
    src = ROOT / "catalog"
    sources = {s["folder"]: s for s in json.loads(read(src / "sources.json"))}
    directory = src / "sfx"
    names = sorted(directory.glob("*.wav"))
    metadata_directory = directory / ".sukuna" / "metadata"
    expected = {p.name for p in names} | {metadata_directory.parent.name}
    require(0 < len(names) <= 1000 and {p.name for p in directory.iterdir()} == expected,
            "Expected WAVs and a .sukuna metadata directory with no extra files")
    require(metadata_directory.is_dir()
            and {p.name for p in metadata_directory.parent.iterdir()} == {metadata_directory.name},
            "Expected only .sukuna/metadata inside .sukuna")
    metadata_digests = set()
    seen, entries, credits = set(), [], [TITLE]
    for path in names:
        name = path.name
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{1,145}\.wav", name), f"Invalid name {name}")
        audio = read(path)
        audio_sha256 = sha(audio)
        metadata_path = metadata_directory / audio_sha256 / "asset.json"
        metadata = read(metadata_path)
        require({p.name for p in metadata_path.parent.iterdir()} == {metadata_path.name},
                f"Unexpected files alongside metadata for {name}")
        metadata_digests.add(audio_sha256)
        asset = json.loads(metadata)
        validate(asset, name, audio, audio_sha256, sources)
        for key in (name.casefold(), asset["file"]["sha256"], asset["id"]):
            require(key not in seen, f"Duplicate identity or recording for {name}")
            seen.add(key)
        credits.append(name + "\n" + asset["license"]["creditText"])
        entries.append((asset["file"]["path"], audio))
        entries.append((f"{TITLE}/{metadata_path.relative_to(directory).as_posix()}", metadata))
    require({p.name for p in metadata_directory.iterdir()} == metadata_digests,
            "Unexpected files or digests in .sukuna/metadata")

    report = ("\n\n".join(credits) + "\n").encode()
    require(len(report) <= 256 * 1024, "Credit file exceeds the pack limit")
    entries.append(("ATTRIBUTIONS.txt", report))
    for name, digest in NOTICES.items():
        data = read(ROOT / "licenses" / name)
        require(sha(data) == digest, f"License text changed for {name}")
        entries.append(("licenses/" + name, data))

    out.mkdir(exist_ok=True)
    require(not any(out.iterdir()), "Use an empty output directory")
    pack = out / "sfx-001.soundpack"
    files, digest = [], hashlib.sha256()
    with zipfile.ZipFile(out / "sfx.zip", "x") as archive, pack.open("xb") as stream:
        for name, blob in entries:
            # Both formats contain exactly the same bytes. Avoid host timestamps in ZIPs.
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, blob, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            stream.write(blob)
            digest.update(blob)
            files.append(dict(path=name, sizeBytes=len(blob), sha256=sha(blob)))
    part = dict(name=pack.name, sizeBytes=pack.stat().st_size, sha256=digest.hexdigest())
    require(part["sizeBytes"] <= 1_900_000_000, "Pack exceeds the single part limit")
    summary = dict(id="sfx", version=version, title=TITLE, assetCount=len(names), totalBytes=part["sizeBytes"])
    manifest = encode(dict(schema="sukuna.sound-pack", schemaVersion=2, **summary,
                           parts=[dict(**part, files=files)]))
    (out / "sfx.sound-pack.json").write_bytes(manifest)
    (out / "sfx-ATTRIBUTIONS.txt").write_bytes(report)
    (out / "release-pins.json").write_bytes(encode([dict(**summary, manifestName="sfx.sound-pack.json",
        manifestSizeBytes=len(manifest), manifestSha256=sha(manifest), parts=[part])]))
    sums = "".join(f"{sha(p.read_bytes())}  {p.name}\n" for p in sorted(out.iterdir()))
    (out / "SHA256SUMS").write_bytes(sums.encode())
    print(f"Built {len(names)} verified CC0 effects in {out}")


if __name__ == "__main__":
    build(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "dist")
