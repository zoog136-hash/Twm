#!/usr/bin/env python3
"""Fetch the user's private original client files from Google Drive by file ID.

Reads the restore list (원본_복원목록.json, byte-split original ZIPs) and the 523
files_info index from Drive, both pinned by SHA-256, then downloads only:
  * the chunks of the requested archive versions (each chunk SHA-256 checked,
    each joined archive SHA-256 checked; the base archive stays as ordered parts,
    which client523_source.py reads as one virtual file), and
  * the loose gap files listed in GAP (523 files whose version came from a patch
    the restore list does not hold), each checked by the files_info SHA-1.
`fetch` downloads (Drive, inside the token's hour); `verify` re-checks every
hash and joins the patch archives (no network, no token).
The Drive token comes from the DRIVE_TOKEN environment variable and is never
printed. Only counts and hashes are printed, never file names of the client.
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

RESTORE_ID = "1GRSXmhzUxTMkdPHMhJL3Mlr3DUMaeqrr"
RESTORE_SHA256 = "845c466b780123bc1c90245262c84efdb20b6f45a0ccc83872bb8e35ce7c2032"
FILES_INFO_ID = "1s_MDRtIE2-vvCRdQjYwXKnMSlcX04Ilb"
FILES_INFO_SHA256 = "fefb29fb8126f106e4d127b59a81459efc576d5a6eab8456b4c4988ae390f4dc"
# 523 files last changed in patches 509/514/518/521 (not in the restore list),
# from the user's loose uploads: client path -> Drive file ID.
GAP = {
    "Client/Data/Sprite625.dat": "1QOhCoAwBfDybIFDj5rXlfxA0K0zZLhRA",
    "Client/Data/Sprite626.dat": "1yE5gRtSx8nZjgzq9O6Z8_vIxGX8yVjui",
    "Client/Data/Sprite627.dat": "12DwUzNvXps2U3wq3wSTGMLzpze1Z4Ch4",
    "Client/Data/Sprite628.dat": "1BDX8BsMNn9AYHYBzPjTtlaL8vFVR-oLY",
    "Client/Data/Sprite629.dat": "1GRc3z3tI9pwxXZuqsp2MxrIxn7s8gfmN",
    "Client/Data/Sprite630.dat": "1TzU2OUCeC_cZ0CGEbBvX3AZpkeV3ylcs",
    "Client/Data/Sprite305.dat": "1zzx0mekB8pNSTgCaNrDtiXRCy6-ACjeF",
    "Client/Data/Sprite389.dat": "1f8JDoetc2ZIijesL9dpitWL1x3FLVKMK",
    "Client/Text/list_19.spr": "1ey5dnqCwwOaKm95IqC5i2_6uc_27KFHR",
    "Client/Text/list_22.spr": "1ON_Lr2a_kIsRfmZWWAbO_yBnxlsUZgch",
    "Client/Text/list_25.spr": "1tq7zDVSMMRuHBZxzHH3xvnoezApOSRE6",
    "Client/Text/list_27.spr": "1QY8sxW3Rfl4UgwYZAK8XJM2h05D-LjSq",
    "Client/Text/list_29.spr": "1arlGnBqPxnGxSfhtjDOUIFPr4Jb014Bm",
}


def fetch(file_id, target, token, hashers=()):
    url = f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true"
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
            size = 0
            hs = [h() for h in hashers]
            with urllib.request.urlopen(request, timeout=300) as response, open(target, "wb") as out:
                while block := response.read(1 << 20):
                    out.write(block); size += len(block)
                    for h in hs: h.update(block)
            return size, [h.hexdigest() for h in hs]
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            code = getattr(error, "code", None)
            if code in (401, 403):
                sys.exit(f"drive refused file (HTTP {code}); the token may have expired")
            time.sleep(5 * (attempt + 1))
    sys.exit("drive download failed after retries")


def verify(out, versions):
    """Re-check everything from the pinned restore list / files_info in `out`.

    Expects the chunk files v<version>.<NNN> and gap/<client path>. Joins patch
    archives into v<version>.zip (chunks removed) and writes plan.json.
    """
    if hashlib.sha256((out / "restore.json").read_bytes()).hexdigest() != RESTORE_SHA256: sys.exit("restore list differs from the pin")
    if hashlib.sha256((out / "files_info.json.523").read_bytes()).hexdigest() != FILES_INFO_SHA256: sys.exit("files_info differs from the pin")
    restore = json.loads((out / "restore.json").read_text(encoding="utf-8"))
    info = {f["path"]: f for f in json.loads((out / "files_info.json.523").read_text())["files"]}
    plan = {"base_parts": [], "patches": []}
    for archive in restore["archives"]:
        version = int(archive["version"])
        if version not in versions: continue
        joined = out / f"v{version}.zip"
        whole = hashlib.sha256(); total = 0; parts = []
        if version != 508 and joined.exists():
            with open(joined, "rb") as stream:
                while block := stream.read(1 << 20): whole.update(block); total += len(block)
        else:
            for index, chunk in enumerate(archive["chunks"]):
                part = out / f"v{version}.{index + 1:03d}"
                one = hashlib.sha256(); size = 0
                with open(part, "rb") as stream:
                    while block := stream.read(1 << 20): one.update(block); whole.update(block); size += len(block)
                if size != int(chunk["bytes"]) or one.hexdigest() != chunk["sha256"]: sys.exit(f"chunk {index + 1} of version {version} differs")
                total += size; parts.append(part)
        if total != int(archive["original_size_bytes"]) or whole.hexdigest() != archive["sha256"]: sys.exit(f"version {version} archive differs")
        if version == 508:
            plan["base_parts"] = [str(p) for p in parts]
        else:
            if parts:
                with open(joined, "wb") as dst:
                    for p in parts:
                        with open(p, "rb") as src:
                            while block := src.read(1 << 20): dst.write(block)
                        p.unlink()
            plan["patches"].append(str(joined))
        print(json.dumps({"version": version, "bytes": total, "sha256": archive["sha256"]}), flush=True)
    for path in GAP:
        target = out / "gap" / path
        body = target.read_bytes()
        if len(body) != int(info[path]["size"]) or hashlib.sha1(body).hexdigest() != info[path]["hash"]: sys.exit("a gap file differs from files_info")
    plan["gap_dir"] = str(out / "gap"); plan["files_info"] = str(out / "files_info.json.523")
    (out / "plan.json").write_text(json.dumps(plan))
    print(json.dumps({"gap_files": len(GAP), "base_parts": len(plan["base_parts"]), "patches": len(plan["patches"])}))


def fetch_all(out, versions):
    token = os.environ.get("DRIVE_TOKEN", "")
    if not token: sys.exit("DRIVE_TOKEN secret is not set (Twm > Settings > Secrets and variables > Actions > Repository secrets)")
    out.mkdir(parents=True, exist_ok=True)
    fetch(RESTORE_ID, out / "restore.json", token)
    fetch(FILES_INFO_ID, out / "files_info.json.523", token)
    restore = json.loads((out / "restore.json").read_text(encoding="utf-8"))
    if hashlib.sha256((out / "restore.json").read_bytes()).hexdigest() != RESTORE_SHA256: sys.exit("restore list differs from the pin")
    count = 0
    for archive in restore["archives"]:
        version = int(archive["version"])
        if version not in versions: continue
        for index, chunk in enumerate(archive["chunks"]):
            target = out / f"v{version}.{index + 1:03d}"
            size, (sha,) = fetch(chunk["drive_file_id"], target, token, (hashlib.sha256,))
            if size != int(chunk["bytes"]) or sha != chunk["sha256"]: sys.exit(f"chunk {index + 1} of version {version} differs")
            count += 1
    for path, file_id in GAP.items():
        target = out / "gap" / path; target.parent.mkdir(parents=True, exist_ok=True)
        fetch(file_id, target, token)
    print(json.dumps({"chunks": count, "gap_files": len(GAP)}), flush=True)


def main():
    command, out, versions = sys.argv[1], Path(sys.argv[2]), {int(v) for v in sys.argv[3].split(",")}
    if command == "fetch":
        fetch_all(out, versions)
    elif command == "verify":
        verify(out, versions)
    else:
        sys.exit("usage: drive_originals.py fetch|verify OUT VERSIONS")


if __name__ == "__main__":
    main()
