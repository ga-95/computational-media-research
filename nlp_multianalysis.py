#!/usr/bin/env python3
import os
import re
import sys
import math
import ast
import warnings
from pathlib import Path
from sklearn.metrics import silhouette_score
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import nltk

# ---------------------------------------------------------------------------
# PATHS & CONSTANTS
# ---------------------------------------------------------------------------
SOURCE_INPUT_CANDIDATES = ["all_subreddits_comments.csv"]
OUTPUT_DIR  = Path("analysis_output")
CACHE_DIR   = Path("output")
LEMMA_CACHE_PATH = CACHE_DIR / "all_subreddits_comments_with_lemmas.csv"
BOT_AUTHORS = {"AutoModerator", "[deleted]", "RemindMeBot", "BotDefense"}

STOPWORDS_EXTRA = {'civ', 'play', 'vi', 'vii', 'iv'
    "im", "ive", "dont", "didnt", "doesnt", "cant", "couldnt", "wouldnt", "youre", "thats", "soo",
    "really", "also", "like", "get", "got", "one", "two", "much", "many", "still", "well",
    "yes", "yeah", "nah", "lol", "lmao", "would", "could", "said", "say", "know", "game", "thing", "things", "make", "way", "even", "going", "want", "need",
}

CONTRACTIONS = {
    "can't": "cannot", "won't": "will not", "don't": "do not",
    "doesn't": "does not", "didn't": "did not", "isn't": "is not",
    "aren't": "are not", "wasn't": "was not", "weren't": "were not",
    "couldn't": "could not", "wouldn't": "would not", "shouldn't": "should not",
    "haven't": "have not", "hasn't": "has not", "hadn't": "had not",
    "i'm": "i am", "i've": "i have", "i'll": "i will", "i'd": "i would",
    "you're": "you are", "you've": "you have", "you'll": "you will",
    "they're": "they are", "we're": "we are", "it's": "it is",
    "that's": "that is", "there's": "there is", "what's": "what is",
    "let's": "let us", "who's": "who is", "he's": "he is", "she's": "she is",
    "n't": " not", "'re": " are", "'ve": " have", "'ll": " will", "'d": " would",
}

# ---------------------------------------------------------------------------
# NLTK RESOURCES
# ---------------------------------------------------------------------------
def ensure_nltk_resources():
    resources = [
        ("corpora/wordnet",    "wordnet"),
        ("corpora/omw-1.4",    "omw-1.4"),
        ("tokenizers/punkt_tab", "punkt_tab"),
        ("tokenizers/punkt",   "punkt"),
        ("taggers/averaged_perceptron_tagger_eng", "averaged_perceptron_tagger_eng"),
        ("corpora/stopwords",  "stopwords"),
    ]
    for lookup, name in resources:
        try:
            nltk.data.find(lookup)
        except LookupError:
            try:
                nltk.download(name, quiet=True)
            except Exception:
                pass

# ---------------------------------------------------------------------------
# TEXT CLEANING  (ported from parent_NLP.py, adapted for English)
# ---------------------------------------------------------------------------
_EMOJI_RE = re.compile(
    "["
    u"\U0001F600-\U0001F64F"
    u"\U0001F300-\U0001F5FF"
    u"\U0001F680-\U0001F6FF"
    u"\U0001F1E0-\U0001F1FF"
    u"\U00002702-\U000027B0"
    u"\U000024C2-\U0001F251"
    "]+",
    flags=re.UNICODE,
)

def remove_emojis(text):
    return _EMOJI_RE.sub(" ", str(text))

# def remove_numbers(text):
#     """Rimuove sequenze numeriche isolate (inclusi numeri telefono-like)."""
#     text = re.sub(r"\b(?:\+?[0-9]{1,4}[-.\s]?)?(?:\(?[0-9]{1,4}\)?[-.\s]?)?[0-9]{1,4}[-.\s]?[0-9]{1,4}[-.\s]?[0-9]{1,9}\b", " ", str(text))
#     text = re.sub(r"\s+", " ", text).strip()
#     return text

def textclean(text):
    """Pulizia profonda del testo: markdown, URL, punteggiatura, spazi doppi."""
    if isinstance(text, float):
        return ""
    text = str(text).lower()
    text = re.sub(r"http\S+|www\.\S+", " ", text)          # rimuovi URL
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)            # grassetto markdown
    text = re.sub(r"\*(.*?)\*",   r"\1", text)               # corsivo markdown
    text = re.sub(r"&amp;|&gt;|&lt;", " ", text)              # entità HTML
    text = re.sub(r"[^\w\s]", " ", text)                      # punteggiatura → spazio
    text = re.sub(r"\d+", " ", text)                           # cifre isolate
    text = re.sub(r"\s+", " ", text).strip()                   # spazi multipli
    if text.isnumeric():
        return ""
    return text

def expand_contractions(text):
    for contraction, expansion in CONTRACTIONS.items():
        text = re.sub(re.escape(contraction), expansion, text, flags=re.IGNORECASE)
    return text

def full_clean(text):
    """Pipeline completa di pulizia: emoji → numeri → markdown/punteggiatura → contrazioni."""
    text = remove_emojis(text)
    #text = remove_numbers(text)
    text = textclean(text)
    text = expand_contractions(text)
    return text

def calculate_words(text):
    """Conta parole alfabetiche nel testo originale (prima della tokenizzazione)."""
    if pd.isna(text):
        return 0
    words = re.sub(r"[^a-zA-Z]+", " ", str(text))
    return len(words.split())

# ---------------------------------------------------------------------------
# STOPWORDS & STEMMER
# ---------------------------------------------------------------------------
def build_stopset(stemmer):
    """
    Costruisce lo stopset con le stesse parole stemmizzate,
    come in parent_NLP.py: stopset = {stemmer.stem(w) for w in stopset_full}
    """
    sw = set()
    try:
        from nltk.corpus import stopwords as nltk_sw
        sw |= set(nltk_sw.words("english"))
    except Exception:
        pass
    try:
        from sklearn.feature_extraction import text as sktext
        sw |= set(sktext.ENGLISH_STOP_WORDS)
    except Exception:
        pass
    sw |= STOPWORDS_EXTRA
    # stemma anche le stopwords, come in parent_NLP.py
    return set(stemmer.stem(w) for w in sw)

# ---------------------------------------------------------------------------
# TOKENIZZAZIONE + STEMMING  (logica parent_NLP.py, inglese)
# ---------------------------------------------------------------------------
def tokenize_and_stem_series(series):
    """
    Pipeline completa per una pd.Series di testi:
      full_clean → word_tokenize → filtro stopset → SnowballStemmer('english')
    Restituisce una lista di liste di token stemmati.
    """
    ensure_nltk_resources()
    from nltk.tokenize import word_tokenize
    from nltk.stem import SnowballStemmer

    stemmer  = SnowballStemmer("english", ignore_stopwords=False)
    stopset  = build_stopset(stemmer)
    texts    = series.fillna("").astype(str).tolist()
    result   = []

    for raw in texts:
        cleaned = full_clean(raw)
        tokens  = word_tokenize(cleaned)
        kept    = []
        for tok in tokens:
            t = tok.lower()
            if len(re.sub(r"[^a-z]", "", t)) < 2:   # scarta token troppo corti
                continue
            stem = stemmer.stem(t)
            stem = re.sub(r"[^a-z0-9]", "", stem)   # rimuovi caratteri non alfanumerici
            if len(stem) < 2:
                continue
            if stem in stopset:
                continue
            kept.append(stem)
        result.append(kept)

    return result

# ---------------------------------------------------------------------------
# UTILITY
# ---------------------------------------------------------------------------
def get_source_path():
    for p in SOURCE_INPUT_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Nessun file input trovato tra: " + ", ".join(SOURCE_INPUT_CANDIDATES))

def ensure_dir(name):
    p = OUTPUT_DIR / name
    p.mkdir(parents=True, exist_ok=True)
    return p

def parse_token_list(value):
    if isinstance(value, list):
        return [str(x) for x in value if str(x).strip()]
    if value is None:
        return []
    value = str(value).strip()
    if not value:
        return []
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            return [str(x) for x in parsed if str(x).strip()]
    except Exception:
        pass
    return [tok for tok in value.split() if tok.strip()]

def save_csv(df, outdir, name):
    path = outdir / name
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"[saved] {path}")

# ---------------------------------------------------------------------------
# PREPROCESS & CACHE
# ---------------------------------------------------------------------------
def export_lemmatized_dataset(force=False):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if LEMMA_CACHE_PATH.exists() and not force:
        print(f"[cache] uso dataset già esportato: {LEMMA_CACHE_PATH}")
        return LEMMA_CACHE_PATH

    path = get_source_path()
    df = pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    for c in ["content", "post_title"]:
        if c not in df.columns:
            df[c] = ""

    print("[preprocess] pulizia e stemming di content...")
    df["content_lemma"]    = tokenize_and_stem_series(df["content"])
    print("[preprocess] pulizia e stemming di post_title...")
    df["post_title_lemma"] = tokenize_and_stem_series(df["post_title"])

    # colonne derivate persistite nel cache
    df["content_clean"]      = df["content_lemma"].apply(lambda x: " ".join(parse_token_list(x)))
    df["post_title_clean"]   = df["post_title_lemma"].apply(lambda x: " ".join(parse_token_list(x)))
    df["content_len"]        = df["content"].astype(str).apply(calculate_words)   # parole originali
    df["content_n_words"]    = df["content_lemma"].apply(lambda x: len(parse_token_list(x)))
    df["post_title_n_words"] = df["post_title_lemma"].apply(lambda x: len(parse_token_list(x)))

    df.to_csv(LEMMA_CACHE_PATH, sep="\t", index=False, encoding="utf-8-sig")
    print(f"[saved] {LEMMA_CACHE_PATH}")
    return LEMMA_CACHE_PATH

def load_data(use_cache=True):
    if use_cache and LEMMA_CACHE_PATH.exists():
        path = LEMMA_CACHE_PATH
    elif use_cache:
        path = export_lemmatized_dataset(force=False)
    else:
        path = get_source_path()

    df = pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]

    needed = [
        "canale", "word", "post_title", "url", "comment_id", "parent_type",
        "parent_comment_id", "depth", "comment_permalink", "author", "content", "date", "score",
    ]
    for c in needed:
        if c not in df.columns:
            df[c] = ""

    # ricalcola colonne mancanti (protezione per cache vecchi)
    if "content_lemma" not in df.columns or "post_title_lemma" not in df.columns:
        df["content_lemma"]    = tokenize_and_stem_series(df["content"])
        df["post_title_lemma"] = tokenize_and_stem_series(df["post_title"])
    if "content_clean" not in df.columns:
        df["content_clean"]    = df["content_lemma"].apply(lambda x: " ".join(parse_token_list(x)))
    if "post_title_clean" not in df.columns:
        df["post_title_clean"] = df["post_title_lemma"].apply(lambda x: " ".join(parse_token_list(x)))
    if "content_len" not in df.columns:
        df["content_len"]      = df["content"].astype(str).apply(calculate_words)
    if "content_n_words" not in df.columns:
        df["content_n_words"]  = df["content_lemma"].apply(lambda x: len(parse_token_list(x)))
    if "post_title_n_words" not in df.columns:
        df["post_title_n_words"] = df["post_title_lemma"].apply(lambda x: len(parse_token_list(x)))

    df = df[~df["author"].isin(BOT_AUTHORS)].copy()
    df = df[df["content"].astype(str).str.strip() != ""].copy()
    df["score"]            = pd.to_numeric(df["score"],            errors="coerce").fillna(0)
    df["depth"]            = pd.to_numeric(df["depth"],            errors="coerce").fillna(0).astype(int)
    df["date"]             = pd.to_datetime(df["date"],            errors="coerce", utc=True)
    df["content_len"]      = pd.to_numeric(df["content_len"],      errors="coerce").fillna(0).astype(int)
    df["content_n_words"]  = pd.to_numeric(df["content_n_words"],  errors="coerce").fillna(0).astype(int)
    return df

# ---------------------------------------------------------------------------
# WORD CLOUD
# ---------------------------------------------------------------------------
def save_wordcloud(freq_dict, outpath, title="Wordcloud"):
    try:
        from wordcloud import WordCloud
    except ImportError:
        raise SystemExit("Installa wordcloud: pip install wordcloud")
    if not freq_dict:
        return
    wc = WordCloud(
        width=1600, height=900, background_color="white",
        colormap="viridis", max_words=200, collocations=False,
    ).generate_from_frequencies(freq_dict)
    plt.figure(figsize=(16, 9))
    plt.imshow(wc, interpolation="bilinear")
    plt.axis("off")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(outpath, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"[saved] {outpath}")

def build_ngram_freq(texts, stopwords, ngram_range=(1, 1), min_df=2):
    from sklearn.feature_extraction.text import CountVectorizer
    vec = CountVectorizer(stop_words=list(stopwords), ngram_range=ngram_range, min_df=min_df)
    X = vec.fit_transform(texts)
    freqs = np.asarray(X.sum(axis=0)).ravel()
    terms = vec.get_feature_names_out()
    return dict(zip(terms, freqs))

def get_stopwords():
    try:
        from sklearn.feature_extraction import text
        sw = set(text.ENGLISH_STOP_WORDS)
    except Exception:
        sw = set()
    return sw | STOPWORDS_EXTRA

# ---------------------------------------------------------------------------
# ANALISI: TFIDF
# ---------------------------------------------------------------------------
def run_tfidf(df):
    outdir    = ensure_dir("tfidf")
    stopwords = get_stopwords()
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
    except ImportError:
        raise SystemExit("Installa scikit-learn: pip install scikit-learn")

    def top_ngrams(texts, ngram_range=(1, 1), top_n=50, scope_name="corpus"):
        freq_dict = build_ngram_freq(texts, stopwords, ngram_range=ngram_range, min_df=2)
        total_freq = sum(freq_dict.values())

        items = sorted(freq_dict.items(), key=lambda x: x[1], reverse=True)[:top_n]

        return pd.DataFrame({
            "scope": scope_name,
            "ngram": [k for k, _ in items],
            "freq": [int(v) for _, v in items],
            "freq_rel": [round(v / total_freq, 6) if total_freq > 0 else 0 for _, v in items],
            "n": [ngram_range[1]] * len(items)
        })

    all_texts = df["content_clean"].tolist()
    save_csv(top_ngrams(all_texts, (1,1), 100, "corpus"), outdir, "corpus_top_words.csv")
    save_csv(top_ngrams(all_texts, (2,2), 100, "corpus"), outdir, "corpus_top_bigrams.csv")
    save_csv(top_ngrams(all_texts, (3,3), 100, "corpus"), outdir, "corpus_top_trigrams.csv")
    for ngr, label in [((1,1),"words"),((2,2),"bigrams"),((3,3),"trigrams")]:
        save_wordcloud(build_ngram_freq(all_texts, stopwords, ngr, 2),
                       outdir / f"wordcloud_corpus_{label}.png", f"Corpus wordcloud: {label}")

    by_channel = []
    for canale, g in df.groupby("canale"):
        texts = g["content_clean"].tolist()
        for ngr in [(1,1),(2,2),(3,3)]:
            try:
                by_channel.append(top_ngrams(texts, ngr, 100, canale))
            except ValueError:
                pass
        for ngr, label in [((1,1),"words"),((2,2),"bigrams"),((3,3),"trigrams")]:
            try:
                save_wordcloud(build_ngram_freq(texts, stopwords, ngr, 2),
                               outdir / f"wordcloud_{canale}_{label}.png", f"{canale} wordcloud: {label}")
            except Exception as e:
                print(f"[skip] wordcloud {label} {canale}: {e}")
    if by_channel:
        save_csv(pd.concat(by_channel, ignore_index=True), outdir, "channel_top_ngrams.csv")

    docs_channel = (df.groupby("canale")["content_clean"]
                    .apply(lambda x: " ".join(x)).reset_index()
                    .rename(columns={"canale":"group","content_clean":"text"}))
    docs_chan_word = df.groupby(["canale","word"])["content_clean"].apply(lambda x: " ".join(x)).reset_index()
    docs_chan_word["group"] = docs_chan_word["canale"] + "__" + docs_chan_word["word"]
    docs_chan_word = docs_chan_word[["group","content_clean"]].rename(columns={"content_clean":"text"})

    def tfidf_top_terms(docs_df, name, top_n=30):
        if len(docs_df) < 2:
            return None
        vec = TfidfVectorizer(stop_words=list(stopwords), ngram_range=(1,3), min_df=2, max_features=15000)
        X = vec.fit_transform(docs_df["text"])
        terms = vec.get_feature_names_out()
        rows = []
        for i, grp in enumerate(docs_df["group"]):
            arr = X[i].toarray().ravel()
            idx = arr.argsort()[::-1][:top_n]
            for rank, j in enumerate(idx, 1):
                if arr[j] <= 0:
                    continue
                rows.append({"group": grp, "rank": rank, "term": terms[j], "tfidf": round(float(arr[j]), 6)})
        result = pd.DataFrame(rows)
        save_csv(result, outdir, name)
        return result

    tfidf_top_terms(docs_channel,  "tfidf_by_channel.csv")
    tfidf_top_terms(docs_chan_word, "tfidf_by_channel_word.csv")
    print("TF-IDF e frequenze n-gram completati.")

# ---------------------------------------------------------------------------
# ANALISI: BERT
# ---------------------------------------------------------------------------
def run_bert(df):
    outdir = ensure_dir("bert")
    try:
        from bertopic import BERTopic
        from sentence_transformers import SentenceTransformer
        from sklearn.feature_extraction.text import CountVectorizer
        from umap import UMAP
        from hdbscan import HDBSCAN
        from nltk.stem import SnowballStemmer
        from nltk.corpus import stopwords as nltk_stopwords
        from sklearn.feature_extraction import text as sktext

    except ImportError:
        raise SystemExit("Installa: pip install bertopic sentence-transformers umap-learn hdbscan")

    work = df[df["content_n_words"] >= 5].copy().reset_index(drop=True)
    if len(work) < 50:
        raise SystemExit("Troppi pochi documenti per BERTopic.")

    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    from sklearn.metrics import silhouette_score

    def compute_topic_quality_metrics(topic_model, docs_df, docs, topics, embeddings, label, top_k_words=10):
        topic_info = topic_model.get_topic_info().copy()

        valid_topics = [t for t in topic_info["Topic"].tolist() if t != -1]
        topic_sizes = topic_info.loc[topic_info["Topic"] != -1, "Count"].tolist()

        n_docs = len(docs)
        n_outliers = int(sum(1 for t in topics if t == -1))
        outlier_rate = (n_outliers / n_docs) if n_docs else np.nan

        n_topics = len(valid_topics)
        avg_topic_size = float(np.mean(topic_sizes)) if topic_sizes else np.nan
        median_topic_size = float(np.median(topic_sizes)) if topic_sizes else np.nan

        non_outlier_idx = [i for i, t in enumerate(topics) if t != -1]
        non_outlier_topics = [topics[i] for i in non_outlier_idx]

        if len(set(non_outlier_topics)) >= 2 and len(non_outlier_idx) >= 3:
            try:
                sil = float(silhouette_score(embeddings[non_outlier_idx], non_outlier_topics, metric="cosine"))
            except Exception:
                sil = np.nan
        else:
            sil = np.nan

        topic_word_lists = []
        flat_words = []
        for tid in valid_topics:
            words = topic_model.get_topic(tid) or []
            top_words = [w for w, _ in words[:top_k_words]]
            topic_word_lists.append(top_words)
            flat_words.extend(top_words)

        if flat_words:
            topic_diversity = len(set(flat_words)) / len(flat_words)
        else:
            topic_diversity = np.nan

        coherence_cv = np.nan
        coherence_umass = np.nan
        try:
            from gensim.corpora import Dictionary
            from gensim.models.coherencemodel import CoherenceModel

            tokenized_docs = [str(x).split() for x in docs_df["content_clean"].fillna("").tolist()]
            tokenized_docs = [doc for doc in tokenized_docs if len(doc) > 0]

            if tokenized_docs and topic_word_lists:
                dictionary = Dictionary(tokenized_docs)
                corpus = [dictionary.doc2bow(text) for text in tokenized_docs]

                coherence_cv = CoherenceModel(
                    topics=topic_word_lists,
                    texts=tokenized_docs,
                    dictionary=dictionary,
                    coherence="c_v"
                ).get_coherence()

                coherence_umass = CoherenceModel(
                    topics=topic_word_lists,
                    corpus=corpus,
                    dictionary=dictionary,
                    coherence="u_mass"
                ).get_coherence()
        except Exception:
            pass

        metrics_df = pd.DataFrame([{
            "scope": label,
            "n_docs": n_docs,
            "n_topics": n_topics,
            "n_outliers": n_outliers,
            "outlier_rate": round(outlier_rate, 6) if not pd.isna(outlier_rate) else np.nan,
            "avg_topic_size": round(avg_topic_size, 4) if not pd.isna(avg_topic_size) else np.nan,
            "median_topic_size": round(median_topic_size, 4) if not pd.isna(median_topic_size) else np.nan,
            "silhouette_cosine": round(sil, 6) if not pd.isna(sil) else np.nan,
            "topic_diversity_top10": round(topic_diversity, 6) if not pd.isna(topic_diversity) else np.nan,
            "coherence_c_v": round(float(coherence_cv), 6) if not pd.isna(coherence_cv) else np.nan,
            "coherence_u_mass": round(float(coherence_umass), 6) if not pd.isna(coherence_umass) else np.nan,
        }])

        return metrics_df

    def fit_topic_model(data, label):
        if len(data) < 50:
            print(f"[skip] {label}: troppo piccolo ({len(data)} docs)")
            return
        stemmer = SnowballStemmer("english", ignore_stopwords=False)

        raw_stopwords = set(sktext.ENGLISH_STOP_WORDS) | set(nltk_stopwords.words("english")) | STOPWORDS_EXTRA
        stemmed_stopwords = sorted({stemmer.stem(w.lower()) for w in raw_stopwords})

        vectorizer = CountVectorizer(
            stop_words=stemmed_stopwords,
            ngram_range=(1, 2),
            min_df=3,
            max_features=12000
        )
        hdbscan_model = HDBSCAN(
            min_cluster_size=max(40, len(data) // 50),
            min_samples=15,
            prediction_data=True
        )

        topic_model = BERTopic(
            embedding_model=embedding_model,
            umap_model=UMAP(
                n_neighbors=25,
                n_components=5,
                min_dist=0.0,
                metric="cosine",
                random_state=42
            ),
            hdbscan_model=hdbscan_model,
            vectorizer_model=vectorizer,
            nr_topics="auto",
            top_n_words=15,
            verbose=True,
        )
        docs = data["content_clean"].tolist()
        embeddings = embedding_model.encode(docs, show_progress_bar=False)
        topics, _ = topic_model.fit_transform(docs, embeddings)
        data = data.copy()
        data["topic"] = topics
        info = topic_model.get_topic_info()
        save_csv(info, outdir, f"bert_topic_info_{label}.csv")
        metrics_df = compute_topic_quality_metrics(
            topic_model=topic_model,
            docs_df=data,
            docs=docs,
            topics=topics,
            embeddings=embeddings,
            label=label
        )
        save_csv(metrics_df, outdir, f"bert_quality_metrics_{label}.csv")
        save_csv(data[["canale","word","post_title","comment_id","author","date","score","topic"]],
                 outdir, f"bert_docs_with_topic_{label}.csv")
        rows = []
        for tid in info["Topic"].tolist():
            if tid == -1: continue
            for rank, (word, score) in enumerate(topic_model.get_topic(tid) or [], 1):
                rows.append({"scope":label,"topic":tid,"rank":rank,"word":word,"score":round(float(score),6)})
        if rows:
            save_csv(pd.DataFrame(rows), outdir, f"bert_topic_words_{label}.csv")
        if data["date"].notna().sum() >= 20:
            valid = data.dropna(subset=["date"]).copy()
            try:
                tot = topic_model.topics_over_time(valid["content_clean"].tolist(),
                                                   valid["date"].dt.to_pydatetime().tolist())
                save_csv(tot, outdir, f"bert_topics_over_time_{label}.csv")
            except Exception as e:
                print(f"[skip] topics_over_time {label}: {e}")

    fit_topic_model(work, "corpus")
    for canale, g in work.groupby("canale"):
        fit_topic_model(g.reset_index(drop=True), f"canale_{canale}")
    print("BERTopic completato.")

# ---------------------------------------------------------------------------
# ANALISI: NETWORK
# ---------------------------------------------------------------------------
def run_network(df):
    outdir = ensure_dir("network")
    try:
        import networkx as nx
    except ImportError:
        raise SystemExit("Installa networkx: pip install networkx")

    node_rows, thread_rows, author_edge_rows = [], [], []
    for url, g in df.groupby("url"):
        G = nx.DiGraph()
        meta      = g.iloc[0]
        id2author = dict(zip(g["comment_id"], g["author"]))
        for _, row in g.iterrows():
            cid = row["comment_id"]
            G.add_node(cid, author=row["author"], depth=int(row["depth"]), score=float(row["score"]))
            if row["parent_type"] == "comment" and row["parent_comment_id"] in id2author:
                G.add_edge(row["parent_comment_id"], cid)
                pa = id2author.get(row["parent_comment_id"], "")
                if pa and row["author"]:
                    author_edge_rows.append({"url":url,"canale":row["canale"],
                                             "source_author":pa,"target_author":row["author"]})
        n_nodes = G.number_of_nodes()
        if n_nodes == 0: continue
        n_edges    = G.number_of_edges()
        reply_rate = n_edges / n_nodes
        try:
            longest_chain = nx.dag_longest_path_length(G) if nx.is_directed_acyclic_graph(G) else int(g["depth"].max())
        except Exception:
            longest_chain = int(g["depth"].max())
        thread_rows.append({"url":url,"canale":meta["canale"],"word":meta["word"],
                            "post_title":meta["post_title"],"n_comments":n_nodes,"n_edges":n_edges,
                            "n_authors":g["author"].nunique(),"max_depth":int(g["depth"].max()),
                            "avg_depth":round(float(g["depth"].mean()),3),
                            "reply_rate":round(float(reply_rate),3),
                            "longest_chain":int(longest_chain),"total_score":float(g["score"].sum())})
        in_deg  = dict(G.in_degree())
        out_deg = dict(G.out_degree())
        try:
            bet = nx.betweenness_centrality(G) if n_nodes <= 500 else {k: np.nan for k in G.nodes}
        except Exception:
            bet = {k: np.nan for k in G.nodes}
        for _, row in g.iterrows():
            cid = row["comment_id"]
            b   = bet.get(cid, np.nan)
            node_rows.append({"comment_id":cid,"url":url,"canale":row["canale"],"word":row["word"],
                              "author":row["author"],"depth":int(row["depth"]),"score":float(row["score"]),
                              "in_degree":in_deg.get(cid,0),"out_degree":out_deg.get(cid,0),
                              "betweenness":round(float(b),6) if not pd.isna(b) else np.nan,
                              "is_hub":in_deg.get(cid,0) >= 3})

    threads_df      = pd.DataFrame(thread_rows)
    nodes_df        = pd.DataFrame(node_rows)
    author_edges_df = pd.DataFrame(author_edge_rows)
    save_csv(threads_df,      outdir, "network_thread_metrics.csv")
    save_csv(nodes_df,        outdir, "network_node_metrics.csv")
    save_csv(author_edges_df, outdir, "network_author_edges.csv")
    if not threads_df.empty:
        save_csv(pd.DataFrame([{"scope":"corpus","n_threads":len(threads_df),
                                "avg_comments":round(float(threads_df["n_comments"].mean()),3),
                                "avg_depth":round(float(threads_df["avg_depth"].mean()),3),
                                "avg_longest_chain":round(float(threads_df["longest_chain"].mean()),3),
                                "avg_reply_rate":round(float(threads_df["reply_rate"].mean()),3)}]),
                 outdir, "network_summary_total.csv")
        save_csv(threads_df.groupby("canale").agg(
                     n_threads=("url","count"), avg_comments=("n_comments","mean"),
                     avg_depth=("avg_depth","mean"), avg_longest_chain=("longest_chain","mean"),
                     avg_reply_rate=("reply_rate","mean")).round(3).reset_index(),
                 outdir, "network_summary_by_channel.csv")
    print("Network analysis completata.")

# ---------------------------------------------------------------------------
# ANALISI: DRIFT
# ---------------------------------------------------------------------------
def run_drift(df):
    outdir = ensure_dir("drift")
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError:
        raise SystemExit("Installa scikit-learn: pip install scikit-learn")

    drift_rows, depth_rows = [], []
    for url, g in df.groupby("url"):
        g = g.sort_values(["depth","date"], ascending=[True,True]).copy()
        root_texts = g.loc[g["depth"]==0, "content_clean"].tolist()
        if not root_texts:
            root_texts = g["content_clean"].head(1).tolist()
        root_text = " ".join(root_texts).strip()
        if len(root_text.split()) < 3: continue
        url_depth_rows = []
        for d, gd in g.groupby("depth"):
            level_text = " ".join(gd["content_clean"].tolist()).strip()
            if len(level_text.split()) < 3: continue
            vec = TfidfVectorizer(stop_words="english", min_df=1)
            X   = vec.fit_transform([root_text, level_text])
            sim = float(cosine_similarity(X[0:1], X[1:2])[0,0])
            row = {"url":url,"canale":g["canale"].iloc[0],"word":g["word"].iloc[0],
                   "depth":int(d),"n_comments_depth":len(gd),
                   "root_similarity":round(sim,6),"drift_score":round(1-sim,6)}
            depth_rows.append(row); url_depth_rows.append(row)
        if url_depth_rows:
            drift_rows.append({"url":url,"canale":g["canale"].iloc[0],"word":g["word"].iloc[0],
                               "post_title":g["post_title"].iloc[0],"n_comments":len(g),
                               "max_depth":int(g["depth"].max()),
                               "avg_thread_drift":round(float(pd.DataFrame(url_depth_rows)["drift_score"].mean()),6)})

    depth_df  = pd.DataFrame(depth_rows)
    thread_df = pd.DataFrame(drift_rows)
    save_csv(depth_df,  outdir, "drift_by_thread_depth.csv")
    save_csv(thread_df, outdir, "drift_thread_summary.csv")
    if not depth_df.empty:
        save_csv(depth_df.groupby("depth").agg(
                     mean_drift=("drift_score","mean"), median_drift=("drift_score","median"),
                     n_levels=("url","count")).round(6).reset_index(),
                 outdir, "drift_total_by_depth.csv")
        save_csv(depth_df.groupby(["canale","depth"]).agg(
                     mean_drift=("drift_score","mean"), median_drift=("drift_score","median"),
                     n_levels=("url","count")).round(6).reset_index(),
                 outdir, "drift_by_channel_depth.csv")
    print("Thread drift analysis completata.")

# ---------------------------------------------------------------------------
# ANALISI: SURVIVAL
# ---------------------------------------------------------------------------
def run_survival(df):
    outdir = ensure_dir("survival")
    try:
        from lifelines import KaplanMeierFitter
    except ImportError:
        raise SystemExit("Installa lifelines: pip install lifelines")

    valid = df.dropna(subset=["date"]).copy()
    if valid.empty:
        raise SystemExit("Nessuna data valida per survival analysis.")

    thread_rows = []
    for url, g in valid.groupby("url"):
        start = g["date"].min(); end = g["date"].max()
        duration_h = max((end - start).total_seconds() / 3600.0, 0.0001)
        thread_rows.append({"url":url,"canale":g["canale"].iloc[0],"word":g["word"].iloc[0],
                            "post_title":g["post_title"].iloc[0],"start":start,"end":end,
                            "duration_hours":duration_h,"n_comments":len(g),"event_observed":1})
    surv_df = pd.DataFrame(thread_rows)
    save_csv(surv_df, outdir, "survival_thread_durations.csv")

    def km_table(data, label):
        kmf = KaplanMeierFitter()
        kmf.fit(data["duration_hours"], event_observed=data["event_observed"], label=label)
        sf = kmf.survival_function_.reset_index()
        sf.columns = ["timeline","survival_prob"]; sf["label"] = label
        q   = kmf.percentile(0.5)
        med = np.nan if (isinstance(q, float) and (math.isinf(q) or math.isnan(q))) else q
        summ = pd.DataFrame([{"label":label,"n_threads":len(data),"median_survival_hours":med,
                               "mean_duration_hours":round(float(data["duration_hours"].mean()),4),
                               "median_duration_hours_raw":round(float(data["duration_hours"].median()),4)}])
        return sf, summ

    sf_all, sum_all = km_table(surv_df, "corpus")
    save_csv(sf_all,  outdir, "survival_km_corpus.csv")
    save_csv(sum_all, outdir, "survival_summary_corpus.csv")
    sf_parts, sum_parts = [], []
    for canale, g in surv_df.groupby("canale"):
        if len(g) < 2: continue
        sf, summ = km_table(g, canale)
        sf_parts.append(sf); sum_parts.append(summ)
    if sf_parts:
        save_csv(pd.concat(sf_parts,  ignore_index=True), outdir, "survival_km_by_channel.csv")
    if sum_parts:
        save_csv(pd.concat(sum_parts, ignore_index=True), outdir, "survival_summary_by_channel.csv")
    print("Survival analysis completata.")

# ---------------------------------------------------------------------------
# ENTRYPOINT
# ---------------------------------------------------------------------------
def validate_args():
    if len(sys.argv) < 2:
        print("Uso: python reddit_multianalysis.py [preprocess|tfidf|bert|network|drift|survival]")
        sys.exit(1)
    return sys.argv[1].strip().lower()

def run_preprocess():
    export_lemmatized_dataset(force=True)
    print("Dataset cache con token stemmati esportato.")

if __name__ == "__main__":
    mode = validate_args()
    if mode == "preprocess":
        run_preprocess()
    else:
        df = load_data(use_cache=True)
        if   mode == "tfidf":    run_tfidf(df)
        elif mode == "bert":     run_bert(df)
        elif mode == "network":  run_network(df)
        elif mode == "drift":    run_drift(df)
        elif mode == "survival": run_survival(df)
        else:
            print("Valore non riconosciuto. Usa: preprocess | tfidf | bert | network | drift | survival")
            sys.exit(1)
