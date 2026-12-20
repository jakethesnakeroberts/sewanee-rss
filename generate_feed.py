import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://thesewaneereview.com"

def get_magazine_articles():
    articles = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/the-magazine", wait_until="networkidle")
        page.wait_for_selector(".component-expanded a.issue-article", timeout=15000)

        issue_label = page.locator(".component-expanded .header-issue-label a").inner_text().strip()
        cover_img = page.locator(".component-expanded .magazine-item-image").get_attribute("src")

        for cat_block in page.locator(".component-expanded .issue-category").all():
            category = cat_block.locator(".header-content-category").inner_text().strip()
            for a in cat_block.locator("a.issue-article").all():
                href = a.get_attribute("href")
                if href.startswith("//"):
                    href = "https:" + href
                elif href.startswith("/"):
                    href = BASE_URL + href

                author = a.locator(".item-author").inner_text().strip().rstrip(",")
                title = a.locator(".item-title").inner_text().strip()

                articles.append({
                    "title": f"{title} — {author}",
                    "link": href,
                    "category": category,
                    "author": author,
                    "description": f"{category} from {issue_label} by {author}.<br><img src='{cover_img}'/>"
                })
        browser.close()
    return articles

def get_blog_posts():
    articles = []
    try:
        r = requests.get(f"{BASE_URL}/blog", timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.select("a[href*='/blog/']"):
            href = a.get("href", "")
            title = a.get_text(strip=True)
            if not title or len(title) < 5 or href.endswith("/blog"):
                continue
            if href.startswith("//"):
                href = "https:" + href
            elif href.startswith("/"):
                href = BASE_URL + href
            articles.append({
                "title": f"[Blog] {title}",
                "link": href,
                "category": "Blog",
                "author": "The Sewanee Review",
                "description": title
            })
    except Exception as e:
        print(f"Blog scrape warning: {e}")
    return articles

def build_rss():
    fg = FeedGenerator()
    fg.id(f"{BASE_URL}/the-magazine")
    fg.title("The Sewanee Review — Articles")
    fg.link(href=f"{BASE_URL}/the-magazine", rel="alternate")
    fg.description("Current issue articles and blog posts from The Sewanee Review.")
    fg.language("en")

    seen = set()
    all_items = get_magazine_articles() + get_blog_posts()

    for item in all_items:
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

    fg.rss_file("sewanee.xml", pretty=True)
    print(f"Generated sewanee.xml with {len(seen)} articles.")

if __name__ == "__main__":
    build_rss()
