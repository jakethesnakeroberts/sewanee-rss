import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://democracyjournal.org"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def abs_url(href):
    if not href:
        return ""
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return BASE_URL + href
    return href

def get_articles():
    r = requests.get(BASE_URL, headers=HEADERS, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    items = []
    seen = set()

    # Both the top Features grid and the Latest grid use <section> with <header> inside
    selectors = "section.features section header, section.latest main section header"
    for header in soup.select(selectors):
        title_el = header.select_one("h1 a")
        if not title_el:
            continue

        link = abs_url(title_el.get("href", "").strip())
        if not link or link in seen:
            continue
        seen.add(link)

        title = " ".join(title_el.get_text(" ", strip=True).split())

        cat_el = header.select_one("h3 a")
        category = cat_el.get_text(strip=True) if cat_el else "Democracy"

        sub_el = header.select_one("h2")
        subtitle = " ".join(sub_el.get_text(" ", strip=True).split()) if sub_el else ""

        author_links = header.select("address a")
        if author_links:
            authors = ", ".join(a.get_text(strip=True) for a in author_links)
        else:
            addr_el = header.select_one("address")
            authors = addr_el.get_text(" ", strip=True).removeprefix("By ").strip() if addr_el else "Democracy Journal"

        time_el = header.select_one("time")
        issue_meta = " ".join(time_el.get_text(" ", strip=True).split()) if time_el else ""

        # Check for a hero background image on feature-1
        img_html = ""
        fig = header.find_previous_sibling("figure")
        if fig and fig.get("style"):
            style = fig["style"]
            if "url(" in style:
                img_url = style.split("url(")[1].split(")")[0].strip("'\"")
                img_html = f"<p><img src='{img_url}'/></p>"

        desc = f"<p><strong>{category}</strong>"
        if issue_meta:
            desc += f" · {issue_meta}"
        desc += f"</p>"
        if subtitle:
            desc += f"<p>{subtitle}</p>"
        desc += f"<p>By {authors}</p>"
        desc += img_html

        items.append({
            "title": f"{title} — {authors}",
            "link": link,
            "category": category,
            "author": authors,
            "description": desc,
        })

    return items

def build_rss():
    articles = get_articles()

    fg = FeedGenerator()
    fg.id(BASE_URL)
    fg.title("Democracy: A Journal of Ideas")
    fg.link(href=BASE_URL, rel="alternate")
    fg.description("Features, book reviews, and symposia from Democracy: A Journal of Ideas.")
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

    fg.rss_file("democracy.xml", pretty=True)
    print(f"Generated democracy.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
