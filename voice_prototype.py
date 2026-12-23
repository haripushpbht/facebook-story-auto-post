import asyncio, json, os, re
from pathlib import Path
import edge_tts

OUT = Path("voice_prototype_output")
OUT.mkdir(exist_ok=True)

# Same spoken-Hindi test script for every voice, so the comparison is fair.
SECTIONS = [
    ("01_deep_narration", "वृंदावन की उस पुरानी गली में, हर सुबह एक छोटा-सा दीपक जलाया जाता था। लोग कहते थे कि वहाँ कोई नहीं रहता। लेकिन उस दीपक की लौ, हर रात किसी के लौटने का इंतज़ार करती थी।"),
    ("02_emotional_pause", "उसने काँपते हाथों से दीपक उठाया। आँखों में आँसू थे, मगर होंठों पर शिकायत नहीं। बस इतना कहा—हे प्रभु... आज भी आपकी राह देख रहा हूँ।"),
    ("03_suspense_reveal", "तभी मंदिर के बंद द्वार के भीतर से किसी ने धीरे से पुकारा—बाबा, दीपक बुझने मत देना। बूढ़ा चौंक गया। मंदिर में उसके अलावा कोई था ही नहीं।")
]

VOICES = [
    {"id":"madhur_deep", "name":"hi-IN-MadhurNeural", "rate":"-15%", "pitch":"-7Hz", "description":"मधुर: धीमी, गहरी पुरुष आवाज़"},
    {"id":"aarav_deep", "name":"hi-IN-AaravNeural", "rate":"-12%", "pitch":"-5Hz", "description":"आरव: दूसरा पुरुष विकल्प, तुलना के लिए"}
]

async def synth(text, voice, out):
    task = edge_tts.Communicate(text=text, voice=voice["name"], rate=voice["rate"], pitch=voice["pitch"])
    await asyncio.wait_for(task.save(str(out)), timeout=90)
    if not out.exists() or out.stat().st_size < 1000:
        raise RuntimeError(f"Audio missing or too small: {out}")

async def main():
    manifest = {"note":"एक ही हिंदी टेक्स्ट पर दोनों आवाज़ों की तुलना। यह AI voice audition है, voice clone नहीं।", "voices":[]}
    for voice in VOICES:
        voice_dir = OUT / voice["id"]
        voice_dir.mkdir(exist_ok=True)
        voice_meta = {**voice, "samples":[]}
        for sample_id, text in SECTIONS:
            path = voice_dir / f"{sample_id}.mp3"
            await synth(text, voice, path)
            voice_meta["samples"].append({"file":str(path), "text":text})
            print(f"Generated {path}")
        voice_meta["combined_text"] = " ".join(text for _, text in SECTIONS)
        voice_meta["combined_file"] = str(voice_dir / "full_audition.mp3")
        # Join MP3 segments without re-encoding via ffmpeg in workflow.
        import subprocess
        concat = voice_dir / "concat.txt"
        concat.write_text("".join(f"file '{(voice_dir / f'{sid}.mp3').resolve()}'\\n" for sid, _ in SECTIONS), encoding="utf-8")
        subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",voice_meta["combined_file"]], check=True, capture_output=True)
        voice_meta["samples"].append({"file":voice_meta["combined_file"], "label":"पूरा audition"})
        manifest["voices"].append(voice_meta)
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Voice audition complete. No video upload or publishing is performed.")

if __name__ == "__main__":
    asyncio.run(main())
