import csv
import matplotlib.pyplot as plt
from collections import defaultdict

groups = defaultdict(float)

with open("duplicate_report.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row["Duplicate"] == "Yes":
            groups[row["Group"]] += float(row["Size (KB)"])

labels = list(groups.keys())
values = list(groups.values())

plt.figure(figsize=(6,4))
plt.bar(labels, values)
plt.xlabel("Duplicate Groups")
plt.ylabel("Storage Wasted (KB)")
plt.title("Recoverable Storage by Duplicate Group")
plt.tight_layout()
plt.show()