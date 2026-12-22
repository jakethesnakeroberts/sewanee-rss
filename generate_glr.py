import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime, timezone

BASE_URL = "https://thegoodlifereview.com"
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

        content = soup.select_one(".entry-content") or soup.select_one("article")
        if content:
            for p in content.select("p"):
                text = " ".join(p.get_text(" ", strip=True).split())
                if len(text) >= 40:
                    return text[:350] + ("…" if len(text) > 350 else "")
        return ""
    except Exception as e:
        print(f"Snippet warning for {url}: {e}")
        return ""

def get_articles():
    r = requests.get(BASE_URL, headers=HEADERS, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    items = []
    seen = set()

    # 1. Current Issue TOC (the column with the h6 genre headings)
    issue_label = "Current Issue"
    issue_heading = soup.select_one("h3.wp-block-heading")
    if issue_heading:
        issue_label = " ".join(issue_heading.get_text(" ", strip=True).split())

    cover_img = ""
    cover_el = soup.select_one(".entry-content .wp-block-image figure img")
    if cover_el and cover_el.get("src"):
        cover_img = cover_el["src"]

    toc_col = None
    for col in soup.select(".entry-content .wp-block-column"):
        if col.select_one("h6.wp-block-heading"):
            toc_col = col
            break

    if toc_col:
        current_cat = "Current Issue"
        for el in toc_col.find_all(["h6", "p"], recursive=False):
            if el.name == "h6":
                cat_text = " ".join(el.get_text(" ", strip=True).split())
                cat_text = cat_text.replace("FEATURING", "").lstrip("& ").strip()
                if cat_text:
                    current_cat = cat_text
                continue

            # Split each <p> by <br> or look for each <a> inside the paragraph
            for a in el.select("a[href]"):
                link = a.get("href", "").strip()
                if not link or link in seen or "/issue-" not in link:
                    continue
                seen.add(link)

                title = " ".join(a.get_text(" ", strip=True).split())

                # Grab the <strong> author name immediately following the link
                author = "The Good Life Review"
                next_strong = a.find_next("strong")
                if next_strong and el in next_strong.parents:
                    author = " ".join(next_strong.get_text(" ", strip=True).split())

                snippet = fetch_snippet(link)
                desc = f"<p><strong>{current_cat}</strong> from {issue_label} by {author}</p>"
                if snippet:
                    desc += f"<p>{snippet}</p>"
                if cover_img:
                    desc += f"<p><img src='{cover_img}'/></p>"

                items.append({
                    "title": f"{title} — {author}" if author != "The Good Life Review" else title,
                    "link": link,
                    "category": current_cat,
                    "author": author,
                    "description": desc,
                })

    # 2. Newspack Homepage Article blocks (Micro Monday, Spotlight, Interviews)
    for art in soup.select(".wp-block-newspack-blocks-homepage-articles article"):
        title_el = art.select_one(".entry-title a")
        if not title_el:
            continue
        link = title_el.get("href", "").strip()
        if not link or link in seen:
            continue
        seen.add(link)

        title = " ".join(title_el.get_text(" ", strip=True).split())

        excerpt_el = art.select_one(".entry-wrapper p")
        excerpt = " ".join(excerpt_el.get_text(" ", strip=True).split()) if excerpt_el else ""

        author_el = art.select_one(".byline .author a")
        author = author_el.get_text(strip=True) if author_el else "The Good Life Review"

        img_el = art.select_one(".post-thumbnail img")
        img_src = img_el.get("src", "") if img_el else ""

        category = "Feature"
        classes = " ".join(art.get("class", []))
        if "micro-monday" in classes:
            category = "Micro Monday"
        elif "interview" in classes:
            category = "Interviews"

        desc = f"<p><strong>{category}</strong></p>"
        if excerpt:
            desc += f"<p>{excerpt}</p>"
        if img_src:
            desc += f"<p><img src='{img_src}'/></p>"

        items.append({
            "title": title,
            "link": link,
            "category": category,
            "author": author,
            "description": desc,
        })

    return issue_label, items

def build_rss():
    issue_label, articles = get_articles()

    fg = FeedGenerator()
    fg.id(BASE_URL)
    fg.title(f"The Good Life Review — {issue_label}")
    fg.link(href=BASE_URL, rel="alternate")
    fg.description("Current issue, Micro Monday, and interviews from The Good Life Review.")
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

    fg.rss_file("glr.xml", pretty=True)
    print(f"Generated glr.xml with {len(articles)} articles.")

if __name__ == "__main__":
    build_rss()
