
from vector_store import search_chunks

question = "What is Software Engineering?"

results = search_chunks(question)

for i, text in enumerate(results["documents"][0]):
    print("\nResult:", i + 1)
    print("Text:", text)
    print("Page:", results["metadatas"][0][i]["page"])
