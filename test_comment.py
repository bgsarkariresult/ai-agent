from datetime import datetime, timedelta, timezone

import comment_bot as c

NOW = datetime(2027, 1, 20, tzinfo=timezone.utc)


def video(vid, days, privacy="public"):
    return {"id": vid, "status": {"privacyStatus": privacy},
            "snippet": {"title": "SSC भर्ती 2027", "publishedAt": (NOW - timedelta(days=days)).isoformat()}}


def fake(posted, mine=()):
    def call(token, method, path, **kw):
        if method == "POST":
            posted.append(kw["json"]["snippet"]["videoId"])
            return {}
        if path == "channels":
            return {"items": [{"id": "ME", "contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]}
        if path == "playlistItems":
            return {"items": [{"contentDetails": {"videoId": x}} for x in "abcd"]}
        if path == "videos":
            return {"items": [video("a", 1), video("b", 1), video("c", 5), video("d", 1, "private")]}
        vid = kw["params"]["videoId"]
        author = "ME" if vid in mine else "OTHER"
        return {"items": [{"snippet": {"topLevelComment": {"snippet": {"authorChannelId": {"value": author}}}}}]}
    return call


def test_comments_only_new_public_uncommented(monkeypatch):
    posted = []
    monkeypatch.setattr(c, "call", fake(posted, mine={"b"}))
    assert c.run("t", NOW, make=lambda s: "आप क्या सोचते हैं?") == 1
    assert posted == ["a"]


def test_question_is_checked():
    src = "SSC भर्ती 2027"
    assert c.clean_question('"क्या आप SSC 2027 की तैयारी कर रहे हैं? 📚"', src)
    assert c.clean_question("क्या आप 500 पदों के लिए तैयार हैं?", src) is None
    assert c.clean_question("देखें https://x.example क्या?", src) is None
    assert c.clean_question("बिना सवाल वाली पंक्ति यहाँ है", src) is None
    assert c.question_for({"title": src}, answers=lambda p: iter(["गलत", "आप कौन से राज्य से हैं?"]))


def test_no_permission_no_action(monkeypatch, capsys):
    monkeypatch.delenv("COMMENT_BOT", raising=False)
    monkeypatch.setattr(c, "access_token", lambda: ("t", {"https://www.googleapis.com/auth/youtube"}))
    monkeypatch.setattr(c, "run", lambda *a: (_ for _ in ()).throw(AssertionError("नहीं चलना था")))
    c.main()
    assert "रुका" in capsys.readouterr().out
