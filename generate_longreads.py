import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

URL = "https://longreads.com/picks/"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_articles():
    r = requests.get(URL, headers=HEADERS, timeout=15)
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
        seen.add(link)

        title = " ".join(title_el.get_text(" ", strip=True).split())

        sub_el = art.select_one(".newspack-post-subtitle")
        subtitle = " ".join(sub_el.get_text(" ", strip=True).split()) if sub_el else ""

        excerpt_el = art.select_one(".entry-wrapper p")
        excerpt = " ".join(excerpt_el.get_text(" ", strip=True).split()) if excerpt_el else ""

        img_el = art.select_one(".post-thumbnail img")
        img_src = img_el.get("src", "") if img_el else ""

        time_el = art.select_one("time.entry-date")
        pub_date = time_el.get("datetime") if time_el else None

        classes = " ".join(art.get("class", []))
        category = "Top 5" if "category-top-5" in classes else "Editors' Pick"

        # Pull author name from the "Author | Publication | Date | Words" subtitle if present
        author = "Longreads"
        if "|" in subtitle and category == "Editors' Pick":
            author = subtitle.split("|")[0].strip()

        desc = f"<p><strong>{category}</strong></p>"
        if subtitle:
            desc += f"<p><em>{subtitle}</em></p>"
        if excerpt:
            desc += f"<p>{excerpt}</p>"
        if img_src:
            desc += f"<p><img src='{img_src}'/></p>"

        items.append({
            "title": f"{title} ({author})" if author != "Longreads" else title,
            "link": link,
            "category": category,
            "author": author,
            "description": desc,
            "pub_date": pub_date,
        })

    return items

def build_rss():
    articles = get_articles()

    fg = FeedGenerator()
    fg.id(URL)
    fg.title("Longreads — Editors' Picks")
    fg.link(href=URL, rel="alternate")
    fg.description("Curated Editors' Picks and Top 5 Longreads of the Week.")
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

    fg.rss_file("longreads.xml", pretty=True)
    print(f"Generated longreads.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
