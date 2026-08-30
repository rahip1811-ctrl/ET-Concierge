import chromadb
import json
import os
import pandas as pd
from sentence_transformers import SentenceTransformer

print("Loading embedding model...")
model = SentenceTransformer("all-MiniLM-L6-v2")
print("Model loaded!")

chroma_client = chromadb.PersistentClient(path="./chroma_store")

articles_collection = chroma_client.get_or_create_collection("et_articles")
services_collection = chroma_client.get_or_create_collection("et_services")
tips_collection     = chroma_client.get_or_create_collection("finance_tips")
news_collection     = chroma_client.get_or_create_collection("indian_financial_news")

def load_and_embed(filepath: str, collection, id_prefix: str):
    with open(filepath, "r") as f:
        items = json.load(f)

    if collection.count() > 0:
        print(f"'{id_prefix}' already embedded, skipping.")
        return

    documents  = [item["text"] for item in items]
    metadatas  = [
        {
            "title":     item["title"],
            "category":  item["category"],
            "user_type": item.get("user_type", "all"),
            "plan":      item.get("plan", "not_purchased")
        }
        for item in items
    ]
    ids        = [f"{id_prefix}_{i}" for i in range(len(items))]
    embeddings = model.encode(documents).tolist()

    collection.add(
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    print(f"Embedded {len(items)} items into '{id_prefix}' collection.")

def load_csv_news(filepath: str, collection, id_prefix: str, limit: int = 500):
    if collection.count() > 0:
        print(f"'{id_prefix}' already embedded, skipping.")
        return

    print(f"Loading CSV from {filepath}...")
    df = pd.read_csv(filepath)
    df = df.dropna(subset=["Title", "Description"])
    df = df.head(limit)

    documents  = []
    metadatas  = []
    ids        = []

    for i, row in df.iterrows():
        text = f"{row['Title']}. {row['Description']}"
        documents.append(text)
        metadatas.append({
            "title":     str(row["Title"]),
            "category":  "financial_news",
            "user_type": "all",
            "plan":      "not_purchased",
            "date":      str(row.get("Date", "unknown"))
        })
        ids.append(f"{id_prefix}_{i}")

    print(f"Embedding {len(documents)} news articles...")

    batch_size = 50
    all_embeddings = []
    for start in range(0, len(documents), batch_size):
        batch = documents[start:start + batch_size]
        embeddings = model.encode(batch).tolist()
        all_embeddings.extend(embeddings)
        print(f"Embedded {min(start + batch_size, len(documents))}/{len(documents)} articles...")

    collection.add(
        documents=documents,
        embeddings=all_embeddings,
        metadatas=metadatas,
        ids=ids
    )
    print(f"Successfully embedded {len(documents)} real financial news articles!")

def init_db():
    base = os.path.join(os.path.dirname(__file__), "data")
    load_and_embed(f"{base}/articles.json",     articles_collection, "article")
    load_and_embed(f"{base}/services.json",     services_collection, "service")
    load_and_embed(f"{base}/finance_tips.json", tips_collection,     "tip")
    load_csv_news(f"{base}/IndianFinancialNews.csv", news_collection, "news", limit=500)
    print("Database ready!")