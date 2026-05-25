import os
import re
import sys
import html
import mimetypes
from datetime import datetime
from urllib.parse import urljoin, urlparse

import pandas as pd
import praw
import requests
from bs4 import BeautifulSoup

#reddit = praw.Reddit(client_id='YkNejychoqewFA', client_secret='Hwe_T73wbpR5Mfn0PTka6GXyMt85TA', user_agent='andrew_script_app')


BASE_URL = "https://www.reddit.com"
DEFAULT_ERROR_CSV = "scrape_errors.csv"
DEFAULT_IMAGES_CSV = "comment_images.csv"
DEFAULT_IMAGES_DIR = "comment_images"

IMAGE_HOST_HINTS = {
    "i.redd.it",
    "preview.redd.it",
    "external-preview.redd.it",
    "redditmedia.com",
    "i.imgur.com",
    "imgur.com"
}


def build_reddit_client():
    return praw.Reddit(
        client_id="###",
        client_secret="###",
        user_agent="###",
    )

def safe_author(author):
    return str(author) if author else "[deleted]"

def parse_parent(parent_id):
    if not parent_id:
        return "", "", ""
    if parent_id.startswith("t1_"):
        return parent_id, "comment", parent_id[3:]
    if parent_id.startswith("t3_"):
        return parent_id, "post", ""
    return parent_id, "", ""


def read_tab_csv(path):
    return pd.read_csv(
        path,
        sep="\t",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def read_flexible_csv(path):
    return pd.read_csv(
        path,
        sep=None,
        engine="python",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def write_tab_csv(df, path):
    df.to_csv(path, sep="\t", index=False, encoding="utf-8-sig")


def ensure_tab_csv(path, columns):
    if not os.path.exists(path):
        write_tab_csv(pd.DataFrame(columns=columns), path)


def load_existing_df(path):
    if os.path.exists(path):
        return read_tab_csv(path)
    return pd.DataFrame()


def load_existing_output(path):
    df = load_existing_df(path)
    existing_ids = set(df["comment_id"].astype(str).dropna()) if not df.empty and "comment_id" in df.columns else set()
    return df, existing_ids


def append_and_save(existing_df, new_rows, output_path, dedup_subset=None):
    if not new_rows:
        return existing_df

    new_df = pd.DataFrame(new_rows)

    if existing_df.empty:
        combined = new_df
    else:
        combined = pd.concat([existing_df, new_df], ignore_index=True)

    if dedup_subset:
        combined = combined.drop_duplicates(subset=dedup_subset)

    write_tab_csv(combined, output_path)
    return combined


def save_errors(errors, error_path=DEFAULT_ERROR_CSV):
    if errors:
        write_tab_csv(pd.DataFrame(errors), error_path)
    elif not os.path.exists(error_path):
        write_tab_csv(
            pd.DataFrame(columns=["row_index", "url", "subreddit_title_csv", "error", "timestamp"]),
            error_path,
        )


def normalize_post_url(href):
    if not href:
        return None

    href = href.strip()

    if href.startswith("/"):
        href = urljoin(BASE_URL, href)

    if "/comments/" not in href:
        return None

    return href.split("?")[0].rstrip("/")


def extract_subreddit_from_url(url):
    m = re.search(r"reddit\.com/r/([^/]+)/comments/", url, re.IGNORECASE)
    return m.group(1) if m else ""


def clean_url_candidate(url):
    if not url:
        return ""
    url = html.unescape(url).strip()
    url = url.rstrip(')"\'.,;!?]>')
    return url


def candidate_urls_from_text(text):
    if not text:
        return []
    urls = re.findall(r'https?://[^\s<>\]]+', text, flags=re.IGNORECASE)
    return [clean_url_candidate(u) for u in urls if clean_url_candidate(u)]


def looks_like_possible_image_url(url):
    if not url:
        return False

    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()

    if re.search(r"\.(png|jpe?g|gif|webp|bmp)$", path):
        return True

    if any(hint in host for hint in IMAGE_HOST_HINTS):
        return True

    return False


def extract_image_urls_from_comment(comment):
    found = []

    for url in candidate_urls_from_text(comment.body or ""):
        if looks_like_possible_image_url(url):
            found.append(url)

    body_html = getattr(comment, "body_html", "") or ""
    if body_html:
        decoded_html = html.unescape(body_html)
        soup = BeautifulSoup(decoded_html, "html.parser")

        for tag in soup.find_all(["a", "img"]):
            for attr in ("href", "src"):
                val = clean_url_candidate(tag.get(attr))
                if val and looks_like_possible_image_url(val):
                    found.append(val)

    unique = []
    seen = set()

    for url in found:
        if url not in seen:
            seen.add(url)
            unique.append(url)

    return unique


def infer_extension(url, content_type):
    content_type = (content_type or "").split(";")[0].strip().lower()
    ext = mimetypes.guess_extension(content_type) if content_type else None

    if ext == ".jpe":
        ext = ".jpg"

    if ext:
        return ext

    path = urlparse(url).path
    m = re.search(r"\.(png|jpe?g|gif|webp|bmp)$", path, flags=re.IGNORECASE)

    if m:
        ext = "." + m.group(1).lower()
        if ext == ".jpeg":
            ext = ".jpg"
        return ext

    return ".img"


def download_images_for_comment(comment, image_dir, session):
    os.makedirs(image_dir, exist_ok=True)

    image_urls = extract_image_urls_from_comment(comment)
    image_rows = []
    image_ids = []

    for idx, url in enumerate(image_urls, start=1):
        image_id = f"img_{comment.id}_{idx:02d}"

        try:
            response = session.get(url, stream=True, timeout=30, allow_redirects=True)
            response.raise_for_status()

            content_type = response.headers.get("Content-Type", "")
            if not content_type.lower().startswith("image/"):
                response.close()
                continue

            final_url = response.url or url
            ext = infer_extension(final_url, content_type)
            filename = f"{image_id}{ext}"
            filepath = os.path.join(image_dir, filename)

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            response.close()

            image_rows.append({
                "image_id": image_id,
                "comment_id": str(comment.id),
                "comment_permalink": f"{BASE_URL}{comment.permalink}",
                "source_url": url,
                "downloaded_url": final_url,
                "file_path": filepath,
                "content_type": content_type,
            })
            image_ids.append(image_id)

        except Exception:
            continue

    return image_rows, image_ids


def extract_votes_and_comments(container_text):
    votes = ""
    comments_count = ""

    m_votes = re.search(r"(\d+(?:\.\d+)?[KkMm]?)\s+votes", container_text)
    m_comments = re.search(r"(\d+(?:\.\d+)?[KkMm]?)\s+comments", container_text)

    if m_votes:
        votes = m_votes.group(1)

    if m_comments:
        comments_count = m_comments.group(1)

    return votes, comments_count


def extract_records_from_html(html_path, search_url="", canale="", word="", seen_globally=None):
    if seen_globally is None:
        seen_globally = set()

    print(f"[LIST] Apro HTML: {html_path}")

    with open(html_path, "r", encoding="utf-8") as f:
        raw_html = f.read()

    soup = BeautifulSoup(raw_html, "html.parser")
    title_anchors = soup.find_all("a", attrs={"data-testid": "post-title"})

    print(f"[LIST] Trovati {len(title_anchors)} post-title in {html_path}")

    records = []
    seen_local = set()

    for idx, a in enumerate(title_anchors, start=1):
        post_url = normalize_post_url(a.get("href"))
        post_title = a.get_text(" ", strip=True)

        if not post_url:
            print(f"[LIST][SKIP] {html_path} #{idx}: url non valido")
            continue

        if post_url in seen_local:
            print(f"[LIST][SKIP] {html_path} #{idx}: duplicato nello stesso file")
            continue

        if post_url in seen_globally:
            print(f"[LIST][SKIP] {html_path} #{idx}: già presente nell'output -> {post_url}")
            seen_local.add(post_url)
            continue

        subreddit_title = ""
        container = None

        cur = a
        for _ in range(1, 10):
            cur = cur.parent
            if cur is None:
                break

            container_text = cur.get_text(" ", strip=True)
            has_counters = (" votes" in container_text) and (" comments" in container_text)

            subreddit_links = []
            for link in cur.find_all("a", href=True, limit=20):
                href = link.get("href", "")
                text = link.get_text(" ", strip=True)

                if text.startswith("r/"):
                    subreddit_links.append((text, href))
                elif re.search(r"reddit\.com/r/[^/]+/?$", href, re.IGNORECASE):
                    subreddit_links.append((text, href))
                elif re.search(r"^/r/[^/]+/?$", href, re.IGNORECASE):
                    subreddit_links.append((text, href))

            if has_counters and subreddit_links:
                text, href = subreddit_links[0]
                subreddit_title = text.replace("r/", "").strip() if text else ""
                if not subreddit_title:
                    m = re.search(r"(?:reddit\.com)?/r/([^/]+)/?$", href, re.IGNORECASE)
                    subreddit_title = m.group(1) if m else ""
                container = cur
                break

        if not subreddit_title:
            subreddit_title = extract_subreddit_from_url(post_url)

        if container is None:
            cur = a
            for _ in range(1, 10):
                cur = cur.parent
                if cur is None:
                    break
                txt = cur.get_text(" ", strip=True)
                if (" votes" in txt) and (" comments" in txt):
                    container = cur
                    break

        container_text = container.get_text(" ", strip=True) if container else ""
        votes, comments_count = extract_votes_and_comments(container_text)

        records.append({
            "source_html": os.path.basename(html_path),
            "canale": canale.strip(),
            "word": word.strip(),
            "search_url": search_url.strip(),
            "subreddit_title": subreddit_title,
            "post_title": post_title,  # <-- aggiunto
            "url": post_url,
            "votes": votes,
            "comments_count": comments_count,
        })

        seen_local.add(post_url)
        seen_globally.add(post_url)

        print(f"[LIST][OK] {html_path} #{idx}")
        print(f"  canale: {canale} | word: {word}")
        print(f"  subreddit: {subreddit_title}")
        print(f"  title: {post_title}")
        print(f"  url: {post_url}")
        print(f"  votes: {votes} | comments: {comments_count}")

    return records


def parse_htmls_from_csv(input_csv, output_csv):
    print(f"[LIST] Apro CSV input: {input_csv}")

    df_input = read_flexible_csv(input_csv)
    df_input.columns = [c.strip().lower() for c in df_input.columns]

    if "html_path" not in df_input.columns:
        raise ValueError(
            f"Il CSV di input deve contenere la colonna 'html_path'.\n"
            f"Colonne trovate: {list(df_input.columns)}"
        )

    # carica URL già raccolti dall'output precedente
    existing_df = load_existing_df(output_csv)
    seen_globally = set(existing_df["url"].astype(str).dropna()) if not existing_df.empty and "url" in existing_df.columns else set()

    if seen_globally:
        print(f"[LIST] Trovati {len(seen_globally)} URL già presenti in {output_csv}, verranno saltati")

    all_records = []

    for i, row in df_input.iterrows():
        html_path = str(row.get("html_path", "")).strip()
        search_url = str(row.get("url", "")).strip()
        canale = str(row.get("canale", "")).strip()
        word = str(row.get("word", "")).strip()

        if not html_path:
            print(f"[LIST][SKIP] Riga {i + 1}: html_path vuoto")
            continue

        if not os.path.exists(html_path):
            print(f"[LIST][SKIP] Riga {i + 1}: file non trovato -> {html_path}")
            continue

        file_records = extract_records_from_html(
            html_path,
            search_url=search_url,
            canale=canale,
            word=word,
            seen_globally=seen_globally,
        )
        all_records.extend(file_records)

    if not all_records:
        print("[LIST] Nessun nuovo record da aggiungere.")
        return

    new_df = pd.DataFrame(
        all_records,
        columns=["source_html", "canale", "word", "search_url", "subreddit_title", "post_title", "url", "votes",
                 "comments_count"]
    )

    if not existing_df.empty:
        combined = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        combined = new_df

    combined = combined.drop_duplicates(subset=["url"]).reset_index(drop=True)

    write_tab_csv(combined, output_csv)
    print(f"[LIST] Salvato file unico: {output_csv}")
    print(f"[LIST] Nuovi record aggiunti: {len(new_df)}")
    print(f"[LIST] Totale record finali: {len(combined)}")


def scrape_comments(input_csv, output_csv, images_csv=DEFAULT_IMAGES_CSV, images_dir=DEFAULT_IMAGES_DIR, error_csv=DEFAULT_ERROR_CSV):
    if not os.path.exists(input_csv):
        raise FileNotFoundError(f"File non trovato: {input_csv}")

    df_links = read_tab_csv(input_csv)

    if "url" not in df_links.columns:
        raise ValueError("Il CSV di input deve contenere almeno la colonna 'url'")

    ensure_tab_csv(
        output_csv,
        [
            "canale", "word", "search_url",
            "subreddit_title", "subreddit_name", "post_title",
            "url", "comment_id",
            "parent_type", "parent_comment_id", "depth",
            "comment_permalink", "author", "content",
            "date", "score", "image_ids", "image_count",
        ]
    )
    ensure_tab_csv(
        images_csv,
        [
            "image_id",
            "comment_id",
            "comment_permalink",
            "source_url",
            "downloaded_url",
            "file_path",
            "content_type",
        ]
    )

    reddit = build_reddit_client()
    session = requests.Session()
    session.headers.update({
        "User-Agent": os.getenv("REDDIT_USER_AGENT", "reddit_comment_scraper")
    })

    output_df, existing_comment_ids = load_existing_output(output_csv)
    images_df = load_existing_df(images_csv)
    errors = []

    for i, row in df_links.iterrows():
        url = str(row.get("url", "")).strip()
        csv_subreddit_title = str(row.get("subreddit_title", "")).strip()
        canale = str(row.get("canale", "")).strip()
        word = str(row.get("word", "")).strip()
        search_url = str(row.get("search_url", "")).strip()
        post_title = str(row.get("post_title", "")).strip()

        if not url:
            continue

        try:
            submission = reddit.submission(url=url)
            submission.comments.replace_more(limit=None)

            subreddit_name = submission.subreddit.display_name
            subreddit_title = csv_subreddit_title if csv_subreddit_title else subreddit_name

            batch_comment_rows = []
            batch_image_rows = []

            print(f"[COMMENTS] Processing {i + 1}/{len(df_links)} -> {url}")

            for comment in submission.comments.list():
                comment_id = str(comment.id)

                if comment_id in existing_comment_ids:
                    continue

                image_rows, image_ids = download_images_for_comment(comment, images_dir, session)

                raw_parent_id = str(getattr(comment, "parent_id", ""))
                _, parent_type, parent_comment_id = parse_parent(raw_parent_id)

                batch_comment_rows.append({
                    "canale": canale,
                    "word": word,
                    "search_url": search_url,
                    "subreddit_title": subreddit_title,
                    "subreddit_name": subreddit_name,
                    "post_title": post_title,
                    "url": url,
                    "comment_id": comment_id,
                    "parent_type": parent_type,  # "post" o "comment"
                    "parent_comment_id": parent_comment_id,  # ID del commento padre se è reply, "" se top-level
                    "depth": str(getattr(comment, "depth", "")),  # livello di annidamento
                    "comment_permalink": f"{BASE_URL}{comment.permalink}",
                    "author": safe_author(comment.author),
                    "content": comment.body,
                    "date": datetime.fromtimestamp(comment.created_utc).strftime("%Y-%m-%d %H:%M:%S"),
                    "score": str(comment.score),
                    "image_ids": "|".join(image_ids),
                    "image_count": str(len(image_ids)),
                })

                batch_image_rows.extend(image_rows)
                existing_comment_ids.add(comment_id)

            output_df = append_and_save(
                output_df,
                batch_comment_rows,
                output_csv,
                dedup_subset=["comment_id"]
            )

            images_df = append_and_save(
                images_df,
                batch_image_rows,
                images_csv,
                dedup_subset=["image_id"]
            )

            print(f"[COMMENTS][OK] aggiunti {len(batch_comment_rows)} commenti")

        except Exception as e:
            errors.append({
                "row_index": str(i),
                "url": url,
                "subreddit_title_csv": csv_subreddit_title,
                "error": str(e),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            save_errors(errors, error_csv)
            print(f"[COMMENTS][ERRORE] {url} -> {e}")

    save_errors(errors, error_csv)
    print(f"[COMMENTS] Completato. Output commenti: {output_csv}")
    print(f"[COMMENTS] Completato. Output immagini: {images_csv}")


def print_usage():
    print(
        "\nUso:\n"
        "\n"
        "1) Estrai lista post da HTML elencati in un CSV:\n"
        "   python reddit_v2.py list html_files.csv subreddit_links.csv\n"
        "\n"
        "   Il CSV di input deve avere le colonne (separatore virgola o tab):\n"
        "     html_path  -> percorso locale del file HTML salvato\n"
        "     URL        -> URL di ricerca Reddit di partenza\n"
        "     CANALE     -> nome del subreddit/canale (es. CivVI, civ, civ6)\n"
        "     WORD       -> parola chiave usata nella ricerca\n"
        "\n"
        "2) Scarica commenti + immagini:\n"
        "   python reddit_v2.py comments subreddit_links.csv all_subreddits_comments.csv\n"
        "\n"
        "3) Specificando anche manifest immagini e cartella:\n"
        "   python reddit_v2.py comments subreddit_links.csv all_subreddits_comments.csv comment_images.csv comment_images_dir\n"
    )


def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    mode = sys.argv[1].lower()

    if mode == "list":
        if len(sys.argv) < 4:
            print_usage()
            sys.exit(1)

        input_csv = sys.argv[2]
        output_csv = sys.argv[3]
        parse_htmls_from_csv(input_csv, output_csv)

    elif mode == "comments":
        if len(sys.argv) < 4:
            print_usage()
            sys.exit(1)

        input_csv = sys.argv[2]
        output_csv = sys.argv[3]
        images_csv = sys.argv[4] if len(sys.argv) >= 5 else DEFAULT_IMAGES_CSV
        images_dir = sys.argv[5] if len(sys.argv) >= 6 else DEFAULT_IMAGES_DIR

        scrape_comments(
            input_csv=input_csv,
            output_csv=output_csv,
            images_csv=images_csv,
            images_dir=images_dir,
        )

    else:
        print(f"Modalità non riconosciuta: {mode}")
        print_usage()
        sys.exit(1)


if __name__ == "__main__":
    main()