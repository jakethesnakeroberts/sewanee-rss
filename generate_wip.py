import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://worksinprogress.co"
ARCHIVE_URL = f"{BASE_URL}/archive/"

def slug_to_title(href):
    slug = href.rstrip("/").split("/")[-1]
    return slug.replace("-", " ").title()

def get_articles():
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(ARCHIVE_URL, headers=headers, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # Grab the 2 most recent issue cards (e.g. latest Issue + Notes if present)
    cards = soup.select(".issues-page__issues-mobile .issue-card")[:2]
    by_link = {}

    for card in cards:
        issue_el = card.select_one(".issue-card__title-bar-text")
        issue_name = issue_el.get_text(strip=True) if issue_el else "Archive"

        for a in card.select(".issue-card__featuring-authors a.author-link"):
            href = a.get("href", "")
            if not href:
                continue
            link = f"{BASE_URL}{href}" if href.startswith("/") else href
            author = a.get_text(strip=True)

            if link in by_link:
                if author not in by_link[link]["authors"]:
                    by_link[link]["authors"].append(author)
            else:
                by_link[link] = {
                    "title": slug_to_title(href),
                    "link": link,
                    "issue": issue_name,
                    "authors": [author],
                }

    articles = []
    for item in by_link.values():
        author_str = ", ".join(item["authors"])
        articles.append({
            "title": f"{item['title']} — {author_str}",
            "link": item["link"],
            "category": item["issue"],
            "author": author_str,
            "description": f"<p><strong>{item['issue']}</strong> by {author_str}</p>",
        })
    return articles

def build_rss():
    articles = get_articles()

    fg = FeedGenerator()
    fg.id(ARCHIVE_URL)
    fg.title("Works in Progress — Articles")
    fg.link(href=ARCHIVE_URL, rel="alternate")
    fg.description("Recent articles from Works in Progress.")
    fg.language("en")

    for item in articles:
        fe = fg.add_entry()
        fe.id(item["link"])
        fe.title(item["title"])
        fe.link(href=item["link"])
        fe.description(item["description"])
        fe.category(term=item["category"])
        fe.author({"name": item["author"]})
        fe.published(datetime.now(timezone.utc))

    fg.rss_file("wip.xml", pretty=True)
    print(f"Generated wip.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
