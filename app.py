
import json
import hashlib
import streamlit as st
from datetime import datetime
from pathlib import Path
import time

from pdf_processor import extract_text, create_chunks

from vector_store import (
    store_chunks,
    delete_document,
    document_exists
)

from rag_pipeline import (
    ask_question,
    summarize_document,
    generate_quiz
)

from chat_storage import (
    load_chat_data,
    save_chat_data
)


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="DocuMind AI",
    page_icon="📚",
    layout="wide"
)



# ==========================================
# 2. CUSTOM CSS
# ==========================================

st.markdown("""
<style>

/* MAIN BACKGROUND */

.stApp {
    background: linear-gradient(
        135deg,
        #0b071a,
        #17102e,
        #21113d
    );
    color: #ffffff;
}

/* PAGE LAYOUT */

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* HEADINGS */

h1 {
    color: #ffffff !important;
    font-weight: 800 !important;
    letter-spacing: -0.5px;
}

h2, h3 {
    color: #e9d5ff !important;
    font-weight: 700 !important;
}

p, label {
    color: #ddd6fe;
}

/* BUTTONS */

.stButton > button {
    background: linear-gradient(
        90deg,
        #9333ea,
        #6d28d9
    );
    color: white;
    border: 1px solid #a855f7;
    border-radius: 10px;
    padding: 10px 20px;
    font-weight: 600;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background: linear-gradient(
        90deg,
        #a855f7,
        #7c3aed
    );
    border: 1px solid #d8b4fe;
    transform: translateY(-2px);
}

/* DOWNLOAD BUTTON */

.stDownloadButton > button {
    background: #6d28d9;
    color: white;
    border-radius: 10px;
    border: none;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #160d2c,
        #0d091b
    );
    border-right: 1px solid #39205f;
}

/* METRIC CARDS */

[data-testid="stMetric"] {
    background: rgba(139, 92, 246, 0.13);
    border: 1px solid rgba(168, 85, 247, 0.4);
    padding: 18px;
    border-radius: 14px;
    transition: all 0.2s ease;
}

[data-testid="stMetric"]:hover {
    border-color: #a855f7;
    background: rgba(139, 92, 246, 0.20);
}

/* FILE UPLOADER */

[data-testid="stFileUploader"] {
    background: rgba(139, 92, 246, 0.10);
    border: 1px dashed #9333ea;
    border-radius: 14px;
    padding: 18px;
}

/* CHAT INPUT */

[data-testid="stChatInput"] {
    border: 1px solid #9333ea;
    border-radius: 14px;
}

/* CHAT MESSAGES */

[data-testid="stChatMessage"] {
    background: rgba(139, 92, 246, 0.07);
    border: 1px solid rgba(139, 92, 246, 0.18);
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 10px;
}

/* EXPANDERS */

div[data-testid="stExpander"] {
    background: rgba(139, 92, 246, 0.06);
    border: 1px solid #6d28d9;
    border-radius: 12px;
}

/* INPUT FIELDS */

input, textarea {
    border-radius: 10px !important;
}

/* ALERTS */

.stAlert {
    border-radius: 12px;
}

/* DIVIDERS */

hr {
    border-color: rgba(196, 181, 253, 0.2);
}

/* SCROLLBAR */

::-webkit-scrollbar {
    width: 7px;
}

::-webkit-scrollbar-track {
    background: #100b24;
}

::-webkit-scrollbar-thumb {
    background: #6d28d9;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. FILE LOCATIONS
# ==========================================

DATA_FOLDER = Path("data")

DOCUMENT_FILE = Path("document_data.json")

DATA_FOLDER.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================

def get_file_hash(file_bytes):

    return hashlib.sha256(file_bytes).hexdigest()


def save_document_data():

    with open(
        DOCUMENT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            st.session_state.documents,
            file,
            indent=4,
            ensure_ascii=False
        )


def save_current_chat_data():

    chat_data = {
        "chat_history": st.session_state.chat_history,
        "chat_sessions": st.session_state.chat_sessions,
        "chat_titles": st.session_state.chat_titles,
        "chat_counter": st.session_state.chat_counter
    }

    save_chat_data(chat_data)


def get_unique_filename(filename):

    original_path = Path(filename)

    stem = original_path.stem
    suffix = original_path.suffix

    new_name = filename
    counter = 1

    while (
        new_name in st.session_state.documents
        or (DATA_FOLDER / new_name).exists()
    ):

        new_name = f"{stem}_{counter}{suffix}"

        counter += 1

    return new_name


# ==========================================
# 5. LOAD SAVED CHAT DATA
# ==========================================

if "chat_data_loaded" not in st.session_state:

    chat_data = load_chat_data()

    st.session_state.chat_history = chat_data.get(
        "chat_history", []
    )

    st.session_state.chat_sessions = chat_data.get(
        "chat_sessions", {}
    )

    st.session_state.chat_titles = chat_data.get(
        "chat_titles", {}
    )

    st.session_state.chat_counter = chat_data.get(
        "chat_counter", 1
    )

    if not st.session_state.chat_sessions:

        st.session_state.chat_sessions = {
            "Chat 1": []
        }

    st.session_state.active_chat = next(
        iter(st.session_state.chat_sessions)
    )

    st.session_state.chat_data_loaded = True


# ==========================================
# 6. LOAD SAVED DOCUMENT DATA
# ==========================================

if "documents" not in st.session_state:

    if DOCUMENT_FILE.exists():

        try:

            with open(
                DOCUMENT_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                st.session_state.documents = json.load(file)

        except (json.JSONDecodeError, OSError):

            st.session_state.documents = {}

            st.error(
                "Could not read document_data.json."
            )

    else:

        st.session_state.documents = {}


# ==========================================
# 7. INITIALIZE SESSION VARIABLES
# ==========================================

if "active_document" not in st.session_state:
    st.session_state.active_document = None

if "summaries" not in st.session_state:
    st.session_state.summaries = {}

if "quizzes" not in st.session_state:
    st.session_state.quizzes = {}


# ==========================================
# 8. DETECT PDF FILES
# ==========================================

st.session_state.available_pdfs = list(
    DATA_FOLDER.glob("*.pdf")
)


# ==========================================
# 9. AUTOMATIC PDF RECOVERY
# ==========================================

for pdf_file in st.session_state.available_pdfs:

    file_name = pdf_file.name

    if file_name not in st.session_state.documents:

        try:

            with st.spinner(
                f"Recovering {file_name}..."
            ):

                pdf_bytes = pdf_file.read_bytes()

                pages = extract_text(str(pdf_file))

                chunks = create_chunks(pages)

                if chunks:

                    if not document_exists(file_name):

                        store_chunks(
                            chunks,
                            file_name
                        )

                    document_text = "\n".join(
                        page["text"]
                        for page in pages
                    )

                    st.session_state.documents[file_name] = {
                        "text": document_text,
                        "pages": pages,
                        "hash": get_file_hash(pdf_bytes),
                        "info": {
                            "name": file_name,
                            "pages": len(pages),
                            "chunks": len(chunks),
                            "status": "Recovered",
                            "file_size": len(pdf_bytes)
                        }
                    }

                    save_document_data()

        except Exception as error:

            st.warning(
                f"Could not recover {file_name}: {error}"
            )


# ==========================================
# 10. UPDATE OLD DOCUMENT HASHES
# ==========================================

hash_updated = False

for pdf_file in st.session_state.available_pdfs:

    file_name = pdf_file.name

    if file_name in st.session_state.documents:

        doc = st.session_state.documents[file_name]

        if not doc.get("hash"):

            pdf_bytes = pdf_file.read_bytes()

            doc["hash"] = get_file_hash(pdf_bytes)

            hash_updated = True

if hash_updated:

    save_document_data()


# ==========================================
# 11. SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("✦ DocuMind AI")

st.sidebar.caption(
    "Intelligent Document Assistant"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "💬 AI Chat",
        "📁 My Documents",
        "✨ AI Summary",
        "🧠 Quiz Generator",
        "🕘 Chat History"
    ]
)

st.sidebar.divider()

st.sidebar.markdown("### ⚙️ Settings")

st.sidebar.caption("Model: Qwen2.5 1.5B")

st.sidebar.caption("Architecture: RAG")

st.sidebar.caption("Vector Database: ChromaDB")

st.sidebar.divider()

st.sidebar.markdown("### 📊 Workspace")

st.sidebar.metric(
    "Processed Documents",
    len(st.session_state.documents)
)


# ==========================================
# 12. MAIN HEADER
# ==========================================

if page == "📁 My Documents":

    st.title("✦ DocuMind AI")

    st.markdown(
        "<p style='color:#c4b5fd; font-size:18px;'>"
        "Your intelligent AI-powered document assistant"
        "</p>"
        "<p style='color:#a78bfa; font-size:13px;'>"
        "Upload • Understand • Discover"
        "</p>",
        unsafe_allow_html=True
    )

    st.divider()

st.divider()


# ==========================================
# 13. MY DOCUMENTS PAGE
# ==========================================

if page == "📁 My Documents":

    # PAGE HEADER

    col_title, col_refresh = st.columns([5, 1])

    with col_title:
        st.title(
            f"📁 My Documents ({len(st.session_state.documents)})"
        )

    with col_refresh:
        if st.button(
            "🔄",
            help="Refresh documents"
        ):
            st.rerun()

    st.write(
        "Manage and explore your processed PDF documents."
    )

    # ==========================================
    # DOCUMENT STATISTICS
    # ==========================================

    total_documents = len(
        st.session_state.documents
    )

    total_pages = sum(
        doc.get("info", {}).get("pages", 0)
        for doc in st.session_state.documents.values()
    )

    total_chunks = sum(
        doc.get("info", {}).get("chunks", 0)
        for doc in st.session_state.documents.values()
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Documents",
        total_documents
    )

    col2.metric(
        "Total Pages",
        total_pages
    )

    col3.metric(
        "Total Chunks",
        total_chunks
    )

    st.divider()

    # ==========================================
    # SEARCH DOCUMENTS
    # ==========================================

    st.subheader("🔍 Search Documents")

    search_document = st.text_input(
        "Search by filename",
        placeholder="Enter document name..."
    )

    st.divider()

    # ==========================================
    # AVAILABLE PDF FILES
    # ==========================================

    with st.expander("📂 PDFs detected in data folder"):

        if st.session_state.available_pdfs:

            for pdf_file in st.session_state.available_pdfs:

                st.write(
                    "📄",
                    pdf_file.name
                )

        else:

            st.info(
                "No PDF files found in the data folder."
            )

    st.divider()

    # ==========================================
    # PROCESSED DOCUMENTS
    # ==========================================

    st.subheader("📚 Processed Documents")

    matching_documents = [
        (name, doc)
        for name, doc in st.session_state.documents.items()
        if search_document.lower() in name.lower()
    ]

    if matching_documents:

        for name, doc in matching_documents:

            # DOCUMENT NAME

            st.markdown(
                f"### 📄 {name} `PDF`"
            )

            # FILE SIZE

            file_size = doc.get(
                "info", {}
            ).get("file_size", 0)

            if file_size > 0:

                size_kb = file_size / 1024

                if size_kb >= 1024:

                    size_mb = size_kb / 1024

                    st.caption(
                        f"📦 File Size: {size_mb:.2f} MB"
                    )

                else:

                    st.caption(
                        f"📦 File Size: {size_kb:.2f} KB"
                    )

            else:

                st.caption(
                    "📦 File Size: Unavailable"
                )

            # DOCUMENT METRICS

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Pages",
                doc.get("info", {}).get("pages", 0)
            )

            col2.metric(
                "Text Chunks",
                doc.get("info", {}).get("chunks", 0)
            )

            col3.metric(
                "Status",
                doc.get("info", {}).get("status", "Unknown")
            )

            # PROCESSING DATE

            processed_at = doc.get(
                "info", {}
            ).get(
                "processed_at",
                "Date unavailable"
            )

            st.caption(
                f"🕒 Processed on: {processed_at}"
            )

            # ==========================================
            # DELETE DOCUMENT
            # ==========================================

            confirm_key = f"confirm_delete_{name}"

            if st.button(
                "🗑️ Delete Document",
                key=f"delete_{name}"
            ):

                st.session_state[confirm_key] = True

                st.rerun()

            # DELETE CONFIRMATION

            if st.session_state.get(confirm_key, False):

                st.warning(
                    f"Are you sure you want to delete {name}? "
                    "This will also remove its associated chat history."
                )

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:

                    if st.button(
                        "Yes, Delete",
                        key=f"confirm_{name}",
                        type="primary"
                    ):

                        # DELETE FROM VECTOR DATABASE

                        delete_document(name)

                        # DELETE PDF FILE

                        file_path = DATA_FOLDER / name

                        if file_path.exists():
                            file_path.unlink()

                        # DELETE DOCUMENT INFORMATION

                        del st.session_state.documents[name]

                        st.session_state.summaries.pop(
                            name,
                            None
                        )

                        st.session_state.quizzes.pop(
                            name,
                            None
                        )

                        # REMOVE FROM CHAT SESSIONS

                        for chat_name in st.session_state.chat_sessions:

                            st.session_state.chat_sessions[chat_name] = [
                                chat
                                for chat in st.session_state.chat_sessions[chat_name]
                                if chat.get("document") != name
                            ]

                        # REMOVE FROM CHAT HISTORY

                        st.session_state.chat_history = [
                            chat
                            for chat in st.session_state.chat_history
                            if chat.get("document") != name
                        ]

                        # UPDATE ACTIVE DOCUMENT

                        if st.session_state.active_document == name:

                            st.session_state.active_document = next(
                                iter(st.session_state.documents),
                                None
                            )

                        # SAVE UPDATED DATA

                        save_document_data()

                        save_current_chat_data()

                        # CLEAR CONFIRMATION

                        st.session_state.pop(
                            confirm_key,
                            None
                        )

                        st.success(
                            f"{name} deleted successfully!"
                        )

                        st.rerun()

                with cancel_col:

                    if st.button(
                        "Cancel",
                        key=f"cancel_{name}"
                    ):

                        st.session_state.pop(
                            confirm_key,
                            None
                        )

                        st.rerun()

            # ==========================================
            # PDF PREVIEW
            # ==========================================

            with st.expander("📖 Preview Document"):

                pages = doc.get("pages", [])

                if pages:

                    selected_page = st.selectbox(
                        "Select a page",
                        range(1, len(pages) + 1),
                        key=f"page_{name}"
                    )

                    st.text_area(
                        "Extracted Text",
                        pages[selected_page - 1]["text"],
                        height=250,
                         key=f"text_{name}_{selected_page}",

                    )

                else:

                    st.info(
                        "No preview text is available."
                    )

            st.divider()

    # ==========================================
    # EMPTY STATE
    # ==========================================

    else:

        if st.session_state.documents:

            st.info(
                "No documents match your search."
            )

        else:

            st.markdown(
                """
                <div style="
                    text-align:center;
                    padding:35px 15px;
                    background:rgba(167,139,250,0.08);
                    border-radius:15px;
                ">
                    <h2>📂</h2>
                    <h3>No Documents Yet</h3>
                    <p style="color:#c4b5fd;">
                        Upload your first PDF and start exploring it with DocuMind AI.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )


# ==========================================
# 14. AI SUMMARY PAGE
# ==========================================

elif page == "✨ AI Summary":

    st.title("✨ AI Summary")

    st.write(
        "Generate simple summaries from your PDF documents."
    )

    if st.session_state.documents:

        document_names = list(
            st.session_state.documents.keys()
        )

        selected_document = st.selectbox(
            "📚 Select a document",
            document_names,
            key="summary_document"
        )

        if st.button(
            "✨ Generate Summary",
            key="generate_summary",
            use_container_width=True
        ):

            with st.spinner(
                "AI is summarizing your document..."
            ):

                document_text = st.session_state.documents[
                    selected_document
                ]["text"][:6000]

                summary = summarize_document(
                    document_text
                )

                st.session_state.summaries[
                    selected_document
                ] = summary

        if selected_document in st.session_state.summaries:

            st.divider()

            st.subheader("📖 Document Summary")

            st.markdown(
                st.session_state.summaries[
                    selected_document
                ]
            )

    else:

        st.warning(
            "Please upload and process a PDF in AI Chat first."
        )


# ==========================================
# 15. QUIZ GENERATOR PAGE
# ==========================================

elif page == "🧠 Quiz Generator":

    st.title("🧠 Interactive AI Quiz")

    st.write(
        "Test your knowledge using questions generated from your PDF."
    )

    if st.session_state.documents:

        document_names = list(
            st.session_state.documents.keys()
        )

        selected_document = st.selectbox(
            "📚 Select a document",
            document_names,
            key="quiz_document"
        )

        if st.button(
            "🚀 Generate New Quiz",
            key="generate_quiz",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Creating your quiz..."
                ):

                    document_text = st.session_state.documents[
                        selected_document
                    ]["text"]

                    quiz_text = generate_quiz(
                        document_text
                    )

                    quiz_data = json.loads(quiz_text)

                    if not quiz_data.get("questions"):

                        raise ValueError(
                            "No questions were generated."
                        )

                    st.session_state.quizzes[
                        selected_document
                    ] = quiz_data

                    st.session_state.pop(
                        "quiz_result",
                        None
                    )

            except (json.JSONDecodeError, ValueError) as error:

                st.error(
                    f"Could not create the quiz: {error}"
                )

        if selected_document in st.session_state.quizzes:

            questions = st.session_state.quizzes[
                selected_document
            ]["questions"]

            st.divider()

            st.subheader("📝 Answer the Questions")

            with st.form(
                f"quiz_form_{selected_document}"
            ):

                answers = []

                for i, q in enumerate(questions):

                    st.markdown(
                        f"### Question {i + 1}"
                    )

                    st.write(
                        q["question"]
                    )

                    selected = st.radio(
                        "Choose your answer:",
                        q["options"],
                        key=f"quiz_{selected_document}_{i}"
                    )

                    answers.append(selected)

                    st.divider()

                submitted = st.form_submit_button(
                    "✅ Submit Quiz",
                    use_container_width=True
                )

            if submitted:

                score = 0

                for i, q in enumerate(questions):

                    if answers[i] == q["answer"]:
                        score += 1

                st.session_state["quiz_result"] = {
                    "score": score,
                    "answers": answers,
                    "document": selected_document
                }

            # DISPLAY RESULT

            if (
                "quiz_result" in st.session_state
                and st.session_state["quiz_result"]["document"]
                == selected_document
            ):

                result = st.session_state["quiz_result"]

                st.divider()

                st.subheader("🏆 Quiz Results")

                st.success(
                    f"Your Score: {result['score']} / {len(questions)}"
                )

                for i, q in enumerate(questions):

                    st.markdown(
                        f"**Question {i + 1}:** {q['question']}"
                    )

                    if result["answers"][i] == q["answer"]:

                        st.success(
                            "Correct answer!"
                        )

                    else:

                        st.error(
                            f"Correct answer: {q['answer']}"
                        )

                    st.info(
                        q.get(
                            "explanation",
                            "No explanation available."
                        )
                    )

                    st.divider()

    else:

        st.warning(
            "Please upload and process a PDF in AI Chat first."
        )


# ==========================================
# 16. CHAT HISTORY PAGE
# ==========================================

elif page == "🕘 Chat History":

    st.title("🕘 Chat History")

    st.write(
        "View and download your previous conversations."
    )

    if st.session_state.chat_history:

        chat_json = json.dumps(
            st.session_state.chat_history,
            indent=4,
            ensure_ascii=False
        )

        st.download_button(
            label="⬇️ Download Chat History",
            data=chat_json,
            file_name="documind_chat_history.json",
            mime="application/json",
            key="download_chat_history"
        )

        st.divider()

        for chat in reversed(
            st.session_state.chat_history
        ):

            title = (
                chat.get("question", "Previous question")
                + " — "
                + chat.get("document", "Unknown document")
            )

            with st.expander(title):

                st.write(
                    "**Document:**",
                    chat.get("document", "Unknown")
                )

                st.write("**Your Question:**")

                st.write(
                    chat.get("question", "")
                )

                st.write("**AI Answer:**")

                st.markdown(
                    chat.get("answer", "")
                )

                if (
                    chat.get("sources")
                    and "I could not find this information"
                    not in chat.get("answer", "")
                ):

                    st.caption(
                        "📚 Source pages: "
                        + ", ".join(
                            str(p)
                            for p in chat["sources"]
                        )
                    )

    else:

        st.info(
            "No conversations yet. Start chatting!"
        )



# ==========================================
# 17. STOP OTHER PAGES
# ==========================================

if page != "💬 AI Chat":

    st.stop()


# ==========================================
# 18. AI CHAT PAGE
# ==========================================

st.title("💬 Chat with your PDFs")

st.markdown("""
Welcome to **DocuMind AI!** 📚

Upload your PDF documents, ask questions,
generate summaries, and get answers with
references to the original PDF pages.
""")

st.divider()


# ==========================================
# 19. CHAT SESSION CONTROLS
# ==========================================

col1, col2 = st.columns(2)

# NEW CHAT

if col1.button(
    "➕ New Chat",
    key="create_new_chat",
    use_container_width=True
):

    st.session_state.chat_counter += 1

    new_chat = f"Chat {st.session_state.chat_counter}"

    st.session_state.chat_sessions[new_chat] = []

    st.session_state.active_chat = new_chat

    save_current_chat_data()

    st.rerun()


# CLEAR CHAT HISTORY

if col2.button(
    "🗑️ Clear Chat History",
    key="clear_chat_history",
    use_container_width=True
):

    st.session_state.chat_history = []

    st.session_state.chat_sessions = {
        "Chat 1": []
    }

    st.session_state.chat_titles = {}

    st.session_state.chat_counter = 1

    st.session_state.active_chat = "Chat 1"

    save_current_chat_data()

    st.rerun()


# ==========================================
# 20. CHAT SELECTION
# ==========================================

chat_names = list(
    st.session_state.chat_sessions.keys()
)

if not chat_names:

    st.session_state.chat_sessions = {
        "Chat 1": []
    }

    chat_names = ["Chat 1"]

    st.session_state.active_chat = "Chat 1"


if st.session_state.active_chat not in chat_names:

    st.session_state.active_chat = chat_names[0]


selected_chat = st.selectbox(
    "💬 Select Conversation",
    chat_names,

    format_func=lambda name: (
        st.session_state.chat_titles.get(
            name,
            name
        )
    ),

    index=chat_names.index(
        st.session_state.active_chat
    ),

    key="chat_selector"
)

st.session_state.active_chat = selected_chat

st.divider()


# ==========================================
# 21. PDF UPLOAD
# ==========================================

st.subheader("📂 Upload Your Documents")

st.caption(
    "Upload one or more PDF files to start asking questions."
)

uploaded_files = st.file_uploader(
    "Choose PDF documents",
    type=["pdf"],
    accept_multiple_files=True,
    key="pdf_uploader"
)


# ==========================================
# 22. PROCESS PDF DOCUMENTS
# ==========================================

if uploaded_files:

    st.caption(
        f"📄 {len(uploaded_files)} PDF file(s) selected."
    )

    if st.button(
        "🚀 Process PDF Documents",
        key="process_pdfs",
        use_container_width=True
    ):

        processed_count = 0

        for uploaded_file in uploaded_files:

            pdf_bytes = uploaded_file.getvalue()

            file_hash = get_file_hash(
                pdf_bytes
            )

            # CHECK DUPLICATES

            duplicate_name = None

            for name, doc in st.session_state.documents.items():

                if doc.get("hash") == file_hash:

                    duplicate_name = name

                    break

            if duplicate_name:

                st.warning(
                    f"{uploaded_file.name} is already uploaded "
                    f"as {duplicate_name}. Skipping duplicate."
                )

                continue

            # CREATE UNIQUE FILENAME

            original_name = Path(
                uploaded_file.name
            ).name

            file_name = get_unique_filename(
                original_name
            )

            file_path = DATA_FOLDER / file_name

            try:

                with st.spinner(
                    f"Processing {file_name}..."
                ):

                    # SAVE PDF

                    with open(
                        file_path,
                        "wb"
                    ) as file:

                        file.write(pdf_bytes)

                    # EXTRACT TEXT

                    pages = extract_text(
                        str(file_path)
                    )

                    # CREATE CHUNKS

                    chunks = create_chunks(
                        pages
                    )

                    if not chunks:

                        st.warning(
                            f"No extractable text found in {file_name}."
                        )

                        file_path.unlink(
                            missing_ok=True
                        )

                        continue

                    # STORE EMBEDDINGS

                    store_chunks(
                        chunks,
                        file_name
                    )

                    # COMBINE DOCUMENT TEXT

                    document_text = "\n".join(
                        page["text"]
                        for page in pages
                    )

                    # SAVE DOCUMENT INFORMATION

                    st.session_state.documents[file_name] = {

                        "text": document_text,

                        "pages": pages,

                        "hash": file_hash,

                        "info": {

                            "name": file_name,

                            "pages": len(pages),

                            "chunks": len(chunks),

                            "status": "Processed",

                            "processed_at": datetime.now().strftime(
                                "%d %b %Y, %I:%M %p"
                            ),

                            "file_size": len(pdf_bytes)
                        }
                    }

                    # SAVE DOCUMENT DATA

                    save_document_data()

                    st.session_state.active_document = file_name

                    processed_count += 1

                    st.success(
                        f"✅ {file_name} processed successfully!"
                    )

            except Exception as error:

                st.error(
                    f"Error processing {file_name}: {error}"
                )

                if (
                    file_path.exists()
                    and file_name not in st.session_state.documents
                ):

                    file_path.unlink(
                        missing_ok=True
                    )

        # REFRESH PDF LIST

        st.session_state.available_pdfs = list(
            DATA_FOLDER.glob("*.pdf")
        )

        # PROCESSING RESULT

        if processed_count > 0:

            st.success(
                f"Successfully processed {processed_count} PDF document(s)!"
            )

            st.rerun()

        else:

            st.info(
                "No new PDF was processed. "
                "Check the duplicate warning above."
            )


# ==========================================
# 23. SELECT DOCUMENT AND CHAT
# ==========================================

if st.session_state.documents:

    st.divider()

    st.subheader("📚 Select Your Document")

    document_names = list(
        st.session_state.documents.keys()
    )

    selected_document = st.selectbox(
        "Choose a PDF to chat with",

        document_names,

        index=(
            document_names.index(
                st.session_state.active_document
            )
            if st.session_state.active_document in document_names
            else 0
        ),

        key="document_selector"
    )

    st.session_state.active_document = selected_document

    # DOCUMENT INFORMATION

    selected_doc_info = st.session_state.documents[
        selected_document
    ]

    info = selected_doc_info.get(
        "info",
        {}
    )

    st.markdown(
        f"**📄 Selected PDF:** `{selected_document}`"
    )
    

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Pages",
        info.get("pages", len(selected_doc_info.get("pages", [])))
    )

    metric2.metric(
        "Text Chunks",
        info.get("chunks", 0)
    )

    metric3.metric(
        "Status",
        info.get("status", "Processed")
    )

    st.divider()

    # ==========================================
    # CURRENT CHAT HISTORY
    # ==========================================

    current_chat_history = st.session_state.chat_sessions[
        st.session_state.active_chat
    ]

    # FILTER MESSAGES BY SELECTED DOCUMENT

    document_chat_history = [
        chat
        for chat in current_chat_history
        if chat.get("document") == selected_document
    ]

    # ==========================================
    # DISPLAY PREVIOUS MESSAGES
    # ==========================================

    st.subheader("💬 Conversation")

    if document_chat_history:

        for chat in document_chat_history:

            # USER MESSAGE

            with st.chat_message("user"):

                st.markdown(
                    chat["question"]
                )
                if chat.get("timestamp"):
                    st.caption(
                        f"🕒 {chat['timestamp']}"
                    )

            # AI MESSAGE

            with st.chat_message(
                "assistant",
                avatar="📚"
            ):

                st.markdown(
                    chat["answer"]
                )

                if (
                    chat.get("sources")
                    and "I could not find this information"
                    not in chat.get("answer", "")
                ):

                    with st.expander("📚 View Source Pages"):

                        for source_page in chat["sources"]:

                            st.write(
                                f"📄 Page {source_page}"
                            )

    else:

        st.info(
            "👋 Start a conversation! "
            "Ask any question about the selected PDF."
        )

    # ==========================================
    # CHAT INPUT
    # ==========================================

    question = st.chat_input(
        "Ask a question about the selected PDF..."
    )

    if question:

        # GENERATE CHAT TITLE

        if not current_chat_history:

            title = question.strip()

            if len(title) > 30:

                title = title[:30] + "..."

            st.session_state.chat_titles[
                st.session_state.active_chat
            ] = title

        # DISPLAY USER QUESTION

        with st.chat_message("user"):

            st.markdown(
                question
            )
            st.caption(
        f"🕒 {datetime.now().strftime('%d %b %Y, %I:%M %p')}")

        # GENERATE AI ANSWER

        with st.chat_message(
            "assistant",
            avatar="📚"
        ):
            start_time = time.time()

            with st.spinner(
                "DocuMind AI is thinking..."
            ):

                previous_chats = [
                    chat
                    for chat in document_chat_history
                ]

                result = ask_question(
                    question,

                    source=selected_document,

                    chat_history=previous_chats
                )

                answer = result["answer"]

                sources = result["sources"]

            response_time = time.time() - start_time    

            st.markdown(answer)

            if chat.get("response_time") is not None:
                st.caption(f"⏱️ Response generated in "f"{chat['response_time']:.2f} seconds")

            st.caption(f"⏱️ Response generated in {response_time:.2f} seconds"
)

            # DISPLAY SOURCE REFERENCES

            if (
                sources
                and "I could not find this information"
                not in answer
            ):

                with st.expander("📚 View Source Pages"):

                    for source_page in sources:

                        st.write(
                            f"📄 Page {source_page}"
                        )

        # SAVE CONVERSATION

        new_message = {

            "question": question,

            "answer": answer,

            "sources": sources,

            "document": selected_document,

            "timestamp": datetime.now().strftime(
        "%d %b %Y, %I:%M %p")
        }

        st.session_state.chat_sessions[
            st.session_state.active_chat
        ].append(new_message)

        st.session_state.chat_history.append(
            new_message
        )

        save_current_chat_data()

        st.rerun()


else:

    # ==========================================
    # EMPTY DOCUMENT STATE
    # ==========================================

    st.divider()

    st.info(
        "📚 No processed PDF documents available. "
        "Upload and process a PDF to start chatting."
    )

    st.markdown("""
    ### 🚀 Get Started with DocuMind AI

    1. Upload one or more PDF documents.
    2. Click **Process PDF Documents**.
    3. Select a document.
    4. Ask questions about its content.
    5. View answers with PDF source references.

    **Your documents, your questions, intelligent answers!**
    """)
