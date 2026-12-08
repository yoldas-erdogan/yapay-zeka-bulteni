import os
from datetime import datetime
from google import genai
from google.genai import types

# Gemini istemcisini başlat
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

today = datetime.now().strftime("%d.%m.%Y")

prompt = f"""
Bugünün tarihi: {today}.
Son 24 saat içinde dünyada ve Türkiye'de gerçekleşen en önemli 5 yapay zeka haberini araştır.
Her haber için:
- Dikkat çekici bir başlık (<h3>)
- 2-3 cümlelik net bir özet (<p>)
- Varsa ilgili kurum veya model adı
içeren temiz bir HTML fragmenti üret. Sadece haber maddelerini döndür, <html>, <body> veya ```html kod blokları ekleme.
"""

# Güncel model (gemini-3.5-flash-lite) ve Google Search aracı ile içerik üretimi
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        tools=[{"google_search": {}}],
        temperature=0.4,
    ),
)

# Olası markdown kod bloğu işaretlerini temizle
news_html = response.text.replace("```html", "").replace("```", "").strip()

# Şık ve mobil uyumlu ana sayfa şablonu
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
