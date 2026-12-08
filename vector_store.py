
import chromadb
from fastembed import TextEmbedding

# Load embedding model
model = TextEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# Create vector database
client = chromadb.PersistentClient(path="vector_db")

collection = client.get_or_create_collection(
    name="pdf_chunks"
)


def store_chunks(chunks, source):
    texts = [chunk["text"] for chunk in chunks]

    embeddings = list(model.embed(texts))
    embeddings = [e.tolist() for e in embeddings]

    ids = [f"{source}_{i}" for i in range(len(chunks))]

    metadata = [
        {
            "page": chunk["page"],
            "source": source
        }
        for chunk in chunks
    ]

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadata
    )

    print("Stored chunks:", len(chunks))


def search_chunks(question, n_results=3, source=None):
    query_embedding = list(model.embed([question]))[0].tolist()

    search_filter = None

    if source:
        search_filter = {"source": source}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=search_filter
    )

    return results


def delete_document(source):
    collection.delete(
        where={"source": source}
    )

    print("Deleted document:", source)


# Check whether a PDF is already stored
def document_exists(source):
    results = collection.get(
        where={"source": source},
        limit=1
    )

    return len(results["ids"]) > 0
