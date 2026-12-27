# BG AI Agent

रोज़ सुबह 5 बजे चैनलों की रिपोर्ट Telegram पर भेजता है।

- वर्कफ़्लो की जाँच; सेटअप वाली गड़बड़ पर एक बार दोबारा चलाना
- फ़ेल होने का कारण (अनजानी error पर ही AI, दिन में 3 तक), YouTube token, Gemini का हिसाब, Actions मिनट, views
- Buffer पोस्ट की गड़बड़ पकड़ना (हर बॉट के पिछले 24 घंटे के 5 रन तक)
- Telegram कमांड: `/report`, `/run bk`, `/run techglow`, `/run quiz`

## लगाना (इस रेपो में कोई key नहीं)
`Bk-growup-` रेपो में:
1. `host/ai-agent.yml` → `.github/workflows/ai-agent.yml`
2. `host/telegram_listener.py` → `telegram_listener.py`

## टेस्ट
`python test_agent.py`

## views जोड़ना
`BG-Automation/config.json` में बाकी चैनलों की channel ID डालें। ID कोई key नहीं है।

## YouTube token जाँच
हर बॉट रेपो का `.github/workflows/yt-check.yml` यहाँ की `yt_check.py` को वहीं की secrets से चलाता है।
