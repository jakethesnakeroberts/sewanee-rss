import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

URL = "https://www.statnews.com/staff/helen-branswell/"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def parse_stat_date(date_str):
    if not date_str:
        return datetime.now(timezone.utc)
    cleaned = (
        date_str.replace("Sept.", "Sep")
        .replace("Jan.", "Jan")
        .replace("Feb.", "Feb")
        .replace("Aug.", "Aug")
        .replace("Oct.", "Oct")
        .replace("Nov.", "Nov")
        .replace("Dec.", "Dec")
        .strip()
    )
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(cleaned, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return datetime.now(timezone.utc)

def get_articles():
    r = requests.get(URL, headers=HEADERS, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    items = []
    seen = set()

    for art in soup.select("article.topic-block__preview"):
        title_el = art.select_one("a.topic-block__preview-title")
        if not title_el:
            continue
        link = title_el.get("href", "").strip()
        if not link or link in seen:
            continue
        seen.add(link)

        # Clean out the hidden "STAT Plus: " sr-only span if present
        title = " ".join(title_el.get_text(" ", strip=True).split())
        title = title.removeprefix("STAT Plus:").strip()

        is_plus = "plus" in (art.get("class") or [])
        if is_plus:
            title = f"[STAT Plus] {title}"

        cat_el = art.select_one("a.topic-block__meta-topic")
        category = cat_el.get_text(strip=True) if cat_el else "Health"

        author_links = art.select(".topic-block__meta-by a.author-name-link")
        authors = ", ".join(a.get_text(strip=True) for a in author_links) if author_links else "Helen Branswell"

        date_el = art.select_one(".topic-block__meta-by p.date")
        date_str = date_el.get_text(strip=True) if date_el else ""
        pub_dt = parse_stat_date(date_str)

        img_el = art.select_one("img.topic-block__preview-img")
        img_src = ""
        if img_el:
            img_src = img_el.get("data-src") or img_el.get("src") or ""
            if "stat-lazy-load" in img_src:
                img_src = ""

        desc = f"<p><strong>{category}</strong>"
        if date_str:
            desc += f" · {date_str}"
        desc += f"</p><p>By {authors}</p>"
        if is_plus:
            desc += "<p><em>Subscriber-only (STAT Plus)</em></p>"
        if img_src:
            desc += f"<p><img src='{img_src}'/></p>"

        items.append({
            "title": title,
            "link": link,
            "category": category,
            "author": authors,
            "description": desc,
            "pub_dt": pub_dt,
        })

    return items

def build_rss():
    articles = get_articles()

    fg = FeedGenerator()
    fg.id(URL)
    fg.title("Helen Branswell — STAT News")
    fg.link(href=URL, rel="alternate")
    fg.description("Articles by infectious diseases correspondent Helen Branswell at STAT News.")
    fg.language("en")

    for item in articles:
        fe = fg.add_entry()
        fe.id(item["link"])
        fe.title(item["title"])
        fe.link(href=item["link"])
        fe.description(item["description"])
        fe.category(term=item["category"])
        fe.author({"name": item["author"]})
        fe.published(item["pub_dt"])

    fg.rss_file("branswell.xml", pretty=True)
    print(f"Generated branswell.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
