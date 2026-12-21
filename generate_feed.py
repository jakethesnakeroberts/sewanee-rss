import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://thesewaneereview.com"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_article_snippet(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        # 1. Try Open Graph / meta description first
        og_desc = soup.select_one('meta[property="og:description"]')
        meta_desc = soup.select_one('meta[name="description"]')
        if og_desc and og_desc.get("content", "").strip():
            return og_desc["content"].strip()
        if meta_desc and meta_desc.get("content", "").strip():
            return meta_desc["content"].strip()

        # 2. Fallback: first real paragraph inside the article/main body
        container = soup.select_one("article") or soup.select_one("main") or soup.body
        if container:
            for p in container.select("p"):
                text = " ".join(p.get_text(" ", strip=True).split())
                if len(text) >= 40:
                    return text[:350] + ("…" if len(text) > 350 else "")
        return ""
    except Exception as e:
        print(f"Snippet warning for {url}: {e}")
        return ""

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
                    "issue_label": issue_label,
                    "cover_img": cover_img,
                })
        browser.close()

    # Fetch snippets for each article outside Playwright (much faster)
    for item in articles:
        snippet = fetch_article_snippet(item["link"])
        desc = f"<p><strong>{item['category']}</strong> from {item['issue_label']} by {item['author']}.</p>"
        if snippet:
            desc += f"<p>{snippet}</p>"
        if item["cover_img"]:
            desc += f"<p><img src='{item['cover_img']}'/></p>"
        item["description"] = desc

    return articles

def get_blog_posts():
    articles = []
    try:
        r = requests.get(f"{BASE_URL}/blog", headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        seen_blog = set()
        for a in soup.select("a[href*='/blog/']"):
            href = a.get("href", "")
            title = a.get_text(strip=True)
            if not title or len(title) < 5 or href.endswith("/blog"):
                continue
            if href.startswith("//"):
                href = "https:" + href
            elif href.startswith("/"):
                href = BASE_URL + href
            if href in seen_blog:
                continue
            seen_blog.add(href)

            snippet = fetch_article_snippet(href)
            desc = f"<p>{snippet}</p>" if snippet else f"<p>{title}</p>"

            articles.append({
                "title": f"[Blog] {title}",
                "link": href,
                "category": "Blog",
                "author": "The Sewanee Review",
                "description": desc,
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
