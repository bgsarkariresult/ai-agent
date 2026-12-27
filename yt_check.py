"""हर रेपो में वहीं की secrets से YouTube token जाँचता है. कोई token या secret कभी नहीं छापता."""
import json
import os
import sys

import requests


def load(name):
    raw = os.environ.get(name, "").strip()
    try:
        data = json.loads(raw)
    except ValueError:
        return {}, raw
    if not isinstance(data, dict):
        return {}, raw
    return data.get("installed") or data.get("web") or data, raw


def credentials():
    token, client, bare = {}, {}, ""
    for name in ("YT_TOKEN_JSON", "YOUTUBE_TOKEN", "YT_TOKEN"):
        data, raw = load(name)
        if raw:
            token, bare = data, "" if data else raw
            break
    for name in ("YT_CLIENT_SECRETS_JSON", "YT_CLIENT_SECRETS", "YOUTUBE_CLIENT_SECRET", "YT_CLIENT"):
        client = load(name)[0]
        if client:
            break
    pick = lambda env, key: os.environ.get(env, "").strip() or token.get(key) or client.get(key)
    return {"client_id": pick("YT_CLIENT_ID", "client_id"),
            "client_secret": pick("YT_CLIENT_SECRET", "client_secret"),
            "refresh_token": os.environ.get("YT_REFRESH_TOKEN", "").strip() or token.get("refresh_token") or bare}


def main():
    cred = credentials()
    if not all(cred.values()):
        sys.exit("RESULT missing: YouTube secrets अधूरे हैं")
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30,
                      data={**cred, "grant_type": "refresh_token"})
    if not r.ok:
        sys.exit(f"RESULT dead: {r.json().get('error', r.status_code)}")
    print("RESULT ok")
    # अनुमतियों के नाम गुप्त नहीं होते; title बदलने और comment के लिए ज़रूरी
    scopes = sorted(x.rsplit("/", 1)[-1] for x in r.json().get("scope", "").split())
    print("SCOPES " + " ".join(scopes))
    # channel ID public होती है; views जोड़ने के काम आती है
    c = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=30,
                     params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    for item in c.json().get("items", []) if c.ok else []:
        print(f"CHANNEL {item['id']} {item['snippet']['title']}")


if __name__ == "__main__":
    main()
