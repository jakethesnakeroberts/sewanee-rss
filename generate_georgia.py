import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://www.thegeorgiareview.com"
SECTIONS = [
    f"{BASE_URL}/gr/features/",
    f"{BASE_URL}/gr/art/",
    f"{BASE_URL}/gr/reviews/",
]

def scrape_section(url):
    items = []
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    for article in soup.select("main#site-content article.post"):
        title_el = article.select_one("h2.entry-title a")
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        link = title_el.get("href", "")

        cat_el = article.select_one(".post-cat a")
        category = cat_el.get_text(strip=True) if cat_el else "Features"

        author_el = article.select_one(".single-author p.author a")
        author = " ".join(author_el.get_text(strip=True).split()) if author_el else "The Georgia Review"

        excerpt_el = article.select_one(".excerpt p")
        excerpt = excerpt_el.get_text(strip=True) if excerpt_el else ""

        items.append({
            "title": f"{title} — {author}",
            "link": link,
            "category": category,
            "author": author,
            "description": f"<p><strong>{category}</strong> by {author}</p><p>{excerpt}</p>"
        })
    return items

def build_rss():
    fg = FeedGenerator()
    fg.id(f"{BASE_URL}/gr/features/")
    fg.title("The Georgia Review — Articles")
    fg.link(href=f"{BASE_URL}/gr/features/", rel="alternate")
    fg.description("Features, Art, and Reviews from The Georgia Review.")
    fg.language("en")

    seen = set()
    for url in SECTIONS:
        try:
            for item in scrape_section(url):
                if item["link"] in seen:
                    continue
                seen.add(item["link"])

                fe = fg.add_entry()
                fe.id(item["link"])
                fe.title(item["title"])
                fe.link(href=item["link"])
                fe.description(item["description"])
                fe.category(term=item["category"])
                fe.author({"name": item["author"]})
                fe.published(datetime.now(timezone.utc))
        except Exception as e:
            print(f"Warning scraping {url}: {e}")

    fg.rss_file("georgia.xml", pretty=True)
    print(f"Generated georgia.xml with {len(seen)} articles.")

if __name__ == "__main__":
    build_rss()
