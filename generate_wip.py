import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://worksinprogress.co"
ARCHIVE_URL = f"{BASE_URL}/archive/"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def slug_to_title(href):
    slug = href.rstrip("/").split("/")[-1]
    return slug.replace("-", " ").title()

def fetch_article_meta(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        og_title = soup.select_one('meta[property="og:title"]')
        title_tag = soup.select_one("title")
        h1_tag = soup.select_one("h1")

        title = None
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
        elif h1_tag:
            title = " ".join(h1_tag.get_text(strip=True).split())
        elif title_tag:
            title = title_tag.get_text(strip=True)

        if title:
            for suffix in [" - Works in Progress", " | Works in Progress", " — Works in Progress"]:
                if title.endswith(suffix):
                    title = title[: -len(suffix)].strip()

        og_desc = soup.select_one('meta[property="og:description"]')
        meta_desc = soup.select_one('meta[name="description"]')
        description = ""
        if og_desc and og_desc.get("content"):
            description = og_desc["content"].strip()
        elif meta_desc and meta_desc.get("content"):
            description = meta_desc["content"].strip()

        return title, description
    except Exception as e:
        print(f"Warning fetching {url}: {e}")
        return None, ""

def get_articles():
    r = requests.get(ARCHIVE_URL, headers=HEADERS, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # Grab the 2 most recent issue cards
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
                    "fallback_title": slug_to_title(href),
                    "link": link,
                    "issue": issue_name,
                    "authors": [author],
                }

    articles = []
    for item in by_link.values():
        author_str = ", ".join(item["authors"])
        exact_title, subtitle = fetch_article_meta(item["link"])
        title = exact_title or item["fallback_title"]

        desc = f"<p><strong>{item['issue']}</strong> by {author_str}</p>"
        if subtitle:
            desc += f"<p>{subtitle}</p>"

        articles.append({
            "title": f"{title} — {author_str}",
            "link": item["link"],
            "category": item["issue"],
            "author": author_str,
            "description": desc,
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
