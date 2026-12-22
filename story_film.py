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
VOICE = os.getenv("TTS_VOICE", "hi-IN-MadhurNeural")
WIDTH, HEIGHT, FPS = 1280, 720, 24

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def offline_story_package():
    """A deterministic original devotional story for Gemini outages."""
    scenes = [
        {"narration":"वृंदावन में माधव नाम का सत्तर वर्षीय कुम्हार रहता था। वह हर दिन बाँके बिहारी के मंदिर के लिए मिट्टी के दीपक बनाता। एक वर्ष सूखा पड़ा और उसके घर में तेल तक नहीं बचा। फिर भी उसने मंदिर की सेवा नहीं छोड़ी। एक शाम पुजारी ने पूछा—बाबा, अपने घर में अँधेरा है, फिर भी मंदिर के लिए दीपक क्यों बनाते हो?","image_prompt":"Elderly grey-bearded Indian potter shaping clay oil lamps on a wheel in a humble Vrindavan courtyard at dawn, photorealistic devotional cinema."},
        {"narration":"माधव ने शांत स्वर में कहा—ये दीपक मेरे नहीं, मेरे ठाकुर के हैं। उसी रात भयंकर आँधी और वर्षा आई। मंदिर के आँगन के सभी दीपक बुझ गए। गर्भगृह तक जाने वाली पत्थर की सीढ़ियाँ अँधेरे में डूब गईं। पुजारी ने गाँव वालों को पुकारा, लेकिन तूफान के कारण कोई बाहर आने का साहस नहीं कर पाया।","image_prompt":"Ancient Krishna temple courtyard in Vrindavan during a fierce monsoon storm at night, extinguished clay lamps and rain-soaked stone steps, dramatic wide shot."},
        {"narration":"माधव ने अपनी झोंपड़ी में बचा हुआ आखिरी तेल एक छोटी शीशी में डाला। उसने सूती बातियाँ और कुछ मिट्टी के दीपक टोकरी में रखे। बाहर हवा इतनी तेज थी कि दरवाजा खोलना कठिन हो रहा था। फिर भी वह अपनी पुरानी शॉल कसकर लपेटकर मंदिर की ओर चल पड़ा। हर कदम पर कीचड़ उसके पैरों से चिपक रहा था।","image_prompt":"Elderly Indian potter in simple dhoti and shawl walking through a rain-soaked Vrindavan lane at night, protecting a basket of clay lamps, temple ahead."},
        {"narration":"मंदिर के द्वार पर पुजारी सीढ़ियों पर बैठे चिंतित थे। माधव ने बिना शिकायत किए एक दीपक में तेल डाला और बाती जलाई। हवा ने लौ बुझा दी। उसने दोनों हथेलियों से उसे ढँका और फिर प्रयास किया। धीरे-धीरे सीढ़ियों पर सुनहरी रोशनी फैलने लगी। पुजारी ने देखा कि बूढ़े कुम्हार के हाथ ठंड से काँप रहे थे।","image_prompt":"Close cinematic scene of an elderly potter shielding a tiny flame with cupped hands while lighting clay diyas on wet stone steps of an ancient Krishna temple."},
        {"narration":"पुजारी ने पूछा—बाबा, तुम्हारे पास अपने घर के लिए भी तेल नहीं, फिर यह सब क्यों? माधव ने कहा—जिसके नाम का दीपक जलाता हूँ, वही मेरे घर का सहारा है। तभी गर्भगृह की ओर से एक बालक की मधुर आवाज आई—बाबा, एक दीपक मेरे लिए भी। पुजारी ने भीतर देखा, पर वहाँ कोई नहीं था।","image_prompt":"Elderly potter and temple priest looking toward the doorway of a softly illuminated Krishna sanctum, a single diya glowing in foreground, respectful devotional atmosphere."},
        {"narration":"माधव ने सबसे छोटा दीपक गर्भगृह की देहरी पर रख दिया। बाहर तूफान अब भी गरज रहा था, लेकिन उस दीपक की लौ स्थिर रही। पुजारी देर तक उसे देखते रहे। माधव ने सिर झुकाया और मंदिर की सीढ़ियों पर बैठ गया। उसके पास न धन था, न कोई चमत्कार माँगने की इच्छा—बस अपने ठाकुर के प्रति अटूट प्रेम था।","image_prompt":"A small clay diya burning steadily at the threshold of a Krishna sanctum while rain and wind rage outside, elderly potter seated nearby, cinematic composition."},
        {"narration":"सुबह वर्षा थमी तो गाँव के लोग मंदिर पहुँचे। उन्होंने माधव की खाली तेल की शीशी और भीगे वस्त्र देखे। किसी ने उसके घर के लिए अनाज दिया, किसी ने तेल और किसी ने नई मिट्टी। माधव ने सबको धन्यवाद दिया, लेकिन सबसे पहले मंदिर के लिए नए दीपक बनाने बैठ गया। इस बार गाँव के बच्चे भी उसके पास आकर मिट्टी गूँधने लगे।","image_prompt":"After monsoon rain at sunrise, Vrindavan villagers and children bring grain, oil and fresh clay to an elderly potter outside his humble home, warm hopeful cinematic light."},
        {"narration":"कुछ दिनों बाद पुजारी ने माधव से पूछा—उस रात तुम्हें डर नहीं लगा? माधव बोला—डर तो लगा था, महाराज, पर सेवा का संकल्प उससे बड़ा था। मुझे किसी चमत्कार की चाह नहीं थी। मैं बस अपने ठाकुर के घर का अँधेरा नहीं देख सकता था। पुजारी ने उन हाथों को प्रणाम किया जिन पर मिट्टी, श्रम और भक्ति के निशान थे।","image_prompt":"An elderly temple priest respectfully bowing to the clay-stained hands of a grey-bearded potter in a peaceful Vrindavan temple courtyard, morning golden light."},
        {"narration":"दीपावली की रात मंदिर की सीढ़ियों पर हजारों दीपक जले। पुजारी ने सबसे पहले वही छोटा दीपक जलाया जो माधव ने आँधी वाली रात देहरी पर रखा था। माधव पीछे खड़ा चुपचाप देखता रहा। उसकी आँखों में शांति थी। उसे अनुभव हुआ कि सच्ची भक्ति केवल माँगने में नहीं, प्रेम से अपना छोटा-सा कर्तव्य निभाते रहने में भी है।","image_prompt":"Diwali evening at a traditional Vrindavan Krishna temple with rows of clay diyas glowing on stone steps, elderly potter watching peacefully among villagers, cinematic wide shot."}
    ]
    narration = "\n\n".join(s["narration"] for s in scenes)
    words = len(re.findall(r"\S+", narration))
    return {
        "title":"माधव का आखिरी दीपक",
        "seo_title":"माधव का आखिरी दीपक | हृदय छू लेने वाली कृष्ण भक्ति कथा",
        "description":"वृंदावन के एक वृद्ध कुम्हार की सेवा और कृष्ण-भक्ति की मौलिक कथा। आँधी, अँधेरी मंदिर-सीढ़ियाँ और एक छोटा-सा दीपक—सच्ची श्रद्धा का अर्थ क्या है?\n\n© Bhakti Sur",
        "tags":["Bhakti Sur","Krishna Bhakti","Vrindavan Story","Devotional Hindi Story","Bhakti Kahani","Shri Krishna"],
        "character_bible":"माधव: लगभग 70 वर्षीय दुबला-पतला भारतीय कुम्हार, सफेद-धूसर दाढ़ी, शांत झुर्रियों वाला चेहरा, क्रीम धोती और हल्की भूरी शॉल। पुजारी: लगभग 55 वर्षीय भारतीय पुरुष, माथे पर तिलक, सफेद धोती और केसरिया अंगवस्त्र। हर दृश्य में रूप और वस्त्र समान रहें।",
        "thumbnail_prompt":"An elderly grey-bearded Indian potter holding a glowing clay diya at the steps of an ancient Vrindavan Krishna temple during a storm, emotional photorealistic devotional cinema, no text.",
        "scenes":scenes,
        "word_count":words
    }
def make_film_package(client):
    prompt = """आप एक मौलिक हिंदी सिनेमाई कहानीकार, पटकथा लेखक और दृश्य निर्देशक हैं।
केवल मौलिक भक्ति-प्रधान devotional stories लिखें: श्रीकृष्ण, शिव, राम, हनुमान, देवी, संतों, भक्तों, मंदिर-सेवा, करुणा, नाम-स्मरण और श्रद्धा पर। सामान्य गैर-भक्ति कहानियाँ बिल्कुल नहीं। हर बार नया पात्र, संघर्ष, स्थान और भावनात्मक मोड़ हो। कहानी को शास्त्रों की प्रमाणित घटना बताकर झूठे तथ्य न गढ़ें। कथावाचन गंभीर, गहरा, शांत और अनुभवी वृद्ध कथावाचक जैसा हो। हर scene में स्पष्ट पात्र, क्रिया, स्थान, समय, वस्तुएँ और वातावरण दें ताकि उसे आसानी से visualize किया जा सके। एक पूरी, भावनात्मक और मनोरंजक हिंदी कहानी बनाइए जिसे लगभग 5 मिनट की फिल्म में बदला जा सके।
कहानी की narration कुल 550 से 650 हिंदी शब्दों की हो। 8 से 10 क्रमवार scenes बनाइए।
हर scene में लगभग 55 से 85 शब्द की बोलने योग्य हिंदी narration हो। सभी narration को जोड़ने पर कहानी का पूरा घटनाक्रम बने।
शुरुआत के पहले 15 सेकंड में मजबूत hook, फिर पात्र/दुनिया, संघर्ष, बढ़ता तनाव, स्वाभाविक twist और संतोषजनक अंत हो।
कहानी मौलिक हो; अफवाह, झूठे ऐतिहासिक तथ्य, वास्तविक व्यक्ति पर अप्रमाणित आरोप, नफरत या अनावश्यक हिंसा न हो।
पूरी कहानी में पात्रों के नाम, उम्र, चेहरा, बाल, कपड़े और अन्य दृश्य पहचान एक जैसी रहें।
प्रत्येक scene के लिए image_prompt अंग्रेज़ी में लिखें: एक single cinematic film still, photorealistic, Indian cinema visual language, realistic lighting, 16:9 wide frame, no text, no letters, no subtitles, no watermark, no collage, clear composition.
एक अलग character_bible दें जिसमें मुख्य पात्रों के चेहरे, उम्र, शरीर, बाल, कपड़े, रंग और पहचान विस्तार से हों। हर image prompt इसी character bible के अनुरूप हो।
हर scene में camera/mood भी दृश्य prompt में शामिल करें। image prompt में एक ही निर्णायक क्षण दिखे, multiple panels नहीं।
YouTube के लिए आकर्षक लेकिन सटीक seo_title, 2-3 paragraph description, 8-12 tags और thumbnail_prompt दें। Thumbnail prompt में कहानी का मुख्य cinematic moment हो, बिना लिखावट के।
केवल valid JSON लौटाएँ, इस structure में:
{"title":"...","seo_title":"...","description":"...","tags":["..."],"character_bible":"...","thumbnail_prompt":"...","scenes":[{"narration":"...","image_prompt":"..."}]}
कुल narration 550-650 शब्द और scenes 8-10 हों।""".strip()
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model=TEXT_MODEL, contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.9, max_output_tokens=16000)
            )
            data = json.loads(response.text)
            scenes = data.get("scenes", [])
            narration = "\n\n".join(s.get("narration", "").strip() for s in scenes)
            words = len(re.findall(r"\S+", narration))
            if not 8 <= len(scenes) <= 10:
                raise RuntimeError(f"Gemini ने {len(scenes)} scenes दिए; 8-10 आवश्यक हैं।")
            if not 500 <= words <= 700:
                raise RuntimeError(f"कहानी {words} शब्द की है; 500-700 आवश्यक हैं।")
            for i, scene in enumerate(scenes, 1):
                if not scene.get("narration") or not scene.get("image_prompt"):
                    raise RuntimeError(f"Scene {i} में narration या image prompt अनुपस्थित है।")
            data["word_count"] = words
            print(f"कहानी Gemini से तैयार: {words} शब्द")
            return data
        except Exception as exc:
            code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            if code not in (429, 500, 502, 503, 504):
                raise
            if attempt < 3:
                wait = 10 * (2 ** attempt)
                print(f"Gemini अस्थायी रूप से व्यस्त (HTTP {code}); {wait} सेकंड बाद पुनः प्रयास {attempt + 2}/4...")
                time.sleep(wait)
    print("Gemini text सेवा लगातार व्यस्त है; built-in offline Hindi story fallback इस्तेमाल होगी।")
    return offline_story_package()

IMAGE_SOURCES = []

def make_local_cinematic_visual(prompt, path):
    """Offline fallback: create a clean, text-free illustrated cinematic frame with Pillow."""
    import hashlib
    w, h = WIDTH, HEIGHT
    digest = hashlib.sha256(prompt.encode("utf-8")).digest()
    sky_top = (18 + digest[0] % 24, 30 + digest[1] % 30, 52 + digest[2] % 35)
    sky_bottom = (190 + digest[3] % 35, 105 + digest[4] % 35, 65 + digest[5] % 35)
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        col = tuple(int(sky_top[i] * (1-t) + sky_bottom[i] * t) for i in range(3))
        for x in range(w):
            px[x, y] = col
    d = ImageDraw.Draw(im, "RGBA")
    # distant hills and foreground
    d.polygon([(0,470),(180,330),(360,450),(560,300),(790,455),(1010,325),(1280,460),(1280,720),(0,720)], fill=(23,42,43,255))
    d.polygon([(0,550),(230,430),(430,560),(690,410),(930,555),(1120,435),(1280,540),(1280,720),(0,720)], fill=(17,32,32,255))
    # warm cinematic sun / moon
    d.ellipse((930,105,1090,265), fill=(255,205,130,220))
    # distant village homes
    for x in (90, 1080):
        d.rectangle((x,500,x+125,600), fill=(55,39,31,255))
        d.polygon([(x-18,505),(x+62,430),(x+143,505)], fill=(35,28,26,255))
    # central devotional temple with shikhara, entrance and glowing diya
    d.rectangle((455,455,825,690), fill=(116,91,68,255), outline=(205,174,128,255), width=7)
    d.polygon([(430,470),(640,300),(850,470)], fill=(83,59,49,255), outline=(205,174,128,255))
    d.polygon([(565,390),(640,245),(715,390)], fill=(104,72,54,255), outline=(211,177,125,255))
    d.rectangle((595,545,685,690), fill=(24,20,22,255))
    d.ellipse((620,510,660,550), fill=(255,190,85,245))
    d.line((640,500,640,535), fill=(255,230,165,255), width=5)
    d.polygon([(500,690),(780,690),(850,720),(430,720)], fill=(76,65,55,255))
    # two human silhouettes
    for x, scale in ((420,1.0),(830,0.88)):
        head=int(22*scale); body=int(105*scale)
        d.ellipse((x-head, 390-head, x+head, 390+head), fill=(18,19,22,255))
        d.polygon([(x-34*scale,420),(x+34*scale,420),(x+48*scale,420+body),(x-48*scale,420+body)], fill=(20,22,25,255))
    # subtle vignette
    vignette = Image.new("L", (w,h), 0)
    vd = ImageDraw.Draw(vignette)
    vd.ellipse((-220,-160,w+220,h+220), fill=220)
    vignette = Image.eval(vignette, lambda v: 255-v)
    dark = Image.new("RGB",(w,h),(0,0,0))
    im = Image.composite(dark, im, vignette)
    im.save(path, quality=92)
    return {"provider":"local-pillow-fallback","license":"locally generated procedural illustration"}

def generate_image(prompt, path):
    """Use free Wikimedia Commons images; fall back to a locally rendered visual. No paid image API."""
    import requests
    import re
    words = re.findall(r"[A-Za-z]{3,}", prompt)
    stop = {"the","and","with","from","into","young","indian","cinematic","realistic","detail","lighting","wide","shot","scene","film","still","background"}
    keywords = []
    for word in words:
        low = word.lower()
        if low not in stop and low not in keywords:
            keywords.append(low)
        if len(keywords) >= 5:
            break
    query = " ".join(keywords) or "Indian village"
    api = "https://commons.wikimedia.org/w/api.php"
    headers = {"User-Agent":"KapilStoryFilm/1.0 (educational story-video project)"}
    try:
        response = requests.get(api, params={
            "action":"query", "generator":"search", "gsrsearch":query,
            "gsrnamespace":6, "gsrlimit":12, "prop":"imageinfo",
            "iiprop":"url|extmetadata", "iiurlwidth":1280, "format":"json"
        }, headers=headers, timeout=25)
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        candidates = sorted(pages.values(), key=lambda p: p.get("index", 999))
        for page in candidates:
            info = (page.get("imageinfo") or [{}])[0]
            url = info.get("thumburl") or info.get("url")
            if not url:
                continue
            img_response = requests.get(url, headers=headers, timeout=35)
            img_response.raise_for_status()
            from io import BytesIO
            im = Image.open(BytesIO(img_response.content)).convert("RGB")
            im = ImageOps.fit(im, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)
            im.save(path, quality=93)
            meta = info.get("extmetadata", {})
            source = {
                "provider":"Wikimedia Commons",
                "title":page.get("title",""),
                "url":info.get("descriptionurl",""),
                "license":(meta.get("LicenseShortName") or {}).get("value","License not specified in metadata"),
                "artist":(meta.get("Artist") or {}).get("value","")
            }
            IMAGE_SOURCES.append(source)
            print(f"Commons visual selected: {page.get('title','image')}")
            return source
    except Exception as exc:
        print(f"Wikimedia Commons unavailable for this scene; local visual fallback: {exc}")
    source = make_local_cinematic_visual(prompt, path)
    IMAGE_SOURCES.append(source)
    print("स्थानीय offline cinematic illustration तैयार")
    return source

async def make_voice(text, path, voice):
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="-12%", pitch="-6Hz")
    # A stalled/closed Edge TTS websocket must not hang the whole GitHub runner.
    await asyncio.wait_for(communicate.save(str(path)), timeout=75)

def run_voice(text, path):
    """Retry transient Edge TTS failures, then try a second Hindi voice.

    Never substitute silent audio: if every voice fails, stop the film so an
    incomplete or narration-free video can never reach the upload stage.
    """
    configured = VOICE.strip() or "hi-IN-MadhurNeural"
    voices = []
    for voice in (configured, "hi-IN-MadhurNeural"):
        if voice not in voices:
            voices.append(voice)

    failures = []
    for voice in voices:
        for attempt in range(1, 4):
            try:
                if path.exists():
                    path.unlink()
                print(f"Hindi voice: {voice}, प्रयास {attempt}/3")
                asyncio.run(make_voice(text, path, voice))
                if not path.exists() or path.stat().st_size < 1000:
                    raise RuntimeError("TTS ने खाली या बहुत छोटी audio file बनाई।")
                print(f"आवाज़ तैयार: {voice}")
                return voice
            except Exception as exc:
                failures.append(f"{voice} प्रयास {attempt}: {type(exc).__name__}: {exc}")
                if path.exists():
                    path.unlink()
                if attempt < 3:
                    wait = (5, 15, 30)[attempt - 1]
                    print(f"TTS अस्थायी रूप से विफल; {wait} सेकंड बाद पुनः प्रयास...")
                    time.sleep(wait)
                else:
                    print(f"{voice} उपलब्ध नहीं; अगली हिंदी आवाज़ आजमाई जाएगी।")

    detail = "\n".join(failures[-6:])
    raise RuntimeError(
        "सभी हिंदी TTS प्रयास विफल रहे। वीडियो रोक दिया गया है; "
        "कोई अधूरा वीडियो अपलोड नहीं होगा। अंतिम त्रुटियाँ:\n" + detail
    )

def ffprobe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

def _srt_time(seconds):
    millis = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(millis, 3600000)
    minutes, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"

def make_scene_subtitles(narration, audio_path, subtitle_path):
    """Create timed Hindi phrase captions, synced proportionally to scene narration."""
    duration = ffprobe_duration(audio_path)
    words = narration.split()
    chunks, current = [], []
    for word in words:
        current.append(word)
        # Keep each caption short enough to read on a 16:9 screen.
        if len(current) >= 8 or re.search(r"[।!?]$", word):
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    total_words = max(1, sum(len(x.split()) for x in chunks))
    elapsed, entries = 0.0, []
    for index, chunk in enumerate(chunks, 1):
        span = duration * len(chunk.split()) / total_words
        start = elapsed
        end = duration if index == len(chunks) else min(duration, elapsed + span)
        entries.append(f"{index}\n{_srt_time(start)} --> {_srt_time(end)}\n{chunk}\n")
        elapsed = end
    subtitle_path.write_text("\n".join(entries), encoding="utf-8-sig")

def render_scene(image_path, audio_path, subtitle_path, output_path):
    # Noto Devanagari captions: bold, warm gold, dark translucent panel and clear outline.
    subtitle_filter = (
        f"subtitles=filename='{subtitle_path.as_posix()}':"
        "force_style='FontName=Noto Sans Devanagari,FontSize=27,"
        "Bold=1,PrimaryColour=&H0000D7FF,OutlineColour=&H00101010,"
        "BackColour=&H99000000,BorderStyle=3,Outline=2,Shadow=1,"
        "Alignment=2,MarginL=70,MarginR=70,MarginV=42'"
    )
    vf = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"zoompan=z='min(zoom+0.00035,1.10)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
        + subtitle_filter + ","
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
        "text='© Bhakti Sur':fontcolor=white@0.78:"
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
    d.text((1040, 680), "© Bhakti Sur", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20), fill=(255,255,255,230), anchor="rs")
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
    credits = []
    seen = set()
    for source in IMAGE_SOURCES:
        if source.get("provider") == "Wikimedia Commons" and source.get("url") and source["url"] not in seen:
            seen.add(source["url"])
            credits.append(
                f'{source.get("title", "Wikimedia Commons image")} | {source.get("artist", "Author not listed")} | '
                f'{source.get("license", "License details unavailable")} | {source["url"]}'
            )
    credit_text = "\n\nImage credits (Wikimedia Commons):\n" + "\n".join(credits) if credits else ""
    body = {
        "snippet": {
            "title": data.get("seo_title") or data["title"],
            "description": data.get("description", "") + "\n\n© Bhakti Sur" + credit_text,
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
        subtitle_path = folder / "subtitles" / f"scene-{index:02d}.srt"
        subtitle_path.parent.mkdir(parents=True, exist_ok=True)
        prompt = data.get("character_bible", "") + "\nScene action: " + scene["image_prompt"]
        print(f"Scene {index}/{len(data['scenes'])}: free visual search / local illustration")
        generate_image(prompt, image_path)
        run_voice(scene["narration"], audio_path)
        make_scene_subtitles(scene["narration"], audio_path, subtitle_path)
        render_scene(image_path, audio_path, subtitle_path, clip_path)

    concat_file = folder / "concat.txt"
    concat_file.write_text("".join(f"file '{p.resolve()}'\n" for p in sorted(clips_dir.glob("scene-*.mp4"))), encoding="utf-8")
    video_path = folder / "kapil-hindi-story-film.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", "-movflags", "+faststart", str(video_path)])

    thumbnail_path = folder / "thumbnail.jpg"
    make_thumbnail(images_dir / "scene-01.png", data["title"], thumbnail_path)
    duration = ffprobe_duration(video_path)
    if not 270 <= duration <= 330:
        print(f"चेतावनी: वीडियो अवधि {duration/60:.1f} मिनट है; लगभग 5 मिनट के लक्ष्य से बाहर है।")
    visibility = os.getenv("YOUTUBE_VISIBILITY", "unlisted")
    if visibility not in ("private", "unlisted", "public"):
        visibility = "unlisted"
    upload = upload_youtube(video_path, data, thumbnail_path, visibility)
    metadata = {
        "created_at": now.isoformat(), "title": data["title"], "word_count": data["word_count"],
        "scene_count": len(data["scenes"]), "duration_seconds": round(duration, 2),
        "image_source": "Wikimedia Commons with local Pillow fallback", "image_sources": IMAGE_SOURCES, "voice": VOICE, "youtube_upload": upload
    }
    (folder / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False))
    print(f"वीडियो फ़ाइल: {video_path}")

if __name__ == "__main__":
    main()
