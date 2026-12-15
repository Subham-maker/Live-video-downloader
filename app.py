from flask import Flask, request, jsonify, send_from_directory
import yt_dlp

app = Flask(__name__)

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.post("/api/resolve")
def resolve():
    url = (request.get_json() or {}).get("url", "")
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "noplaylist": True}) as y:
            info = y.extract_info(url, download=False)
    except Exception:
        return jsonify(error="Could not read that link"), 400

    seen, formats = set(), []
    for f in sorted(info.get("formats", []), key=lambda x: x.get("height") or 0, reverse=True):
        if f.get("ext") == "mp4" and f.get("height") and f.get("vcodec") != "none" and f.get("acodec") != "none":
            label = f"MP4 {f['height']}p"
            if label in seen:
                continue
            seen.add(label)
            size = f.get("filesize") or f.get("filesize_approx")
            formats.append({"label": label, "detail": f"About {size // 1_000_000} MB" if size else "", "url": f["url"]})

    audio = [f for f in info.get("formats", []) if f.get("vcodec") == "none" and f.get("acodec") != "none"]
    if audio:
        best = max(audio, key=lambda f: f.get("abr") or 0)
        formats.append({"label": "Audio only", "detail": best.get("ext", ""), "url": best["url"]})

    secs = int(info.get("duration") or 0)
    return jsonify(
        title=info.get("title"), author=info.get("uploader"),
        thumbnail=info.get("thumbnail"),
        duration=f"{secs // 60}:{secs % 60:02d}", formats=formats[:5],
    )
