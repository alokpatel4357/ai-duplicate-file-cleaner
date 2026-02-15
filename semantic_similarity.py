import os
import logging
import numpy as np

# ---- Silence transformers + HF logs ----
logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("sentence_transformers").setLevel(logging.ERROR)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load model quietly
model = SentenceTransformer("all-MiniLM-L6-v2")

folder = "data"
texts = []
files = []

for root, dirs, fs in os.walk(folder):
    for f in fs:
        path = os.path.join(root, f)
        if f.lower().endswith((".txt", ".md")):
            try:
                with open(path, errors="ignore") as file:
                    texts.append(file.read())
                    files.append(path)
            except:
                pass

if len(texts) < 2:
    print("Add at least two text files to data folder.")
    exit()

embeddings = model.encode(texts, show_progress_bar=False)

similarity = cosine_similarity(embeddings)

THRESHOLD = 0.75

print("\nSemantic Similar Files:\n")

found = False
for i in range(len(files)):
    for j in range(i + 1, len(files)):
        if similarity[i][j] > THRESHOLD:
            print(f"{files[i]}  <->  {files[j]}  (score={similarity[i][j]:.2f})")
            found = True

if not found:
    print("No strong semantic matches found.")