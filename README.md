
# DocuMind AI 📚

An AI-powered PDF Document Assistant built using Retrieval-Augmented Generation (RAG), Streamlit, Ollama and ChromaDB.

## 🚀 Project Overview

DocuMind AI allows users to upload PDF documents and interact with their content using AI.

It retrieves relevant information from uploaded documents and generates context-based answers.

## ✨ Features

- PDF document upload and processing
- Text extraction and chunking
- Semantic search using embeddings
- Vector storage with ChromaDB
- AI-powered question answering
- Source page references
- Document summarization
- AI quiz generation
- Chat history and conversation management
- Document preview and management

## 🛠️ Technologies Used

- Python
- Streamlit
- LangChain / RAG concepts
- ChromaDB
- FastEmbed
- Ollama
- Qwen 2.5 (1.5B)
- PyMuPDF

## ⚙️ Project Architecture

1. User uploads a PDF.
2. Text is extracted from the document.
3. Extracted text is divided into chunks.
4. FastEmbed generates vector embeddings.
5. ChromaDB stores the embeddings.
6. User submits a question.
7. Relevant chunks are retrieved.
8. Ollama generates an answer using the retrieved context.

## 📂 Project Structure

```text
RAG_Document_Assistant/
│
├── app.py
├── pdf_processor.py
├── vector_store.py
├── rag_pipeline.py
├── chat_storage.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── data/
├── vector_db/
└── venv/
```

## 💻 Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Jithu25/DocuMind-AI.git
```

### 2. Open the project folder

```bash
cd DocuMind-AI
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment (Windows)

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Install Ollama and download the model

```bash
ollama pull qwen2.5:1.5b
```

### 7. Run the application

```bash
python -m streamlit run app.py
```

## 🎯 Project Objective

To develop an intelligent document assistant that uses RAG to retrieve relevant information from PDF documents and generate context-aware responses.

## 👨‍💻 Developer

**Jithu Janardanan A**

BCA – Data Science, AI and Machine Learning

GitHub: https://github.com/Jithu25
