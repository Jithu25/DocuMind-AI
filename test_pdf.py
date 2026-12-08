
from pdf_processor import extract_text, create_chunks

# Extract text from PDF
pages = extract_text("data/sample.pdf")

# Split text into chunks
chunks = create_chunks(pages)

# Display results
print("Total pages:", len(pages))
print("Total chunks:", len(chunks))

print("\nFirst chunk:")
print(chunks[0]["text"])

print("Page number:", chunks[0]["page"])
