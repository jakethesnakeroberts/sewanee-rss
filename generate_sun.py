from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://www.thesunmagazine.org"
ARCHIVES_URL = f"{BASE_URL}/archives"

def abs_url(href):
    if not href:
        return ""
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return BASE_URL + href
    return href

def get_articles():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.goto(ARCHIVES_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_selector(".read-column-left .block", timeout=20000)
        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    items = []
    seen = set()

    # 1. Main column featured/archive blocks (includes full excerpts)
    for block in soup.select(".read-column-left .block"):
        title_el = block.select_one("h2 a.link-title")
        if not title_el:
            continue
        link = abs_url(title_el.get("href", ""))
        if not link or link in seen:
            continue
        seen.add(link)

        title = " ".join(title_el.get_text(strip=True).split())
        cat_el = block.select_one(".category a")
        category = cat_el.get_text(strip=True) if cat_el else "The Sun"

        author_el = block.select_one(".author a")
        author = author_el.get_text(strip=True).removeprefix("By ").strip() if author_el else "The Sun Magazine"

        paras = [
            " ".join(p.get_text(" ", strip=True).split())
            for p in block.select("p")
            if p.get_text(strip=True)
        ]
        excerpt = " ".join(paras)

        img_el = block.select_one(".img-container img")
        img_src = abs_url(img_el.get("src", "")) if img_el else ""

        desc = f"<p><strong>{category}</strong> by {author}</p>"
        if excerpt:
            desc += f"<p>{excerpt}</p>"
        if img_src:
            desc += f"<p><img src='{img_src}'/></p>"

        items.append({
            "title": f"{title} — {author}" if author != "The Sun Magazine" else title,
            "link": link,
            "category": category,
            "author": author,
            "description": desc,
        })

    # 2. Current Issue mega-menu highlights
    for card in soup.select(".mega-menu-article"):
        title_el = card.select_one(".title a.link-title")
        if not title_el:
            continue
        link = abs_url(title_el.get("href", ""))
        if not link or link in seen:
            continue
        seen.add(link)

        title = " ".join(title_el.get_text(strip=True).split())
        cat_el = card.select_one(".type a")
        category = cat_el.get_text(strip=True) if cat_el else "Current Issue"

        author_el = card.select_one(".author a")
        author = author_el.get_text(strip=True).removeprefix("By ").strip() if author_el else "The Sun Magazine"

        subtitle_el = card.select_one(".subtitle")
        subtitle = subtitle_el.get_text(strip=True) if subtitle_el else ""
        resume_el = card.select_one(".resume")
        resume = " ".join(resume_el.get_text(" ", strip=True).split()) if resume_el else ""

        img_el = card.select_one(".mega-menu-article-image img")
        img_src = abs_url(img_el.get("src", "")) if img_el else ""

        desc = f"<p><strong>{category}</strong> by {author}</p>"
        if subtitle:
            desc += f"<p><em>{subtitle}</em></p>"
        if resume:
            desc += f"<p>{resume}</p>"
        if img_src:
            desc += f"<p><img src='{img_src}'/></p>"

        items.append({
            "title": f"{title} — {author}" if author != "The Sun Magazine" else title,
            "link": link,
            "category": category,
            "author": author,
            "description": desc,
        })

    # 3. "In This Issue" list
    for res in soup.select(".iti-resume-container .resume"):
        title_el = res.select_one(".title a.link-title")
        if not title_el:
            continue
        link = abs_url(title_el.get("href", ""))
        if not link or link in seen:
            continue
        seen.add(link)

        title = " ".join(title_el.get_text(strip=True).split())
        cat_el = res.select_one(".category a")
        category = cat_el.get_text(strip=True) if cat_el else "Archive"

        author_el = res.select_one(".author a")
        author = author_el.get_text(strip=True).removeprefix("By ").strip() if author_el else "The Sun Magazine"

        items.append({
            "title": f"{title} — {author}" if author != "The Sun Magazine" else title,
            "link": link,
            "category": category,
            "author": author,
            "description": f"<p><strong>{category}</strong> by {author}</p>",
        })

    return items

def build_rss():
    articles = get_articles()

    fg = FeedGenerator()
    fg.id(ARCHIVES_URL)
    fg.title("The Sun Magazine — Articles")
    fg.link(href=ARCHIVES_URL, rel="alternate")
    fg.description("Featured selections and current issue pieces from The Sun Magazine.")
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

    fg.rss_file("sun.xml", pretty=True)
    print(f"Generated sun.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
