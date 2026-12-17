import os
import re
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import feedparser
from datetime import datetime, timezone, timedelta
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

# Türkiye saati (UTC+3) hesaplama
tr_tz = timezone(timedelta(hours=3))
now_tr = datetime.now(tr_tz)
today_str = now_tr.strftime("%d.%m.%Y")
file_date = now_tr.strftime("%Y-%m-%d")

# Sabah veya Akşam sayısı belirleme
if now_tr.hour < 15:
    edition_name = "Sabah Sayısı"
    edition_slug = "sabah"
else:
    edition_name = "Akşam Sayısı"
    edition_slug = "aksam"

full_edition_title = f"{today_str} • {edition_name}"
archive_filename = f"{file_date}-{edition_slug}.html"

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
Bülten Tarihi ve Dönemi: {full_edition_title}.
Aşağıdaki güncel yapay zeka haberlerinden birbirinden farklı ve en önemli 10 tanesini seç. Bunları profesyonel bir teknoloji bülteni editörü diliyle Türkçe olarak derle.

Çıktıyı TAM OLARAK aşağıdaki HTML yapısında üret (önce tek bir genel özet kutusu, ardından 10 adet haber kartı):

<div class="tldr-box">
  <div class="tldr-label">SAYI ÖZETİ ({edition_name.upper()})</div>
  <p>Bu sayıdaki 10 haberin genel yapay zeka gündemini özetleyen akıcı 2 cümlelik değerlendirme.</p>
</div>

<div class="news-grid">
  <article class="news-card">
    <div class="card-meta">
      <span class="badge">Kategori</span>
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

# Arşiv klasörünü ve meta verisini hazırla
os.makedirs("arsiv", exist_ok=True)
meta_path = os.path.join("arsiv", "index.json")

if os.path.exists(meta_path):
    with open(meta_path, "r", encoding="utf-8") as f:
        archive_list = json.load(f)
else:
    archive_list = []

# Aynı tarih+dönem varsa güncelle, yoksa en başa ekle
archive_list = [item for item in archive_list if item["file"] != archive_filename]
archive_list.insert(0, {
    "file": archive_filename,
    "title": full_edition_title,
    "date": today_str,
    "edition": edition_name
})

# Son 60 sayıyı (30 günlük sabah/akşam arşivi) listede tut
archive_list = archive_list[:60]

with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(archive_list, f, ensure_ascii=False, indent=2)

def build_archive_nav(is_subpage=False):
    prefix = "" if is_subpage else "arsiv/"
    home_link = "../index.html" if is_subpage else "index.html"

    items_html = (
        f'<a class="archive-pill current-pill" '
        f'style="display:inline-block; white-space:nowrap; padding:5px 12px; margin:0 6px 8px 0; '
        f'border-radius:6px; background:#2563eb; border:1px solid #2563eb; color:#ffffff; '
        f'text-decoration:none; font-size:12px; font-weight:600;" '
        f'href="{home_link}">Son Sayı</a>\n'
    )

    # Hem webde hem mailde düzenli görünmesi için son 8 sayıyı göster
    for item in archive_list[:8]:
        href = f"{prefix}{item['file']}"
        is_morning = "Sabah" in item["edition"]
        icon = "☀️" if is_morning else "🌙"
        short_edition = "Sabah" if is_morning else "Akşam"
        short_date = item["date"][:5]  # "17.12.2026" -> "17.12"

        bg = "#fffbeb" if is_morning else "#f1f5f9"
        border = "#fde68a" if is_morning else "#cbd5e1"
        text_color = "#92400e" if is_morning else "#334155"

        items_html += (
            f'<a class="archive-pill" '
            f'style="display:inline-block; white-space:nowrap; padding:5px 12px; margin:0 6px 8px 0; '
            f'border-radius:6px; background:{bg}; border:1px solid {border}; color:{text_color}; '
            f'text-decoration:none; font-size:12px; font-weight:600;" '
            f'href="{href}">{icon} {short_date} {short_edition}</a>\n'
        )
    return items_html

html_template = """<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Bülten | __TITLE__</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background-color: #f8fafc;
            color: #0f172a;
            margin: 0;
            padding: 0;
            line-height: 1.65;
        }
        .container {
            max-width: 780px;
            margin: 0 auto;
            padding: 32px 20px 60px;
        }
        header {
            text-align: center;
            margin-bottom: 24px;
            padding-bottom: 20px;
            border-bottom: 2px solid #e2e8f0;
        }
        .edition-tag {
            display: inline-block;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: #2563eb;
            background: #eff6ff;
            padding: 5px 14px;
            border-radius: 999px;
            margin-bottom: 10px;
        }
        h1 {
            font-size: 30px;
            font-weight: 800;
            margin: 0 0 8px;
            color: #0f172a;
        }
        .subtitle {
            color: #475569;
            font-size: 14px;
            margin: 0;
        }
        .archive-bar {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 16px 20px 10px;
            margin-bottom: 28px;
        }
        .archive-title {
            font-size: 12px;
            font-weight: 700;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 10px;
        }
        .archive-list {
            display: block;
            line-height: 2.2;
        }
        .archive-pill {
            display: inline-block;
            white-space: nowrap;
            font-size: 12px;
            font-weight: 600;
            padding: 5px 12px;
            margin: 0 6px 8px 0;
            border-radius: 6px;
            text-decoration: none;
            border: 1px solid #e2e8f0;
            color: #334155;
            background: #f8fafc;
            line-height: 1.4;
        }
        .archive-pill:hover {
            border-color: #2563eb !important;
            color: #2563eb !important;
        }
        .current-pill {
            background: #2563eb;
            color: #ffffff !important;
            border-color: #2563eb;
        }
        .tldr-box {
            background: #eff6ff;
            border-left: 4px solid #2563eb;
            border-radius: 8px;
            padding: 16px 20px;
            margin-bottom: 24px;
        }
        .tldr-label {
            font-size: 11px;
            font-weight: 700;
            color: #2563eb;
            margin-bottom: 4px;
        }
        .tldr-box p {
            margin: 0;
            font-size: 14px;
            color: #1e293b;
        }
        .news-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 22px;
            margin-bottom: 16px;
        }
        .card-meta {
            display: flex;
            justify-content: space-between;
            margin-bottom: 8px;
        }
        .badge {
            font-size: 11px;
            font-weight: 600;
            color: #2563eb;
            background: #eff6ff;
            padding: 3px 8px;
            border-radius: 4px;
        }
        .number {
            font-size: 12px;
            font-weight: 700;
            color: #94a3b8;
        }
        h3 {
            font-size: 18px;
            margin: 0 0 8px;
            color: #0f172a;
        }
        .news-card p {
            margin: 0 0 12px;
            color: #475569;
            font-size: 14px;
        }
        .source-link {
            font-size: 13px;
            font-weight: 600;
            color: #2563eb;
            text-decoration: none;
        }
        footer {
            margin-top: 36px;
            text-align: center;
            font-size: 12px;
            color: #94a3b8;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="edition-tag">__TITLE__</div>
            <h1>Yapay Zeka Bülteni</h1>
            <p class="subtitle">Her gün 08:30 ve 20:30'da güncellenen yapay zeka gündemi ve arşivi</p>
        </header>

        <nav class="archive-bar">
            <div class="archive-title">Bülten Arşivi (Önceki Sayılar)</div>
            <div class="archive-list">
                __ARCHIVE_NAV__
            </div>
        </nav>

        <main>
            __NEWS_HTML__
        </main>

        <footer>
            Bu bülten her gün 08:30 ve 20:30'da otomatik olarak derlenip arşivlenmektedir.
        </footer>
    </div>
</body>
</html>"""

# 1. Ana sayfa (index.html) oluştur
main_html = (
    html_template.replace("__TITLE__", full_edition_title)
    .replace("__ARCHIVE_NAV__", build_archive_nav(is_subpage=False))
    .replace("__NEWS_HTML__", news_html)
)
with open("index.html", "w", encoding="utf-8") as f:
    f.write(main_html)

# 2. Kalıcı blog arşiv sayfası (arsiv/YYYY-MM-DD-sabah.html) oluştur
subpage_html = (
    html_template.replace("__TITLE__", full_edition_title)
    .replace("__ARCHIVE_NAV__", build_archive_nav(is_subpage=True))
    .replace("__NEWS_HTML__", news_html)
)
with open(os.path.join("arsiv", archive_filename), "w", encoding="utf-8") as f:
    f.write(subpage_html)

# 3. E-posta gönderimi (varsa - BCC ile gizli gönderim ve tam URL dönüşümü)
gmail_user = os.environ.get("GMAIL_USER")
gmail_password = os.environ.get("GMAIL_APP_PASSWORD")
recipient_email = os.environ.get("RECIPIENT_EMAIL")

if gmail_user and gmail_password and recipient_email:
    base_url = "[https://yoldas-erdogan.github.io/yapay-zeka-bulteni/](https://yoldas-erdogan.github.io/yapay-zeka-bulteni/)"
    # Göreceli linkleri e-posta için tam GitHub Pages linkine çevir
    email_html = main_html.replace('href="arsiv/', f'href="{base_url}arsiv/')
    email_html = email_html.replace('href="index.html"', f'href="{base_url}"')

    # Hem virgül (,) hem noktalı virgül (;) ile ayrılmış adresleri destekle
    recipients = [e.strip() for e in re.split(r"[;,]", recipient_email) if e.strip()]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"AI Bülten ({full_edition_title})"
    msg["From"] = f"AI Bülten <{gmail_user}>"
    msg["To"] = gmail_user  # Alıcılar birbirini görmez
    msg.attach(MIMEText(email_html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, recipients, msg.as_string())
    print(f"Bulten {len(recipients)} aliciya BCC olarak gonderildi.")
