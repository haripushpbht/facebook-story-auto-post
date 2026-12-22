import os, json, re, time, subprocess, shutil, asyncio
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import edge_tts
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
OUT_ROOT = ROOT / "story_film_output"
TZ = ZoneInfo("Asia/Kolkata")
TEXT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-lite-image")
VOICE = os.getenv("TTS_VOICE", "hi-IN-MadhurNeural")
WIDTH, HEIGHT, FPS = 1280, 720, 24

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def make_film_package(client):
    prompt = """आप एक मौलिक हिंदी सिनेमाई कहानीकार, पटकथा लेखक और दृश्य निर्देशक हैं।
एक पूरी, भावनात्मक और मनोरंजक हिंदी कहानी बनाइए जिसे 8 से 12 मिनट की फिल्म में बदला जा सके।
कहानी की narration कुल 1050 से 1350 हिंदी शब्दों की हो। 12 से 14 क्रमवार scenes बनाइए।
हर scene में 75 से 115 शब्द की बोलने योग्य हिंदी narration हो। सभी narration को जोड़ने पर कहानी का पूरा घटनाक्रम बने।
शुरुआत के पहले 15 सेकंड में मजबूत hook, फिर पात्र/दुनिया, संघर्ष, बढ़ता तनाव, स्वाभाविक twist और संतोषजनक अंत हो।
कहानी मौलिक हो; अफवाह, झूठे ऐतिहासिक तथ्य, वास्तविक व्यक्ति पर अप्रमाणित आरोप, नफरत या अनावश्यक हिंसा न हो।
पूरी कहानी में पात्रों के नाम, उम्र, चेहरा, बाल, कपड़े और अन्य दृश्य पहचान एक जैसी रहें।
प्रत्येक scene के लिए image_prompt अंग्रेज़ी में लिखें: एक single cinematic film still, photorealistic, Indian cinema visual language, realistic lighting, 16:9 wide frame, no text, no letters, no subtitles, no watermark, no collage, clear composition.
एक अलग character_bible दें जिसमें मुख्य पात्रों के चेहरे, उम्र, शरीर, बाल, कपड़े, रंग और पहचान विस्तार से हों। हर image prompt इसी character bible के अनुरूप हो।
हर scene में camera/mood भी दृश्य prompt में शामिल करें। image prompt में एक ही निर्णायक क्षण दिखे, multiple panels नहीं।
YouTube के लिए आकर्षक लेकिन सटीक seo_title, 2-3 paragraph description, 8-12 tags और thumbnail_prompt दें। Thumbnail prompt में कहानी का मुख्य cinematic moment हो, बिना लिखावट के।
केवल valid JSON लौटाएँ, इस structure में:
{"title":"...","seo_title":"...","description":"...","tags":["..."],"character_bible":"...","thumbnail_prompt":"...","scenes":[{"narration":"...","image_prompt":"..."}]}
कुल narration 1050-1350 शब्द और scenes 12-14 हों।""".strip()
    response = client.models.generate_content(
        model=TEXT_MODEL, contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.9, max_output_tokens=16000)
    )
    data = json.loads(response.text)
    scenes = data.get("scenes", [])
    narration = "\n\n".join(s.get("narration", "").strip() for s in scenes)
    words = len(re.findall(r"\S+", narration))
    if not 12 <= len(scenes) <= 14:
        raise RuntimeError(f"Gemini ने {len(scenes)} scenes दिए; 12-14 आवश्यक हैं।")
    if not 1000 <= words <= 1450:
        raise RuntimeError(f"कहानी {words} शब्द की है; 1000-1450 आवश्यक हैं।")
    for i, scene in enumerate(scenes, 1):
        if not scene.get("narration") or not scene.get("image_prompt"):
            raise RuntimeError(f"Scene {i} में narration या image prompt अनुपस्थित है।")
    data["word_count"] = words
    return data

def generate_image(client, prompt, path):
    full_prompt = (
        "Create one premium cinematic still frame for a realistic Indian feature film. "
        "Photorealistic live-action, widescreen 16:9, rich but natural color grading, "
        "detailed environment, expressive faces, believable anatomy, cinematic lens and lighting. "
        "No text, no letters, no subtitles, no logos, no watermark, no split screen, no collage. "
        + prompt
    )
    last = None
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model=IMAGE_MODEL, contents=full_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                    image_config=types.ImageConfig(aspect_ratio="16:9")
                )
            )
            for part in response.parts:
                if getattr(part, "inline_data", None) is not None:
                    part.as_image().save(path)
                    return
            raise RuntimeError("Image model ने image output नहीं दिया।")
        except Exception as exc:
            last = exc
            if attempt == 3:
                break
            time.sleep(8 * (attempt + 1))
    raise RuntimeError(f"AI image generation विफल: {last}")

async def make_voice(text, path):
    communicate = edge_tts.Communicate(text=text, voice=VOICE, rate="-4%", pitch="-2Hz")
    await communicate.save(str(path))

def run_voice(text, path):
    asyncio.run(make_voice(text, path))

def ffprobe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

def render_scene(image_path, audio_path, output_path):
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    vf = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"zoompan=z='min(zoom+0.00035,1.10)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"drawtext=fontfile={font}:text='© Kapil Gangwar':fontcolor=white@0.78:"
        "fontsize=21:x=w-tw-30:y=h-th-24:box=1:boxcolor=black@0.25:boxborderw=7"
    )
    run([
        "ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(image_path),
        "-i", str(audio_path), "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast",
        "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(output_path)
    ])

def make_thumbnail(image_path, title, out_path):
    im = Image.open(image_path).convert("RGB")
    im = ImageOps.fit(im, (1280, 720), method=Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rectangle((0, 470, 1280, 720), fill=(0, 0, 0, 155))
    im = Image.alpha_composite(im.convert("RGBA"), overlay)
    d = ImageDraw.Draw(im)
    font_path = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"
    if not Path(font_path).exists():
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font = ImageFont.truetype(font_path, 54)
    lines, line = [], ""
    for word in title.split():
        test = (line + " " + word).strip()
        if d.textbbox((0, 0), test, font=font)[2] > 1160 and line:
            lines.append(line); line = word
        else:
            line = test
    if line: lines.append(line)
    y = 500
    for item in lines[:3]:
        d.text((55, y), item, font=font, fill=(255, 248, 230, 255), stroke_width=2, stroke_fill=(0,0,0,220))
        y += 66
    d.text((1040, 680), "© Kapil Gangwar", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20), fill=(255,255,255,230), anchor="rs")
    im.convert("RGB").save(out_path, quality=93)

def upload_youtube(video_path, data, thumbnail_path, visibility):
    if os.getenv("YOUTUBE_UPLOAD_ENABLED", "false").lower() != "true":
        return {"status": "preview_only", "reason": "YouTube upload जानबूझकर बंद है; पहले वीडियो की समीक्षा करें।"}
    raw = os.getenv("YOUTUBE_TOKEN_JSON")
    if not raw:
        return {"status": "not_configured", "reason": "YOUTUBE_TOKEN_JSON GitHub secret अभी नहीं जोड़ा गया।"}
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    credentials = Credentials.from_authorized_user_info(json.loads(raw), scopes=scopes)
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    body = {
        "snippet": {
            "title": data.get("seo_title") or data["title"],
            "description": data.get("description", "") + "\n\n© Kapil Gangwar",
            "tags": data.get("tags", [])[:15],
            "categoryId": "22",
            "defaultLanguage": "hi"
        },
        "status": {"privacyStatus": visibility, "selfDeclaredMadeForKids": False}
    }
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=True)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"YouTube upload: {int(status.progress() * 100)}%")
    video_id = response.get("id")
    if video_id and thumbnail_path.exists():
        try:
            youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg")).execute()
        except Exception as exc:
            print(f"Thumbnail upload skipped: {exc}")
    return {"status": "uploaded", "video_id": video_id, "url": f"https://youtu.be/{video_id}", "privacy": visibility}

def main():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg/FFprobe उपलब्ध नहीं हैं।")
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY GitHub secret आवश्यक है।")
    client = genai.Client(api_key=key)
    now = datetime.now(TZ)
    folder = OUT_ROOT / now.strftime("%Y-%m-%d_%H-%M-%S_IST")
    images_dir, audio_dir, clips_dir = folder / "images", folder / "audio", folder / "clips"
    for p in (images_dir, audio_dir, clips_dir):
        p.mkdir(parents=True, exist_ok=True)

    data = make_film_package(client)
    (folder / "story.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "narration.txt").write_text("\n\n".join(s["narration"] for s in data["scenes"]), encoding="utf-8")
    print(f"कहानी तैयार: {data['word_count']} शब्द, {len(data['scenes'])} scenes")

    for index, scene in enumerate(data["scenes"], 1):
        image_path = images_dir / f"scene-{index:02d}.png"
        audio_path = audio_dir / f"scene-{index:02d}.mp3"
        clip_path = clips_dir / f"scene-{index:02d}.mp4"
        prompt = data.get("character_bible", "") + "\nScene action: " + scene["image_prompt"]
        print(f"Scene {index}/{len(data['scenes'])}: AI visual")
        generate_image(client, prompt, image_path)
        run_voice(scene["narration"], audio_path)
        render_scene(image_path, audio_path, clip_path)

    concat_file = folder / "concat.txt"
    concat_file.write_text("".join(f"file '{p.resolve()}'\n" for p in sorted(clips_dir.glob("scene-*.mp4"))), encoding="utf-8")
    video_path = folder / "kapil-hindi-story-film.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", "-movflags", "+faststart", str(video_path)])

    thumbnail_path = folder / "thumbnail.jpg"
    make_thumbnail(images_dir / "scene-01.png", data["title"], thumbnail_path)
    duration = ffprobe_duration(video_path)
    if not 480 <= duration <= 780:
        print(f"चेतावनी: वीडियो अवधि {duration/60:.1f} मिनट है; 8-12 मिनट लक्ष्य से बाहर हो सकती है।")
    visibility = os.getenv("YOUTUBE_VISIBILITY", "unlisted")
    if visibility not in ("private", "unlisted", "public"):
        visibility = "unlisted"
    upload = upload_youtube(video_path, data, thumbnail_path, visibility)
    metadata = {
        "created_at": now.isoformat(), "title": data["title"], "word_count": data["word_count"],
        "scene_count": len(data["scenes"]), "duration_seconds": round(duration, 2),
        "image_model": IMAGE_MODEL, "voice": VOICE, "youtube_upload": upload
    }
    (folder / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False))
    print(f"वीडियो फ़ाइल: {video_path}")

if __name__ == "__main__":
    main()
