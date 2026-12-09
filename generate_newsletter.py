import os
import feedparser
from datetime import datetime
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
today = datetime.now().strftime("%d.%m.%Y")

# Güvenilir yapay zeka RSS kaynakları ve okunabilir isimleri
rss_sources = [
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
]

articles = []
for source_name, url in rss_sources:
    feed = feedparser.parse(url)
    for entry in feed.entries[:5]:
        link = entry.get("link", "")
        summary = entry.get("summary", "")[:250]
        articles.append(f"- Kaynak: {source_name} | Link: {link} | Başlık: {entry.title} | Özet: {summary}")

raw_news = "\n".join(articles)

prompt = f"""
Bugünün tarihi: {today}.
Aşağıdaki güncel yapay zeka haberlerinden en önemli 5 tanesini seç ve Türkçe olarak bülten formatında özetle.
Her haber için tam olarak şu HTML yapısını kullan:
<div class="news-item">
  <h3>Dikkat çekici Türkçe başlık</h3>
  <p>2-3 cümlelik net Türkçe özet.</p>
  <a class="source-link" href="HABERİN_ORİJİNAL_LİNKİ" target="_blank" rel="noopener noreferrer">Haberi Oku (Kaynak Adı) &rarr;</a>
</div>

Kurallar:
- Her haberin linki, o habere ait verilen orijinal Link ile birebir aynı olmalıdır.
- Sadece bu <div class="news-item"> bloklarını döndür; <html>, <body> veya ```html kod blokları ekleme.

Haberler:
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
        .news-item {{ padding-bottom: 20px; margin-bottom: 20px; border-bottom: 1px solid #e5e7eb; }}
        .news-item:last-child {{ border-bottom: none; margin-bottom: 0; padding-bottom: 0; }}
        h3 {{ color: #1d4ed8; margin-top: 0; margin-bottom: 8px; }}
        p {{ margin-top: 0; margin-bottom: 10px; }}
        .source-link {{ display: inline-block; font-size: 0.9rem; font-weight: 500; color: #2563eb; text-decoration: none; }}
        .source-link:hover {{ text-decoration: underline; }}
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
