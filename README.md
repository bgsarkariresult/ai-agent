# BG AI Agent

रोज़ सुबह 8 बजे चैनलों की रिपोर्ट Telegram पर भेजता है।

- वर्कफ़्लो की जाँच; सेटअप वाली गड़बड़ पर एक बार दोबारा चलाना
- dashboard के views से सीखकर टॉपिक प्लान (AI की 1 सफल call)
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
