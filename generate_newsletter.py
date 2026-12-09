import os
import feedparser
from datetime import datetime
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
today = datetime.now().strftime("%d.%m.%Y")

rss_sources = [
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("MIT Tech Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("VentureBeat", "https://venturebeat.com/category/ai/feed/"),
]

articles = []
for source_name, url in rss_sources:
    try:
        feed = feedparser.parse(url)
        for entry in feed.entries[:6]:
            link = entry.get("link", "")
            summary = entry.get("summary", "").replace("\n", " ")[:300]
            articles.append(
                f"- Kaynak: {source_name} | Link: {link} | Başlık: {entry.title} | Özet: {summary}"
            )
    except Exception as e:
        print(f"{source_name} okunamadi: {e}")

raw_news = "\n".join(articles)

prompt = f"""
Bugünün tarihi: {today}.
Aşağıdaki güncel yapay zeka haberlerinden birbirinden farklı ve en önemli 10 tanesini seç. Bunları profesyonel bir teknoloji bülteni editörü diliyle Türkçe olarak derle.

Çıktıyı TAM OLARAK aşağıdaki HTML yapısında üret (önce tek bir genel özet kutusu, ardından 10 adet haber kartı):

<div class="tldr-box">
  <div class="tldr-label">GÜNÜN ÖZETİ</div>
  <p>Bugünün 10 haberindeki genel yapay zeka gündemini özetleyen akıcı 2 cümlelik değerlendirme.</p>
</div>

<div class="news-grid">
  <article class="news-card">
    <div class="card-meta">
      <span class="badge">Kategori (Örn: Yapay Zeka Modelleri / Donanım / Girişim / Araştırma)</span>
      <span class="number">#01</span>
    </div>
    <h3>Dikkat çekici, net Türkçe başlık</h3>
    <p>Haberin ne olduğunu ve neden önemli olduğunu anlatan 2-3 cümlelik profesyonel Türkçe özet.</p>
    <div class="card-footer">
      <a class="source-link" href="HABERİN_ORİJİNAL_LİNKİ" target="_blank" rel="noopener noreferrer">
        Kaynağa Git: Kaynak Adı &rarr;
      </a>
    </div>
  </article>
</div>

Kurallar:
- Kesinlikle 10 adet <article class="news-card"> bloğu üret (#01'den #10'a kadar numaralandır).
- Her haberin href linki, yukarıdaki listede o habere ait verilen orijinal Link ile birebir aynı olmalıdır.
- Sadece bu HTML fragmentini döndür; <html>, <body> veya ```html kod blokları ekleme.

Haber Havuzu:
{raw_news}
"""

models_to_try = [
    "gemini-2.5-flash-lite",
    "gemma-3-27b-it",
    "gemini-3.5-flash-lite",
]

news_html = None
for model_name in models_to_try:
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        news_html = response.text.replace("```html", "").replace("```", "").strip()
        print(f"Basarili model: {model_name}")
        break
    except Exception as e:
        print(f"{model_name} atlandi: {e}")

if not news_html:
    raise RuntimeError("Hicbir modelden yanit alinamadi.")

html_template = """<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Bülten | __TODAY__ — Günlük Yapay Zeka Özeti</title>
    <link rel="preconnect" href="[https://fonts.googleapis.com](https://fonts.googleapis.com)">
    <link rel="preconnect" href="[https://fonts.gstatic.com](https://fonts.gstatic.com)" crossorigin>
    <link href="[https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,600;6..72,700&display=swap](https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,600;6..72,700&display=swap)" rel="stylesheet">
    <style>
        :root {
            --bg: #f8fafc;
            --surface: #ffffff;
            --text-main: #0f172a;
            --text-muted: #475569;
            --text-light: #94a3b8;
            --accent: #2563eb;
            --accent-soft: #eff6ff;
            --border: #e2e8f0;
            --shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.05);
        }
        @media (prefers-color-scheme: dark) {
            :root {
                --bg: #0b1120;
                --surface: #1e293b;
                --text-main: #f1f5f9;
                --text-muted: #cbd5e1;
                --text-light: #64748b;
                --accent: #60a5fa;
                --accent-soft: rgba(59, 130, 246, 0.15);
                --border: #334155;
                --shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.35);
            }
        }
        * { box-sizing: border-box; }
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--bg);
            color: var(--text-main);
            margin: 0;
            padding: 0;
            line-height: 1.65;
        }
        .top-bar {
            background: var(--surface);
            border-bottom: 1px solid var(--border);
            padding: 12px 24px;
            font-size: 0.8rem;
            color: var(--text-muted);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .live-dot {
            display: inline-block;
            width: 8px;
            height: 8px;
            background: #10b981;
            border-radius: 50%;
            margin-right: 6px;
        }
        .container {
            max-width: 820px;
            margin: 0 auto;
            padding: 40px 20px 64px;
        }
        header {
            text-align: center;
            margin-bottom: 36px;
            padding-bottom: 28px;
            border-bottom: 2px solid var(--border);
        }
        .edition-tag {
            display: inline-block;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            color: var(--accent);
            background: var(--accent-soft);
            padding: 5px 12px;
            border-radius: 999px;
            margin-bottom: 14px;
        }
        h1 {
            font-family: 'Newsreader', Georgia, serif;
            font-size: clamp(2rem, 5vw, 2.85rem);
            font-weight: 700;
            margin: 0 0 10px;
            letter-spacing: -0.02em;
            line-height: 1.15;
        }
        .subtitle {
            color: var(--text-muted);
            font-size: 1rem;
            margin: 0;
        }
        .tldr-box {
            background: linear-gradient(135deg, var(--accent-soft), var(--surface));
            border: 1px solid var(--border);
            border-left: 4px solid var(--accent);
            border-radius: 12px;
            padding: 20px 24px;
            margin-bottom: 32px;
            box-shadow: var(--shadow);
        }
        .tldr-label {
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: var(--accent);
            margin-bottom: 6px;
        }
        .tldr-box p {
            margin: 0;
            font-size: 0.98rem;
            color: var(--text-main);
            font-weight: 500;
        }
        .news-grid {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        .news-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 24px 28px;
            box-shadow: var(--shadow);
            transition: transform 0.18s ease, border-color 0.18s ease;
        }
        .news-card:hover {
            transform: translateY(-2px);
            border-color: var(--accent);
        }
        .card-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
        }
        .badge {
            font-size: 0.75rem;
            font-weight: 600;
            color: var(--accent);
            background: var(--accent-soft);
            padding: 4px 10px;
            border-radius: 6px;
        }
        .number {
            font-size: 0.85rem;
            font-weight: 700;
            color: var(--text-light);
        }
        h3 {
            font-size: 1.25rem;
            font-weight: 700;
            margin: 0 0 10px;
            line-height: 1.35;
            color: var(--text-main);
        }
        .news-card p {
            margin: 0 0 16px;
            color: var(--text-muted);
            font-size: 0.96rem;
        }
        .card-footer {
            padding-top: 12px;
            border-top: 1px solid var(--border);
            display: flex;
            justify-content: flex-end;
        }
        .source-link {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 0.86rem;
            font-weight: 600;
            color: var(--accent);
            text-decoration: none;
        }
        .source-link:hover {
            text-decoration: underline;
        }
        footer {
            margin-top: 56px;
            padding-top: 24px;
            border-top: 1px solid var(--border);
            text-align: center;
            font-size: 0.85rem;
            color: var(--text-light);
        }
    </style>
</head>
<body>
    <div class="top-bar">
        <div><span class="live-dot"></span>Otomatik Günlük Derleme</div>
        <div>__TODAY__</div>
    </div>
    <div class="container">
        <header>
            <div class="edition-tag">GÜNLÜK SAYI • 10 ÖNE ÇIKAN GELİŞME</div>
            <h1>Yapay Zeka Bülteni</h1>
            <p class="subtitle">Küresel yapay zeka ekosisteminden seçilmiş en önemli gelişmeler ve analizler</p>
        </header>
        <main>
            __NEWS_HTML__
        </main>
        <footer>
            Bu bülten her gün 08:30'da otomatik olarak derlenip yayınlanmaktadır.
        </footer>
    </div>
</body>
</html>"""

final_html = html_template.replace("__TODAY__", today).replace("__NEWS_HTML__", news_html)

with open("index.html", "w", encoding="utf-8") as f:
    f.write(final_html)
