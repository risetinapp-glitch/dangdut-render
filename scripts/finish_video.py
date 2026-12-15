#!/usr/bin/env python3
"""Write title/description/chapters, optionally upload, update ledger.

Usage:
  finish_video.py VIDEO_DIR --title "..." --formula B --hook "..." \
      --palette hijau --layout "B tracklist kanan" \
      [--upload-folder DRIVE_FOLDER_ID] [--ledger LEDGER.json]

VIDEO_DIR must contain playlist.json with start_s per track (written by
make_video.py), the final video-*.mp4, and thumbnail-*.jpg.
Upload uses the Google Drive connector CLI when available and only
when --upload-folder is given. Ledger is updated only when given.
"""
import argparse
import glob
import json
import os
import re
import subprocess

DRIVE_CLI = "/opt/hatch/bin/hatch_gws_cli"


def timestamp(seconds):
    seconds = int(round(seconds))
    if seconds >= 3600:
        return (f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:"
                f"{seconds % 60:02d}")
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def upload(path, folder_id):
    result = subprocess.run(
        [DRIVE_CLI, "drive", "files", "create",
         "--params", json.dumps({"ignoreDefaultVisibility": True,
                                 "fields": "id,name,webViewLink,size"}),
         "--json", json.dumps({"name": os.path.basename(path),
                               "parents": [folder_id]}),
         "--upload", os.path.abspath(path)],
        capture_output=True, text=True, timeout=3600)
    print(path, result.returncode, result.stdout[-500:],
          result.stderr[-500:], flush=True)
    if result.returncode != 0:
        raise SystemExit(f"upload failed for {path}")
    match = re.search(r'"id"\s*:\s*"([^"]+)"', result.stdout)
    link = re.search(r"https://drive\.google\.com/[^\s\"']+", result.stdout)
    file_id = match.group(1) if match else None
    if file_id and not link:
        info = subprocess.run(
            [DRIVE_CLI, "drive", "files", "get",
             "--params", json.dumps(
                 {"fileId": file_id, "fields": "id,name,webViewLink,size"})],
            capture_output=True, text=True, timeout=120)
        link = re.search(r'"webViewLink"\s*:\s*"([^"]+)"', info.stdout)
        return file_id, link.group(1) if link else None
    return file_id, link.group(0) if link else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video_dir")
    parser.add_argument("--title", required=True)
    parser.add_argument("--formula", default="")
    parser.add_argument("--hook", default="")
    parser.add_argument("--palette", default="")
    parser.add_argument("--layout", default="")
    parser.add_argument("--upload-folder", default="")
    parser.add_argument("--ledger", default="")
    args = parser.parse_args()

    work = os.path.abspath(args.video_dir)
    os.chdir(work)
    playlist = json.load(open("playlist.json"))
    tracks = playlist["tracks"]
    num = playlist.get("video", "000")
    slug = playlist.get("slug", "mix")
    artist = playlist.get("artist", "Campuran")
    count = len(tracks)

    chapters = "\n".join(
        f"{timestamp(t['start_s'])} {t['artist']} - {t['title']}"
        for t in tracks)
    description = (
        f"{args.title}\n\n"
        f"Kumpulan {count} lagu dangdut lawas {artist} penuh kenangan, "
        "suasana hujan dari dalam ruangan hangat tempo dulu. "
        "Tanpa narasi, lagu full dengan transisi halus, cocok buat "
        "santai, kerja, dan nostalgia.\n\n"
        f"Daftar lagu:\n{chapters}\n\n"
        "#dangdutlawas #nostalgia #lagukenangan #fullalbum\n")
    text_name = f"judul-deskripsi-chapter-{num}.txt"
    open(text_name, "w").write(description)

    final = f"video-{num}-{slug}-1080p.mp4"
    thumbs = sorted(glob.glob("thumbnail-*.jpg"))
    if not os.path.exists(final) or not thumbs:
        raise SystemExit(f"missing final video or thumbnail in {work}")
    thumb = thumbs[0]
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
         "-show_entries", "stream=codec_type,width,height",
         "-of", "json", final]))
    duration = float(probe["format"]["duration"])
    size = int(probe["format"]["size"])
    video_stream = [s for s in probe["streams"]
                    if s["codec_type"] == "video"][0]
    if video_stream["width"] != 1920 or video_stream["height"] != 1080:
        raise SystemExit("final video is not 1920x1080")

    links = {}
    if args.upload_folder:
        if not os.path.exists(DRIVE_CLI):
            raise SystemExit("Drive CLI not available for upload")
        links["drive_video_id"], links["drive_video_link"] = upload(
            final, args.upload_folder)
        _, links["drive_thumbnail_link"] = upload(
            thumb, args.upload_folder)
        _, links["drive_description_link"] = upload(
            text_name, args.upload_folder)
        links["drive_folder_id"] = args.upload_folder

    if args.ledger:
        ledger_path = os.path.abspath(args.ledger)
        ledger = (json.load(open(ledger_path))
                  if os.path.exists(ledger_path) else {"videos": []})
        ledger["videos"] = [v for v in ledger["videos"]
                            if v.get("video") != num]
        entry = {
            "video": num,
            "type": "mix" if slug == "mix" else "single-artist",
            "artist": artist,
            "title": args.title,
            "title_formula": args.formula,
            "hook": args.hook,
            "thumbnail_layout": args.layout,
            "palette": args.palette,
            "badge": f"{count} LAGU LAWAS",
            "duration_s": duration,
            "resolution": "1920x1080",
            "file_size_bytes": size,
            "unique_scenes": True,
            "tracks": [
                {"track": t["track"], "title": t["title"],
                 "artist": t["artist"],
                 "scene_file": t.get("scene_file"),
                 "scene_hash": t.get("scene_hash"),
                 "drive_file_id": t.get("drive_file_id"),
                 "drive_file_name": t.get("drive_file_name")}
                for t in tracks],
        }
        entry.update(links)
        ledger["videos"].append(entry)
        ledger["videos"].sort(key=lambda v: v["video"])
        json.dump(ledger, open(ledger_path, "w"), indent=1,
                  ensure_ascii=False)

    print(json.dumps({"video": num, "title": args.title,
                      "duration_s": duration, "size": size,
                      "description_file": text_name, **links}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
