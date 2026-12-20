# Facebook Hindi Story Automation

यह repository GitHub Actions पर हिंदी कहानी, 4:5 cover और पूरी कहानी के upload-ready 4:5 image cards बनाती है। पहला परीक्षण Actions में Run workflow से करें; दैनिक schedule बंद है।

## सीमाएँ
- मौजूदा अकाउंट Personal Profile + Professional Mode है। सामान्य Meta Graph API Page publishing endpoint personal profile पर पोस्ट करने के लिए नहीं है। Page credentials न होने पर सिस्टम केवल कहानी/कवर का draft artifact बनाएगा।
- अलग Facebook Page और वैध Meta publishing permissions/token होने पर FB_PAGE_ID और FB_PAGE_ACCESS_TOKEN secrets जोड़कर Page publishing का वैकल्पिक प्रयास किया जा सकता है। असफलता metadata में दर्ज होगी।
- Browser bot, Selenium, password/cookie automation या अनधिकृत तरीका नहीं है।
- Gemini API की free quota/availability Google की मौजूदा शर्तों पर निर्भर है।

## Setup
1. Repository Settings → Secrets and variables → Actions → New repository secret खोलें।
2. GEMINI_API_KEY नाम से Gemini key जोड़ें। Key को code या chat में न डालें।
3. वैकल्पिक Page publishing के लिए FB_PAGE_ID और FB_PAGE_ACCESS_TOKEN जोड़ें। Personal profile credentials न डालें।
4. Actions → Facebook Hindi Story Generator → Run workflow चलाएँ।
5. Run पूरा होने पर Artifacts से facebook-story ZIP लें। इसमें story.txt, story.md, story-cover.jpg, story-page-01.jpg आदि (पूरी कहानी के क्रमवार image cards), caption.txt, hashtags.txt, SEO files और metadata.json होंगे। Facebook पर लिखित कहानी को copy-paste करने के बजाय सभी story-page images को एक photo album/carousel की तरह चुनकर upload करें; अंत में Share दबाएँ।

## Schedule
पहला manual run सफल होने और output की जाँच के बाद .github/workflows/facebook-story.yml में schedule की commented lines uncomment करें। 0 15 * * * UTC = भारत में रोज़ 20:30 IST.

## Quality
Generator 450–650 शब्द, शीर्षक, अनुच्छेद, विराम-चिह्न, hashtags और पिछली 20 कहानियों से approximate similarity जाँचता है। पिछली 100 कहानियों का history commit होता है। AI checks पूर्ण संपादकीय गारंटी नहीं हैं; पोस्ट करने से पहले पढ़ें।

## खर्च
GitHub Actions public repositories में सामान्यतः free allowance के भीतर चल सकता है, लेकिन usage limits बदल सकती हैं। Gemini API quota/charges अलग लागू हो सकते हैं।
