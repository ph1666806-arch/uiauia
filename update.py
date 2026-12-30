import json, os, re, time, datetime, urllib.request
import feedparser

FEEDS = [  # đã bỏ nguồn tin số hóa chung chung, tập trung vào tự động hóa / robot
    "https://spectrum.ieee.org/feeds/topic/robotics.rss",
    "https://vnexpress.net/rss/so-hoa.rss",
]

AUTO_KEYWORDS = [
    "tự động hóa", "tự động hoá", "automation", "industrial automation",
    "plc", "scada", "hmi", "robot", "robotics", "biến tần", "inverter",
    "cảm biến", "sensor", "iiot", "industry 4.0", "công nghiệp 4.0",
    "siemens", "rockwell", "abb", "fanuc", "mitsubishi", "omron", "schneider",
    "điều khiển", "cobot", "agv", "amr", "nhà máy thông minh", "smart factory"
]

def is_automation_news(title, summary=""):
    text = f"{title} {summary}".lower()
    return any(k in text for k in AUTO_KEYWORDS)

MODEL = "gemini-3.5-flash-lite"
KEY = os.environ.get("GEMINI_API_KEY", "")
PATH = "docs/news.json"

def ask(title, text):
    prompt = ("Viết bằng tiếng Việt. Trả về JSON có 2 khoá: title (tiêu đề), body (tóm tắt 2-3 câu, "
              "chỉ dùng thông tin được cho).\nTiêu đề: " + title + "\nMô tả: " + text[:2000])
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}
        }).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": KEY}
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)["candidates"][0]["content"]["parts"][0]["text"]
    d = json.loads(out)
    return str(d["title"]), str(d["body"])

with open(PATH, encoding="utf-8") as f:
    old = json.load(f)

seen = {x["link"] for x in old}
new = []

for url in FEEDS:
    entries = feedparser.parse(url).entries
    print(url, len(entries), "tin")
    # Chỉ lấy các bài có liên quan đến tự động hóa
    filtered = [
        e for e in entries
        if e.get("link")
        and e.link not in seen
        and is_automation_news(e.get("title", ""), re.sub("<[^>]+>", " ", e.get("summary", "")))
    ]
    print("  -> Sau khi lọc tự động hóa:", len(filtered), "tin")
    for e in filtered[:3]:
        try:
            title, body = ask(e.title, re.sub("<[^>]+>", " ", e.get("summary", "")))
        except Exception as ex:  # lỗi thì bỏ qua, lần sau thử lại
            print("Lỗi:", ex)
            continue
        new.append({
            "title": title,
            "body": body,
            "link": e.link,
            "date": datetime.date.today().strftime("%d/%m/%Y")
        })
        time.sleep(8)  # tránh vượt giới hạn gói miễn phí

with open(PATH, "w", encoding="utf-8") as f:
    json.dump((new + old)[:60], f, ensure_ascii=False, indent=1)
print("Đã thêm", len(new), "tin")
