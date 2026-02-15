import os
import hashlib
import time
from PIL import Image
import imagehash
from itertools import combinations
import csv
from concurrent.futures import ThreadPoolExecutor
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

folder = "data"

# ================= COLLECT FILES =================

files = []
for root, _, fs in os.walk(folder):
    for f in fs:
        files.append(os.path.join(root, f))

# ================= UNION FIND =================

parent = {f: f for f in files}

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

# ================= FAST HASH =================

def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return path, h.hexdigest()

hash_map = {}

with ThreadPoolExecutor() as pool:
    for path, h in pool.map(file_hash, files):
        hash_map.setdefault(h, []).append(path)

for group in hash_map.values():
    base = group[0]
    for f in group[1:]:
        union(base, f)

# ================= IMAGE SIMILARITY =================

images = {}
for f in files:
    try:
        with Image.open(f) as img:
            images[f] = imagehash.phash(img)
    except:
        pass

IMG_THRESHOLD = 3

for (f1, h1), (f2, h2) in combinations(images.items(), 2):
    if h1 - h2 <= IMG_THRESHOLD:
        union(f1, f2)

# ================= TEXT SEMANTICS =================

texts = []
text_files = []

for f in files:
    if f.lower().endswith((".txt", ".md")):
        try:
            with open(f, errors="ignore") as file:
                content = file.read().strip()
                if content:
                    texts.append(content)
                    text_files.append(f)
        except:
            pass

if len(texts) > 1:
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(texts, show_progress_bar=False)
    sim = cosine_similarity(embeddings)

    SEM_THRESHOLD = 0.75

    for i in range(len(text_files)):
        for j in range(i + 1, len(text_files)):
            if sim[i][j] >= SEM_THRESHOLD:
                union(text_files[i], text_files[j])

# ================= BUILD CLUSTERS =================

clusters = {}
for f in files:
    clusters.setdefault(find(f), []).append(f)

def size(path):
    try:
        return os.path.getsize(path)
    except:
        return 0

# ================= QUALITY SCORE =================

def quality_score(path):
    try:
        with Image.open(path) as img:
            w, h = img.size
            return (w * h) + size(path)
    except:
        return size(path)

# ================= IMPORTANCE AI (NEW) =================

def importance_score(path):
    try:
        age_days = (time.time() - os.path.getmtime(path)) / 86400
    except:
        age_days = 9999

    size_kb = size(path) / 1024
    score = 0

    # recent files matter
    if age_days < 7:
        score += 50
    elif age_days < 30:
        score += 25

    # large files often valuable
    if size_kb > 1024:
        score += 20

    # smart folder heuristics
    path_l = path.lower()
    if any(x in path_l for x in ["project", "work", "photos", "important", "documents"]):
        score += 30

    return score

# ================= FINAL RANKING =================

def final_score(path):
    return quality_score(path) + importance_score(path)

# ================= WRITE CSV =================

with open("duplicate_report.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["Group", "File", "Size (KB)", "Action"])

    gid = 1
    for group in sorted(clusters.values(), key=len, reverse=True):
        if len(group) > 1:

            ranked = sorted(group, key=final_score, reverse=True)

            for i, path in enumerate(ranked):
                writer.writerow([
                    gid,
                    path,
                    round(size(path) / 1024, 2),
                    "Original" if i == 0 else "Duplicate"
                ])

            gid += 1

print("Hybrid AI duplicate report generated successfully.")