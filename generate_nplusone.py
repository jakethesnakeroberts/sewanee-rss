import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://www.nplusonemag.com"
MAG_URL = f"{BASE_URL}/magazine/"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_snippet(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        og_desc = soup.select_one('meta[property="og:description"]')
        if og_desc and og_desc.get("content", "").strip():
            return og_desc["content"].strip()

        meta_desc = soup.select_one('meta[name="description"]')
        if meta_desc and meta_desc.get("content", "").strip():
            return meta_desc["content"].strip()

        return ""
    except Exception as e:
        print(f"Snippet warning for {url}: {e}")
        return ""

def get_current_issue():
    r = requests.get(MAG_URL, headers=HEADERS, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    issue = soup.select_one("section.main.magazine-home section.issue")
    if not issue:
        raise ValueError("Could not find current section.issue on page")

    num_el = issue.select_one(".issue-number")
    issue_num = num_el.get_text(strip=True) if num_el else "Current Issue"

    title_el = issue.select_one(".issue-title a")
    issue_title = title_el.get_text(strip=True) if title_el else ""
    issue_link = title_el.get("href", MAG_URL) if title_el else MAG_URL

    pub_el = issue.select_one(".issue-pubdate")
    issue_pub = pub_el.get_text(strip=True) if pub_el else ""

    img_el = issue.select_one("figure.issue.thumb img")
    cover_img = img_el.get("src", "") if img_el else ""

    issue_label = f"{issue_num}: {issue_title}" if issue_title else issue_num
    if issue_pub:
        issue_label += f" ({issue_pub})"

    articles = []
    seen = set()

    toc = issue.select_one("section.article-toc")
    if toc:
        current_cat = "Magazine"
        for child in toc.children:
            if not getattr(child, "name", None):
                continue
            if child.name == "h2" and "post-category" in (child.get("class") or []):
                current_cat = " ".join(child.get_text(" ", strip=True).split())
                continue
            if child.name == "article":
                a = child.select_one("a.article-link")
                if not a:
                    continue
                link = a.get("href", "").strip()
                if not link or link in seen:
                    continue
                seen.add(link)

                t_el = child.select_one("h3.post-title")
                title = " ".join(t_el.get_text(" ", strip=True).split()) if t_el else a.get("title", "").strip()

                auth_el = child.select_one("p.post-author")
                author = " ".join(auth_el.get_text(" ", strip=True).split()) if auth_el else "n+1"

                snippet = fetch_snippet(link)
                desc = f"<p><strong>{current_cat}</strong> — {issue_label} · By {author}</p>"
                if snippet:
                    desc += f"<p>{snippet}</p>"
                if cover_img:
                    desc += f"<p><img src='{cover_img}'/></p>"

                articles.append({
                    "title": f"{title} — {author}" if author != "n+1" else title,
                    "link": link,
                    "category": current_cat,
                    "author": author,
                    "description": desc,
                })

    return issue_label, issue_link, articles

def build_rss():
    issue_label, issue_link, articles = get_current_issue()

    fg = FeedGenerator()
    fg.id(MAG_URL)
    fg.title(f"n+1 — {issue_label}")
    fg.link(href=issue_link, rel="alternate")
    fg.description("Current print issue articles from n+1 magazine.")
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

    fg.rss_file("nplusone.xml", pretty=True)
    print(f"Generated nplusone.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
