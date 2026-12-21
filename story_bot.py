import os, json, re, random, time
from datetime import datetime
from zoneinfo import ZoneInfo
from difflib import SequenceMatcher
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from google import genai
from google.genai import types
import requests
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
OUT_ROOT = ROOT / "facebook_output"
HISTORY_FILE = ROOT / "story_history.json"
TZ = ZoneInfo("Asia/Kolkata")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
THEMES = ["रहस्य और मानवीय रिश्ते", "संघर्ष से आत्मसम्मान", "परिवार और त्याग", "ऐतिहासिक प्रेरक कथा", "गाँव का अनकहा सच", "मनोवैज्ञानिक सस्पेंस", "दोस्ती और विश्वास", "नैतिक दुविधा", "आम आदमी का असाधारण निर्णय"]

def load_history():
    try: return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception: return []

def word_count(s):
    return len(re.findall(r"\S+", s.strip()))

def fetch_trending_topics():
    """Read India's public Google Trends RSS; fail safely if unavailable."""
    url = "https://trends.google.com/trending/rss?geo=IN"
    try:
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        topics = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            if title and title not in topics:
                topics.append(title)
            if len(topics) >= 12:
                break
        print(f"भारत के ट्रेंडिंग विषय मिले: {len(topics)}")
        return topics
    except Exception as exc:
        print(f"Trending feed उपलब्ध नहीं; सामान्य विषयों से काम जारी: {exc}")
        return []

def make_prompt(theme, history, trends):
    trend_context = "\n".join(f"- {topic}" for topic in trends[:12]) or "इस समय कोई भरोसेमंद ट्रेंडिंग डेटा उपलब्ध नहीं है।"
    recent = "\n".join(f"- {x.get('title','')}: {x.get('plot','')}" for x in history[-15:])
    return f"""आप एक अनुभवी, मौलिक हिंदी कथा-लेखक हैं। आज की थीम: {theme}
भारत के हालिया सार्वजनिक ट्रेंड संकेत (केवल प्रासंगिक हों तभी उपयोग करें):
{trend_context}
कहानी को किसी ट्रेंड में जबरदस्ती न ढालें। ट्रेंड का उपयोग केवल तभी करें जब वह कहानी के विषय से स्वाभाविक रूप से जुड़ता हो; अफवाह, भ्रामक दावा, राजनीतिक उकसावा या असत्यापित खबर को तथ्य की तरह न लिखें।
हाल की कहानियों के शीर्षक/कथानक से पात्र, केंद्रीय संघर्ष, घटनाक्रम, ट्विस्ट और अंत दोहराना मना है:
{recent or 'कोई पुरानी कहानी उपलब्ध नहीं।'}
एक पूर्ण, साहित्यिक लेकिन सहज हिंदी कहानी लिखें। कहानी का लक्ष्य 550–600 हिंदी शब्द रखें। 450 से कम की कहानी स्वीकार्य नहीं होगी। कहानी को छोटा करके समाप्त न करें। प्रत्येक दृश्य, संवाद और उसके परिणाम को पूरा विकसित करें।
शब्द संख्या पूरी करने के लिए घटनाओं को विस्तार दें: पात्रों की स्पष्ट प्रेरणा, दृश्य/माहौल, स्वाभाविक संवाद, भावनात्मक प्रतिक्रिया, निर्णय के परिणाम और रहस्य के संकेत शामिल करें। अनावश्यक दोहराव या भराव न लिखें।
पहली दो पंक्तियों में तीखा हुक हो; जीवंत पात्र, स्वाभाविक संवाद, भावनात्मक गहराई और लगातार बढ़ता सस्पेंस हो।
बीच में तर्कसंगत और पहले से सूक्ष्म संकेतों वाला मोड़ हो। अंत संतोषजनक, यादगार और उपदेशात्मक भाषण से मुक्त हो।
उत्तर देने से पहले केवल कहानी के शब्द गिनें (शीर्षक, कैप्शन और hashtags नहीं)। 550–600 शब्द पूरे होने तक कहानी को स्वाभाविक रूप से विस्तार दें। कहानी का अंत तभी लिखें जब मुख्य संघर्ष, मोड़ और परिणाम पूरी तरह विकसित हो जाएँ।
नकली ऐतिहासिक तथ्य, घिसे-पिटे वाक्य, अनावश्यक हिंसा या कॉपी की हुई शैली नहीं।
शीर्षक विशिष्ट हो। कैप्शन 1-2 वाक्य का हो और अंत में सहज चर्चा-प्रश्न हो। 3 से 5 प्रासंगिक hashtags दें।
SEO के लिए seo_title (स्पष्ट, आकर्षक, कहानी से सटीक मेल), seo_keywords (5-8 छोटे खोज-वाक्यांशों की सूची) भी दें। लोकप्रिय शब्द केवल तभी जोड़ें जब कहानी से सचमुच संबंधित हों; keyword stuffing न करें।
केवल वैध JSON लौटाएँ: {{"title":"...","story":"...","caption":"...","hashtags":["#..."],"seo_title":"...","seo_keywords":["..."],"plot_summary":"कथानक का 2 वाक्य सार"}}"""

def generate_story():
    key = os.getenv("GEMINI_API_KEY")
    if not key: raise RuntimeError("GEMINI_API_KEY repository secret सेट नहीं है।")
    client = genai.Client(api_key=key)
    history = load_history()
    trends = fetch_trending_topics()
    last_error = "अज्ञात गुणवत्ता त्रुटि"
    for story_attempt in range(5):
        theme = random.choice(THEMES)
        # Retry temporary Gemini capacity/rate-limit/server errors with backoff.
        response = None
        for api_attempt in range(4):
            try:
                response = client.models.generate_content(
                    model=MODEL, contents=make_prompt(theme, history, trends),
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.9, max_output_tokens=8192))
                break
            except Exception as api_error:
                status = getattr(api_error, "code", None) or getattr(api_error, "status_code", None)
                temporary = status in (429, 500, 502, 503, 504) or any(
                    marker in str(api_error).upper()
                    for marker in ("429", "500", "502", "503", "504", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL")
                )
                if not temporary or api_attempt == 3:
                    raise
                wait_seconds = 5 * (2 ** api_attempt)
                print(f"Gemini अस्थायी रूप से व्यस्त है; {wait_seconds} सेकंड बाद पुनः प्रयास ({api_attempt + 1}/4)।")
                time.sleep(wait_seconds)
        if response is None:
            raise RuntimeError("Gemini से उत्तर प्राप्त नहीं हुआ।")
        try:
            data = json.loads(response.text)
            title, story = data["title"].strip(), data["story"].strip()
            wc = word_count(story)
            # If Gemini returns a short draft, explicitly expand the same plot before rejecting it.
            if wc < 450:
                print(f"कहानी छोटी है ({wc} शब्द); उसी कथानक को विस्तार दिया जा रहा है।")
                expand_prompt = f"""आप वरिष्ठ हिंदी कथा-संपादक हैं। नीचे दी गई कहानी का कथानक, पात्र, घटनाओं का क्रम, रहस्य और मूल अंत बिल्कुल सुरक्षित रखें। इसे स्वाभाविक रूप से 550–600 हिंदी शब्दों तक विस्तार दें। केवल filler या दोहराव न जोड़ें। पात्रों की प्रेरणा, वातावरण, स्वाभाविक संवाद, भावनात्मक प्रतिक्रियाएँ, रहस्य के संकेत और निर्णयों के परिणाम विस्तार से दिखाएँ। कहानी का संतोषजनक अंत बनाए रखें। केवल कहानी लौटाएँ, कोई टिप्पणी या शीर्षक नहीं।\n\nशीर्षक: {title}\nमौजूदा कहानी ({wc} शब्द):\n{story}"""
                expanded = client.models.generate_content(
                    model=MODEL, contents=expand_prompt,
                    config=types.GenerateContentConfig(temperature=0.75, max_output_tokens=8192))
                expanded_story = (expanded.text or "").strip()
                if expanded_story:
                    story = expanded_story
                    data["story"] = story
                    wc = word_count(story)
            if not 450 <= wc <= 650: raise ValueError(f"शब्द संख्या {wc}; सीमा 450–650 है")
            if len(title) < 5 or len(story.splitlines()) < 5: raise ValueError("शीर्षक या कहानी संरचना अधूरी है")
            if len(re.findall(r'[.!?।]', story)) < 12: raise ValueError("कहानी में पर्याप्त वाक्य नहीं हैं")
            paragraphs = [p.strip() for p in story.split("\n") if len(p.strip()) > 50]
            if len(set(paragraphs)) < 4: raise ValueError("कहानी में दोहराव या कम अनुच्छेद हैं")
            similarity = max([SequenceMatcher(None, story.lower(), x.get("story","").lower()).ratio() for x in history[-20:]] or [0])
            if similarity > 0.58: raise ValueError(f"पुरानी कहानी से समानता अधिक ({similarity:.2f})")
            if not isinstance(data.get("hashtags"), list) or not data["hashtags"]: raise ValueError("हैशटैग अनुपस्थित")
            data.update({"word_count":wc, "theme":theme, "trend_topics_checked":trends[:12]})
            return data
        except Exception as e: last_error = str(e)
    raise RuntimeError("चार प्रयासों के बाद कहानी गुणवत्ता जाँच विफल: " + last_error)

def find_font(size):
    # Prefer a real Devanagari font and use RAQM shaping for matras/conjuncts.
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-VF.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size, layout_engine=ImageFont.Layout.RAQM)
            except Exception:
                return ImageFont.truetype(p, size)
    # Search package-installed font paths in case Ubuntu changes the exact filename.
    for p in Path("/usr/share/fonts").rglob("*Devanagari*.ttf"):
        try:
            return ImageFont.truetype(str(p), size, layout_engine=ImageFont.Layout.RAQM)
        except Exception:
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                continue
    raise RuntimeError("हिंदी फ़ॉन्ट नहीं मिला। fonts-noto-core इंस्टॉल होना आवश्यक है।")

def create_cover(title, path):
    """Create a cinematic 4:5 editorial cover with a consistent creator signature."""
    w, h = 1080, 1350
    base = Image.new("RGB", (w, h))
    pix = base.load()

    # Deep midnight gradient with a warm amber glow behind the title.
    for y in range(h):
        for x in range(w):
            nx, ny = x / w, y / h
            glow = max(0.0, 1.0 - (((nx - 0.76) / 0.72) ** 2 + ((ny - 0.36) / 0.58) ** 2) ** 0.5)
            bottom = max(0.0, (ny - 0.55) / 0.45)
            pix[x, y] = (
                int(7 + 23 * glow + 5 * bottom),
                int(13 + 19 * glow + 5 * bottom),
                int(27 + 13 * glow + 12 * bottom)
            )

    # Soft light blooms and subtle grain-like decorative geometry.
    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.ellipse((650, -180, 1320, 490), fill=(220, 151, 65, 34))
    gd.ellipse((-260, 850, 390, 1510), fill=(49, 99, 135, 24))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(95))
    base = Image.alpha_composite(base.convert("RGBA"), glow_layer)
    d = ImageDraw.Draw(base)

    gold = (225, 177, 103, 255)
    ivory = (250, 246, 235, 255)
    muted = (190, 196, 205, 255)

    # Framed editorial layout.
    d.rounded_rectangle((54, 54, 1026, 1296), radius=34, outline=(222, 174, 96, 120), width=2)
    d.line((100, 205, 980, 205), fill=(222, 174, 96, 105), width=2)
    d.line((100, 1070, 980, 1070), fill=(222, 174, 96, 105), width=2)

    # Header label and small ornamental marker.
    small = find_font(30)
    d.rounded_rectangle((100, 105, 480, 165), radius=25, fill=(225, 177, 103, 28), outline=(225, 177, 103, 145), width=2)
    d.text((128, 116), "हिंदी कहानी  •  ORIGINAL", font=small, fill=gold)
    d.ellipse((930, 119, 954, 143), fill=gold)
    d.ellipse((938, 127, 946, 135), fill=(20, 25, 35, 255))

    # Large title panel.
    d.rounded_rectangle((88, 300, 992, 930), radius=30, fill=(3, 8, 18, 112), outline=(255, 255, 255, 25), width=2)
    d.rounded_rectangle((120, 380, 132, 850), radius=6, fill=gold)

    # Wrap and scale the Hindi title so it remains readable and never spills out.
    title = re.sub(r"\\s+", " ", title).strip()
    max_width = 770
    chosen_font, lines = None, []
    for size in (78, 72, 66, 60, 54, 48):
        font = find_font(size)
        trial, current = [], ""
        for word in title.split():
            candidate = (current + " " + word).strip()
            if d.textbbox((0, 0), candidate, font=font)[2] <= max_width or not current:
                current = candidate
            else:
                trial.append(current)
                current = word
        if current:
            trial.append(current)
        if len(trial) <= 5 and all(d.textbbox((0, 0), line, font=font)[2] <= max_width for line in trial):
            chosen_font, lines = font, trial
            break
    if chosen_font is None:
        chosen_font = find_font(46)
        lines, current = [], ""
        for word in title.split():
            candidate = (current + " " + word).strip()
            if d.textbbox((0, 0), candidate, font=chosen_font)[2] > max_width and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)

    line_heights = [d.textbbox((0, 0), line, font=chosen_font)[3] - d.textbbox((0, 0), line, font=chosen_font)[1] for line in lines]
    total_h = sum(line_heights) + max(0, len(lines) - 1) * 28
    y = 615 - total_h // 2
    for line, line_h in zip(lines, line_heights):
        d.text((175, y), line, font=chosen_font, fill=ivory, stroke_width=1, stroke_fill=(0, 0, 0, 120))
        y += line_h + 28

    # Reader invitation and visual footer.
    d.text((112, 1000), "एक कहानी… जो देर तक याद रहे।", font=find_font(34), fill=muted)
    d.text((112, 1120), "पढ़िए   •   महसूस कीजिए   •   सोचिए", font=find_font(27), fill=gold)

    # Permanent portrait + copyright signature.
    watermark_path = ROOT / "assets" / "kapil-gangwar-watermark.jpg"
    label = "कपिल गंगवार"
    label_font = find_font(22)
    try:
        if watermark_path.exists():
            mark = Image.open(watermark_path).convert("RGB").resize((82, 82), Image.Resampling.LANCZOS).convert("RGBA")
            mask = Image.new("L", (82, 82), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 81, 81), fill=255)
            base.paste(mark, (850, 1150), mask)
    except (OSError, ValueError) as exc:
        print(f"Watermark photo could not be loaded; using text-only signature: {exc}")
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((575, 1164, 835, 1220), radius=24, fill=(5, 10, 19, 220), outline=(225, 177, 103, 180), width=2)
    d.text((596, 1177), label, font=label_font, fill=(245, 235, 215, 255))

    base.convert("RGB").save(path, "JPEG", quality=94, optimize=True)


def create_story_slides(story, title, folder):
    """Render the complete Hindi story as readable 4:5 upload-ready cards."""
    chunks, current = [], []
    for sentence in re.split(r'(?<=[।!?])\s+', story.strip()):
        part = sentence.split()
        if current and len(current) + len(part) > 76:
            chunks.append(" ".join(current))
            current = []
        current.extend(part)
    if current:
        chunks.append(" ".join(current))
    if len(chunks) > 1 and len(chunks[-1].split()) < 25:
        chunks[-2] += " " + chunks.pop()
    total = len(chunks)

    for index, paragraph in enumerate(chunks, start=1):
        w, h = 1080, 1350
        base = Image.new("RGB", (w, h))
        px = base.load()
        for y in range(h):
            for x in range(w):
                nx, ny = x / w, y / h
                glow = max(0.0, 1.0 - (((nx - .82) / .9) ** 2 + ((ny - .12) / .7) ** 2) ** .5)
                px[x, y] = (int(8 + 15 * glow), int(14 + 13 * glow), int(28 + 18 * glow))
        d = ImageDraw.Draw(base)
        gold, ivory, muted = (225,177,103), (248,245,236), (180,190,202)
        d.rounded_rectangle((42,42,1038,1308), radius=30, outline=gold, width=2)
        d.text((88,82), "हिंदी कहानी  •  ORIGINAL", font=find_font(27), fill=gold)
        d.line((88,145,992,145), fill=gold, width=2)

        header_font = find_font(34)
        title_lines, line = [], ""
        for word in title.split():
            candidate = (line + " " + word).strip()
            if d.textbbox((0,0), candidate, font=header_font)[2] <= 880 or not line:
                line = candidate
            else:
                title_lines.append(line)
                line = word
        if line:
            title_lines.append(line)
        for j, item in enumerate(title_lines[:2]):
            d.text((88,178+j*48), item, font=header_font, fill=ivory)

        body_font = find_font(39)
        lines, line = [], ""
        for word in paragraph.split():
            candidate = (line + " " + word).strip()
            if d.textbbox((0,0), candidate, font=body_font)[2] <= 870 or not line:
                line = candidate
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)

        y = 315
        for item in lines:
            bb = d.textbbox((0,0), item, font=body_font)
            line_h = bb[3] - bb[1]
            if y + line_h > 1160:
                raise RuntimeError(f"Story slide {index} text overflow.")
            d.text((88,y), item, font=body_font, fill=ivory)
            y += line_h + 22

        d.line((88,1190,992,1190), fill=gold, width=2)
        d.text((88,1220), "© Kapil Gangwar", font=find_font(25), fill=gold)
        # Small creator portrait mark on every story page, matching the cover identity.
        watermark_path = ROOT / "assets" / "kapil-gangwar-watermark.jpg"
        try:
            if watermark_path.exists():
                mark = Image.open(watermark_path).convert("RGB").resize((54,54), Image.Resampling.LANCZOS).convert("RGBA")
                mask = Image.new("L", (54,54), 0)
                ImageDraw.Draw(mask).ellipse((0,0,53,53), fill=255)
                base.paste(mark, (900,1208), mask)
        except (OSError, ValueError) as exc:
            print(f"Story-page portrait watermark unavailable: {exc}")
        d.text((820,1220), f"{index:02d} / {total:02d}", font=find_font(25), fill=muted)
        base.save(folder / f"story-page-{index:02d}.jpg", "JPEG", quality=94, optimize=True)


def publish_page(image_path, caption):
    page_id,token=os.getenv("FB_PAGE_ID"),os.getenv("FB_PAGE_ACCESS_TOKEN")
    if not (page_id and token): return {"status":"draft_only","reason":"Page credentials नहीं हैं; personal profile पर posting का प्रयास नहीं किया।"}
    version=os.getenv("FB_GRAPH_API_VERSION","v24.0")
    with open(image_path,"rb") as photo:
        r=requests.post(f"https://graph.facebook.com/{version}/{page_id}/photos",data={"access_token":token,"caption":caption},files={"source":photo},timeout=60)
    try: payload=r.json()
    except Exception: payload={"message":r.text[:500]}
    if not r.ok: return {"status":"publish_failed","http_status":r.status_code,"error":payload}
    return {"status":"published_to_page","response":payload}

def send_telegram_package(folder, data, cover):
    """Deliver the complete story package and all image cards to the configured Telegram chat."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return {"status": "not_configured", "reason": "Telegram bot token or chat ID secret is missing."}

    api = f"https://api.telegram.org/bot{token}"
    def check(response, action):
        try:
            payload = response.json()
        except Exception:
            payload = {"description": response.text[:300]}
        if not response.ok or not payload.get("ok", False):
            raise RuntimeError(f"Telegram {action} failed (HTTP {response.status_code}): {payload.get('description', 'Unknown error')}")
        return payload

    # Telegram text messages have a 4096-character limit. Split only at paragraph/word boundaries.
    seo_title = data.get("seo_title", data["title"])
    keywords = ", ".join(data.get("seo_keywords", []))
    hashtags = " ".join(data.get("hashtags", []))
    intro = (
        f"📚 {data['title']}\n\n"
        f"SEO शीर्षक: {seo_title}\n"
        f"SEO कीवर्ड: {keywords}\n"
        f"कैप्शन: {data.get('caption', '')}\n"
        f"हैशटैग: {hashtags}\n\n"
        "पूरी कहानी:\n"
    )
    full_text = intro + data["story"]
    chunks, current = [], ""
    for paragraph in full_text.split("\n"):
        candidate = (current + "\n" + paragraph).strip()
        while len(candidate) > 3500:
            room = 3500 - len(current) - (1 if current else 0)
            if room <= 0:
                chunks.append(current)
                current = ""
                room = 3500
            cut = candidate.rfind(" ", 0, room + 1)
            if cut < 1:
                cut = room
            chunks.append(candidate[:cut].strip())
            candidate = candidate[cut:].strip()
            current = ""
        current = candidate
    if current:
        chunks.append(current)

    for chunk in chunks:
        check(requests.post(f"{api}/sendMessage", data={"chat_id": chat_id, "text": chunk}, timeout=45), "sendMessage")

    images = [cover] + sorted(folder.glob("story-page-*.jpg"))
    for index, image_path in enumerate(images):
        caption = "कहानी का कवर" if index == 0 else f"कहानी पृष्ठ {index} / {len(images)-1}  •  © Kapil Gangwar"
        with open(image_path, "rb") as photo:
            response = requests.post(
                f"{api}/sendPhoto",
                data={"chat_id": chat_id, "caption": caption},
                files={"photo": (image_path.name, photo, "image/jpeg")},
                timeout=60,
            )
        check(response, "sendPhoto")
    return {"status": "sent", "text_messages": len(chunks), "images": len(images)}


def main():
    data=generate_story(); now=datetime.now(TZ)
    folder=OUT_ROOT/now.strftime("%Y-%m-%d_%H-%M-%S_IST"); folder.mkdir(parents=True,exist_ok=True)
    (folder/"story.txt").write_text(data["story"],encoding="utf-8")
    (folder/"story.md").write_text("# "+data["title"]+"\n\n"+data["story"]+"\n",encoding="utf-8")
    (folder/"caption.txt").write_text(data["caption"],encoding="utf-8")
    (folder/"hashtags.txt").write_text(" ".join(data["hashtags"]),encoding="utf-8")
    (folder/"seo-title.txt").write_text(data.get("seo_title", data["title"]),encoding="utf-8")
    (folder/"seo-keywords.txt").write_text("\n".join(data.get("seo_keywords", [])),encoding="utf-8")
    cover=folder/"story-cover.jpg"; create_cover(data["title"],cover)
    create_story_slides(data["story"], data["title"], folder)
    publishing=publish_page(cover,data["caption"]+"\n\n"+" ".join(data["hashtags"]))
    telegram=send_telegram_package(folder,data,cover)
    metadata={k:v for k,v in data.items() if k!="story"}
    metadata.update({"created_at":now.isoformat(),"publishing":publishing,"telegram_delivery":telegram})
    (folder/"metadata.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
    history=load_history(); history.append({"title":data["title"],"plot":data.get("plot_summary",""),"story":data["story"]})
    HISTORY_FILE.write_text(json.dumps(history[-100:],ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"output":str(folder),"word_count":data["word_count"],"publishing":publishing,"telegram_delivery":telegram},ensure_ascii=False))
if __name__=="__main__": main()
