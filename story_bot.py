import os, json, re, random
from datetime import datetime
from zoneinfo import ZoneInfo
from difflib import SequenceMatcher
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types
import requests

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

def make_prompt(theme, history):
    recent = "\n".join(f"- {x.get('title','')}: {x.get('plot','')}" for x in history[-15:])
    return f"""आप एक अनुभवी, मौलिक हिंदी कथा-लेखक हैं। आज की थीम: {theme}
हाल की कहानियों के शीर्षक/कथानक से पात्र, केंद्रीय संघर्ष, घटनाक्रम, ट्विस्ट और अंत दोहराना मना है:
{recent or 'कोई पुरानी कहानी उपलब्ध नहीं।'}
एक पूर्ण, साहित्यिक लेकिन सहज हिंदी कहानी लिखें। कहानी 450 से 650 शब्दों की हो।
पहली दो पंक्तियों में तीखा हुक हो; जीवंत पात्र, स्वाभाविक संवाद, भावनात्मक गहराई और बढ़ता सस्पेंस हो।
बीच में तर्कसंगत और पहले से सूक्ष्म संकेतों वाला मोड़ हो। अंत संतोषजनक, यादगार और उपदेशात्मक भाषण से मुक्त हो।
नकली ऐतिहासिक तथ्य, घिसे-पिटे वाक्य, अनावश्यक हिंसा या कॉपी की हुई शैली नहीं।
शीर्षक विशिष्ट हो। कैप्शन 1-2 वाक्य का हो और अंत में सहज चर्चा-प्रश्न हो। 3 से 5 प्रासंगिक hashtags दें।
केवल वैध JSON लौटाएँ: {{"title":"...","story":"...","caption":"...","hashtags":["#..."],"plot_summary":"कथानक का 2 वाक्य सार"}}"""

def generate_story():
    key = os.getenv("GEMINI_API_KEY")
    if not key: raise RuntimeError("GEMINI_API_KEY repository secret सेट नहीं है।")
    client = genai.Client(api_key=key)
    history = load_history()
    last_error = "अज्ञात गुणवत्ता त्रुटि"
    for _ in range(3):
        theme = random.choice(THEMES)
        response = client.models.generate_content(
            model=MODEL, contents=make_prompt(theme, history),
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.9))
        try:
            data = json.loads(response.text)
            title, story = data["title"].strip(), data["story"].strip()
            wc = word_count(story)
            if not 450 <= wc <= 650: raise ValueError(f"शब्द संख्या {wc}; सीमा 450–650 है")
            if len(title) < 5 or len(story.splitlines()) < 5: raise ValueError("शीर्षक या कहानी संरचना अधूरी है")
            if len(re.findall(r'[.!?।]', story)) < 12: raise ValueError("कहानी में पर्याप्त वाक्य नहीं हैं")
            paragraphs = [p.strip() for p in story.split("\n") if len(p.strip()) > 50]
            if len(set(paragraphs)) < 4: raise ValueError("कहानी में दोहराव या कम अनुच्छेद हैं")
            similarity = max([SequenceMatcher(None, story.lower(), x.get("story","").lower()).ratio() for x in history[-20:]] or [0])
            if similarity > 0.58: raise ValueError(f"पुरानी कहानी से समानता अधिक ({similarity:.2f})")
            if not isinstance(data.get("hashtags"), list) or not data["hashtags"]: raise ValueError("हैशटैग अनुपस्थित")
            data.update({"word_count":wc, "theme":theme})
            return data
        except Exception as e: last_error = str(e)
    raise RuntimeError("तीन प्रयासों के बाद कहानी गुणवत्ता जाँच विफल: " + last_error)

def find_font(size):
    for p in ["/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf","/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if Path(p).exists(): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def create_cover(title, path):
    w,h=1080,1350
    img=Image.new("RGB",(w,h)); px=img.load()
    for y in range(h):
        for x in range(w):
            t=(x/w+y/h)/2
            px[x,y]=(int(12+22*t),int(18+15*t),int(32+30*t))
    d=ImageDraw.Draw(img)
    d.ellipse((720,-180,1250,350),outline=(116,91,58),width=3)
    d.ellipse((-220,950,380,1550),outline=(116,91,58),width=3)
    d.rectangle((80,100,1000,1250),outline=(190,150,85),width=2)
    d.text((120,180),"एक नई हिंदी कहानी",font=find_font(34),fill=(220,190,130))
    font=find_font(76); lines=[]; line=""
    for word in title.split():
        test=(line+" "+word).strip()
        if d.textbbox((0,0),test,font=font)[2]>820 and line: lines.append(line); line=word
        else: line=test
    if line: lines.append(line)
    y=500-(len(lines)*100)//2
    for ln in lines[:5]:
        d.text((130,y),ln,font=font,fill=(248,245,235),stroke_width=1,stroke_fill=(20,20,25)); y+=112
    d.text((125,1130),"पढ़िए • महसूस कीजिए • सोचिए",font=find_font(30),fill=(210,190,155))
    # Permanent creator signature: small portrait + copyright text.
    watermark_path = ROOT / "assets" / "kapil-gangwar-watermark.jpg"
    if watermark_path.exists():
        mark = Image.open(watermark_path).convert("RGB").resize((88, 88), Image.Resampling.LANCZOS).convert("RGBA")
        mask = Image.new("L", (88, 88), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 87, 87), fill=255)
        img = img.convert("RGBA")
        img.paste(mark, (870, 1155), mask)
        d = ImageDraw.Draw(img)
        label = "© Kapil Gangwar"
        label_font = find_font(23)
        bbox = d.textbbox((0, 0), label, font=label_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.rounded_rectangle((650, 1176, 850, 1224), radius=18, fill=(8, 12, 20, 185), outline=(190, 150, 85, 180), width=1)
        d.text((665, 1184), label, font=label_font, fill=(238, 226, 205, 255))
        img = img.convert("RGB")
    img.save(path,"JPEG",quality=92,optimize=True)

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

def main():
    data=generate_story(); now=datetime.now(TZ)
    folder=OUT_ROOT/now.strftime("%Y-%m-%d_%H-%M-%S_IST"); folder.mkdir(parents=True,exist_ok=True)
    (folder/"story.txt").write_text(data["story"],encoding="utf-8")
    (folder/"story.md").write_text("# "+data["title"]+"\n\n"+data["story"]+"\n",encoding="utf-8")
    (folder/"caption.txt").write_text(data["caption"],encoding="utf-8")
    (folder/"hashtags.txt").write_text(" ".join(data["hashtags"]),encoding="utf-8")
    cover=folder/"story-cover.jpg"; create_cover(data["title"],cover)
    publishing=publish_page(cover,data["caption"]+"\n\n"+" ".join(data["hashtags"]))
    metadata={k:v for k,v in data.items() if k!="story"}
    metadata.update({"created_at":now.isoformat(),"publishing":publishing})
    (folder/"metadata.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
    history=load_history(); history.append({"title":data["title"],"plot":data.get("plot_summary",""),"story":data["story"]})
    HISTORY_FILE.write_text(json.dumps(history[-100:],ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"output":str(folder),"word_count":data["word_count"],"publishing":publishing},ensure_ascii=False))
if __name__=="__main__": main()
