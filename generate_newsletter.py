import os
import feedparser
from datetime import datetime
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
today = datetime.now().strftime("%d.%m.%Y")

# Güvenilir yapay zeka RSS kaynakları
rss_urls = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
]

articles = []
for url in rss_urls:
    feed = feedparser.parse(url)
    for entry in feed.entries[:5]:
        articles.append(f"- {entry.title}: {entry.get('summary', '')[:250]}")

raw_news = "\n".join(articles)

prompt = f"""
Bugünün tarihi: {today}.
Aşağıdaki güncel yapay zeka haber başlıklarından en önemli 5 tanesini seç ve Türkçe olarak bülten formatında özetle.
Her haber için:
- Dikkat çekici bir Türkçe başlık (<h3>)
- 2-3 cümlelik net bir Türkçe özet (<p>)
içeren temiz bir HTML fragmenti üret. Sadece haber maddelerini döndür, <html>, <body> veya ```html kod blokları ekleme.

Haberler:
{raw_news}
"""

# Ücretsiz katman kotalarına uygun modelleri sırayla dene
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
    raise RuntimeError("Hicbir modelden yanit alinamadi. AI Studio'dan yeni bir projede API anahtari olusturun.")

full_html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Günlük Yapay Zeka Bülteni - {today}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; max-width: 760px; margin: 40px auto; padding: 0 20px; line-height: 1.6; color: #1f2937; background: #f9fafb; }}
        header {{ border-bottom: 2px solid #2563eb; padding-bottom: 16px; margin-bottom: 32px; }}
        h1 {{ margin: 0; color: #111827; font-size: 1.8rem; }}
        .date {{ color: #6b7280; font-size: 0.95rem; margin-top: 6px; }}
        article {{ background: #ffffff; padding: 24px; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
        h3 {{ color: #1d4ed8; margin-top: 24px; }}
        footer {{ margin-top: 40px; text-align: center; font-size: 0.85rem; color: #9ca3af; }}
    </style>
</head>
<body>
    <header>
        <h1>Günlük Yapay Zeka Bülteni</h1>
        <div class="date">Tarih: {today} | Otomatik Derleme</div>
    </header>
    <article>
        {news_html}
    </article>
    <footer>
        Gemini API & GitHub Pages ile otomatik oluşturulmuştur.
    </footer>
</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(full_html)
