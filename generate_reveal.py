import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://revealnews.org"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_articles():
    r = requests.get(BASE_URL, headers=HEADERS, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    items = []
    seen = set()

    for art in soup.select(".wp-block-newspack-blocks-homepage-articles article"):
        title_el = art.select_one(".entry-title a")
        if not title_el:
            continue
        link = title_el.get("href", "").strip()
        if not link or link in seen:
            continue
        if "/podcast/" in link or "/episodes/" in link:
            continue
        seen.add(link)

        title = " ".join(title_el.get_text(" ", strip=True).split())

        cat_el = art.select_one(".cat-links a")
        category = cat_el.get_text(strip=True) if cat_el else "Reveal"

        excerpt_el = art.select_one(".entry-wrapper p")
        excerpt = " ".join(excerpt_el.get_text(" ", strip=True).split()) if excerpt_el else ""

        author_links = art.select(".byline .author a")
        authors = ", ".join(a.get_text(strip=True) for a in author_links) if author_links else "Reveal"

        img_el = art.select_one(".post-thumbnail img")
        img_src = img_el.get("src", "") if img_el else ""

        time_el = art.select_one("time.entry-date")
        pub_date = time_el.get("datetime") if time_el else None

        desc = f"<p><strong>{category}</strong> by {authors}</p>"
        if excerpt:
            desc += f"<p>{excerpt}</p>"
        if img_src:
            desc += f"<p><img src='{img_src}'/></p>"

        items.append({
            "title": title,
            "link": link,
            "category": category,
            "author": authors,
            "description": desc,
            "pub_date": pub_date,
        })

    return items

def build_rss():
    articles = get_articles()

    fg = FeedGenerator()
    fg.id(BASE_URL)
    fg.title("Reveal — Investigative Articles")
    fg.link(href=BASE_URL, rel="alternate")
    fg.description("Written investigations and articles from Reveal (no podcast episodes).")
    fg.language("en")

    for item in articles:
        fe = fg.add_entry()
        fe.id(item["link"])
        fe.title(item["title"])
        fe.link(href=item["link"])
        fe.description(item["description"])
        fe.category(term=item["category"])
        fe.author({"name": item["author"]})
        if item["pub_date"]:
            try:
                fe.published(datetime.fromisoformat(item["pub_date"]))
            except ValueError:
                fe.published(datetime.now(timezone.utc))
        else:
            fe.published(datetime.now(timezone.utc))

    fg.rss_file("reveal.xml", pretty=True)
    print(f"Generated reveal.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
