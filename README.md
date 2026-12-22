# Facebook + AI Cinematic Hindi Story Film

यह repository दो अलग manual workflows देती है:
- **Facebook Hindi Story Generator**: कहानी और Facebook image cards बनाता है।
- **AI Cinematic Hindi Story Film**: लगभग 5 मिनट की हिंदी cinematic कहानी, मुफ्त Commons visuals या स्थानीय Pillow illustrations, पुरुष हिंदी narration, MP4 और YouTube metadata बनाता है।

## Cinematic Story Film

GitHub → Actions → **AI Cinematic Hindi Story Film** → Run workflow.
Visibility चुनें:
- `unlisted` (default): लिंक वाले लोग देख सकते हैं।
- `private`: केवल आप।
- `public`: सीधे सार्वजनिक।

यह workflow schedule पर नहीं चलता; हर run आपको manually शुरू करना होगा।

### आवश्यक GitHub Secrets

Repository → Settings → Secrets and variables → Actions:

1. `GEMINI_API_KEY`: मौजूदा Gemini API key.
2. `YOUTUBE_TOKEN_JSON`: Bhakti Sur के लिए पहले से बने OAuth `token.json` का पूरा JSON content. पिछली सेटअप जानकारी के अनुसार यह फ़ाइल `C:\\Users\\Dell\\Documents\\bhakti-sur-auto-post-main\\token.json` में बनी थी। इसे Notepad में खोलकर पूरा JSON केवल इस repository के GitHub Secret में डालें। इसमें `refresh_token` होना चाहिए और `scopes` में `https://www.googleapis.com/auth/youtube.upload` होना चाहिए। यदि इनमें से कुछ नहीं है, तो उसी Bhakti Sur Google account से YouTube upload scope के साथ नया OAuth consent/token बनाना होगा। **Token को ChatGPT, GitHub issue, code file या public repository में कभी न भेजें।**

यदि YouTube secret मौजूद नहीं है तो MP4 और thumbnail फिर भी artifact में बनेंगे; upload step सुरक्षित रूप से skip होगा।

### वीडियो कैसे बनेगा

- Gemini लगभग 550–650 शब्दों की हिंदी कहानी और 8–10 scene descriptions बनाता है।
- हर scene के लिए Wikimedia Commons से उपलब्ध संबंधित तस्वीर खोजी जाती है; API/नेटवर्क पर तस्वीर न मिलने पर Python Pillow से स्थानीय cinematic illustration बनती है। इसके लिए Gemini Image API की जरूरत नहीं है।
- Edge TTS की `hi-IN-MadhurNeural` पुरुष आवाज़ narration करती है।
- FFmpeg हर still पर धीमा cinematic camera movement लगाकर scenes जोड़ता है।
- वीडियो पर छोटा `© Kapil Gangwar` watermark रहता है; कहानी का text स्क्रीन पर नहीं दिखता।
- Preview mode में thumbnail, narration, metadata और MP4 एक दिन के लिए artifact में मिलेंगे। Upload mode में अलग artifact नहीं रखा जाएगा।

### लागत और सीमाएँ

- GitHub Actions public repo के सामान्य usage limits के भीतर रह सकता है; usage limits/runner availability बदल सकती है।
- Edge TTS एक online speech endpoint है; availability और usage limits की गारंटी नहीं।
- Gemini का उपयोग केवल कहानी लिखने के लिए है; इसकी free quota और उपलब्धता खाते/model पर निर्भर करती है। Text API विफल होने पर built-in offline कहानी fallback है।
- Images के लिए paid Gemini Image API अब इस्तेमाल नहीं होती। Wikimedia Commons की उपलब्धता/लाइसेंस हर तस्वीर के अनुसार अलग होंगे; स्रोत और लाइसेंस metadata preview के साथ रखा जाएगा। Commons उपलब्ध न होने पर स्थानीय illustration बनेगी।
- अभी full motion video generation नहीं है: तस्वीरों/स्थानीय illustrations पर smooth camera motion है। असली AI-generated moving characters/action clips के लिए अतिरिक्त video-generation model/API और संभावित खर्च चाहिए।
- कहानी AI-generated हो सकती है; visuals Wikimedia Commons से लिए जा सकते हैं या Pillow से स्थानीय रूप से बनाए जाते हैं। प्रकाशित करने से पहले image credits, license और quality जाँचें।

## Facebook story workflow

Facebook workflow अभी भी manual है और अलग है। Personal Profile पर Graph API से auto-posting नहीं की जाती। Page publishing के लिए वैध Page token चाहिए।


### Cloud storage cleanup

- Preview mode (`upload_to_youtube=false`) में review के लिए केवल एक GitHub Actions artifact रखा जाता है, जिसकी retention 1 दिन है; उसे डाउनलोड कर लेने के बाद GitHub उसे स्वतः हटा देगा।
- Upload mode (`upload_to_youtube=true`) में अलग video artifact नहीं बनाया जाता। Upload process पूरा होने के बाद workflow runner पर generated MP4, images, audio, clips और temporary files हटाता है।
- Cleanup step `always()` पर चलता है, इसलिए failure पर भी runner की generated files हटती हैं। GitHub-hosted runner ephemeral है और job समाप्त होने पर उसका बाकी local disk भी नष्ट हो जाता है। Workflow logs troubleshooting के लिए GitHub retention policy के अनुसार रहेंगे।
