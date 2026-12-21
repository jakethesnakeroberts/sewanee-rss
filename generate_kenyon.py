from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

URL = "https://kenyonreview.org/journals/"

def get_current_issue():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_selector(".archive-feed__list-item .journal-card", timeout=20000)
        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    card = soup.select_one(".archive-feed__list-item .journal-card")
    if not card:
        raise ValueError("Could not find .journal-card on page")

    issue_title_el = card.select_one("h2.journal-card__title a")
    issue_link = issue_title_el.get("href", URL) if issue_title_el else URL
    volume_el = card.select_one("p.journal-card__volume")
    volume = volume_el.get_text(strip=True) if volume_el else ""
    img_el = card.select_one(".journal-card__main-image img")
    cover_img = img_el.get("src", "") if img_el else ""

    articles = []
    for cat_block in card.select("li.journal-card__pieces-list-item"):
        cat_el = cat_block.select_one(".journal-card__pieces-trigger--text")
        category = cat_el.get_text(strip=True) if cat_el else "Journal"

        for li in cat_block.select("li.journal-card__pieces-list__inner-item"):
            a = li.select_one("a")
            if not a:
                continue
            link = a.get("href", "")
            title = " ".join(a.get_text(strip=True).split())

            author_parts = []
            for sibling in li.contents:
                if sibling == a:
                    break
                if isinstance(sibling, str):
                    author_parts.append(sibling.strip())
            author = " ".join(filter(None, author_parts)) or "The Kenyon Review"

            desc = f"<p><strong>{category}</strong> ({volume}) by {author}</p>"
            if cover_img:
                desc += f"<p><img src='{cover_img}'/></p>"

            articles.append({
                "title": f"{title} — {author}" if author != "The Kenyon Review" else title,
                "link": link,
                "category": category,
                "author": author,
                "description": desc,
            })
    return issue_link, volume, articles

def build_rss():
    issue_link, volume, articles = get_current_issue()

    fg = FeedGenerator()
    fg.id(URL)
    fg.title(f"The Kenyon Review — {volume}" if volume else "The Kenyon Review")
    fg.link(href=issue_link, rel="alternate")
    fg.description("Current issue pieces from The Kenyon Review.")
    fg.language("en")

    seen = set()
    for item in articles:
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

    fg.rss_file("kenyon.xml", pretty=True)
    print(f"Generated kenyon.xml with {len(seen)} articles.")

if __name__ == "__main__":
    build_rss()
