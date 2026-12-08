
from pdf_processor import extract_text, create_chunks
from vector_store import store_chunks, collection

# Read PDF
pages = extract_text("data/sample.pdf")

# Create chunks
chunks = create_chunks(pages)

# Store embeddings
store_chunks(chunks, "sample.pdf")

# Check database
print("Database count:", collection.count())
