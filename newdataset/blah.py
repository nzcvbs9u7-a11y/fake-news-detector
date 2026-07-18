import pandas as pd

fake = pd.read_csv(r"C:\Users\ga\OneDrive\Documents\fake_news_detector\newdataset\Fake.csv")
fake["label"] = "FAKE"

real = pd.read_csv(r"C:\Users\ga\OneDrive\Documents\fake_news_detector\newdataset\True.csv")
real["label"] = "REAL"

merged = pd.concat([fake, real]).sample(frac=1, random_state=42)
merged.to_csv(r"C:\Users\ga\OneDrive\Documents\fake_news_detector\dataset.csv", index=False)

print(f"Done! Total rows: {len(merged)}")
print(merged["label"].value_counts())