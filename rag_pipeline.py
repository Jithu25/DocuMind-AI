
import ollama
import re
import os

import streamlit as st
from groq import Groq

from vector_store import search_chunks


# ==========================================
# 1. AI PROVIDER FUNCTION
# ==========================================

def get_setting(name, default=None):

    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name, default)

    except Exception:
        return default


def generate_response(messages, json_mode=False):

    provider = get_setting(
        "AI_PROVIDER",
        "ollama"
    ).lower()

    if provider == "groq":

        api_key = get_setting("GROQ_API_KEY")

        if not api_key:
            raise ValueError("Groq API key is missing.")

        client = Groq(api_key=api_key)

        options = {}

        if json_mode:
            options["response_format"] = {
                "type": "json_object"
            }

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            **options
        )

        return response.choices[0].message.content

    else:

        options = {}

        if json_mode:
            options["format"] = "json"

        response = ollama.chat(
            model="qwen2.5:1.5b",
            messages=messages,
            **options
        )

        return response["message"]["content"]


# ==========================================
# 2. REMOVE UNSUPPORTED NUMBERS
# ==========================================

def remove_unsupported_numbers(answer, context):

    numbers = re.findall(
        r'\b\d+(?:,\d{3})*(?:\.\d+)?\b',
        answer
    )

    context_numbers = re.findall(
        r'\b\d+(?:,\d{3})*(?:\.\d+)?\b',
        context
    )

    for number in numbers:

        if number not in context_numbers:

            answer = re.sub(
                r'\b' + re.escape(number) +
                r'\s*(?:hours?|minutes?|days?|weeks?|months?|years?|lines of code)\b',
                'an unspecified amount',
                answer,
                flags=re.IGNORECASE
            )

            answer = re.sub(
                r'\b' + re.escape(number) + r'\b',
                '',
                answer
            )

    return answer


# ==========================================
# 3. ASK QUESTION
# ==========================================

def ask_question(question, source=None, chat_history=None):

    if chat_history is None:
        chat_history = []

    # Create search question using conversation history

    search_question = question

    if chat_history:

        history_context = ""

        for chat in chat_history[-3:]:

            history_context += f"""
Previous question: {chat["question"]}
Previous answer: {chat["answer"]}
"""

        search_question = f"""
Conversation History:
{history_context}

Current Question:
{question}

Find information relevant to the current question.
"""

    # Retrieve relevant chunks

    results = search_chunks(
        search_question,
        n_results=3,
        source=source
    )

    print("Retrieval distances:", results["distances"][0])

    print("\nRetrieved PDF Content:")

    for i, text in enumerate(results["documents"][0]):

        print(f"\nChunk {i + 1}:")
        print(text[:300])

    # Check retrieval confidence

    if (
        not results["documents"][0]
        or results["distances"][0][0] > 1.3
    ):

        return {
            "answer": "I could not find this information in the selected PDF.",
            "sources": []
        }

    # Prepare PDF context

    context = ""

    for i, text in enumerate(results["documents"][0]):

        page = results["metadatas"][0][i]["page"]

        context += f"\nPage {page}: {text}\n"

    # Check whether the user is asking for an example

    if "example" in question.lower():

        example_keywords = [
            "for example",
            "e.g.",
            "example:",
            "such as"
        ]

        has_example = any(
            keyword in context.lower()
            for keyword in example_keywords
        )

        if not has_example:

            sources = []

            for metadata in results["metadatas"][0]:

                page = metadata["page"]

                if page not in sources:
                    sources.append(page)

            return {
                "answer": (
                    "The selected PDF does not provide "
                    "a specific example for this topic."
                ),
                "sources": sources
            }

    # Prepare conversation messages

    messages = [
        {
            "role": "system",

            "content": """
You are DocuMind AI, an intelligent PDF assistant.

Follow these rules strictly:

1. Answer only using the provided PDF context.
2. Never use outside knowledge.
3. Do not invent facts, definitions, or examples.
4. If the answer is not available in the PDF context, say:
   I could not find this information in the selected PDF.
5. Understand follow-up questions using conversation history.
6. Keep answers simple and easy to understand.
7. Use headings and numbered points when appropriate.
8. Include all relevant points found in the PDF.
9. Do not mix different topics.
10. Do not repeat the same information unnecessarily.
11. If the PDF provides a list, preserve its original meaning.
12. Do not mix examples from different categories.
13. When explaining a specific type, include examples only
    from that type.
14. Do not introduce related concepts unless the PDF
    explicitly connects them to the requested topic.
15. Keep follow-up answers focused on the exact topic.
16. Never create numerical values that are not explicitly
    present in the PDF context.
17. Do not use hypothetical numbers in examples.
18. If an example requires a number that is unavailable,
    explain it without using a number.
19. Clearly distinguish PDF facts from your own explanations.
20. Treat the PDF context as the only source of factual information.
21. Never assume missing details.
22. Never create sample numbers to make an answer look realistic.
23. If the user asks for an example that is not available
    in the PDF, explain the concept without inventing an example.
24. If the answer cannot be supported by the retrieved context,
    say that the information is not available in the selected PDF.
25. When asked for an example, first check whether the
    retrieved PDF context contains an explicit example
    of the exact requested concept.
26. Do not convert a definition into an example.
27. Do not use examples belonging to another category.
28. If no explicit example is available, respond exactly:
    The selected PDF does not provide a specific example
    for this topic.
29. Never create a hypothetical project or scenario.
30. Only explain information directly supported by the PDF.
"""
        }
    ]

    # Add previous conversation

    for chat in chat_history[-6:]:

        messages.append({
            "role": "user",
            "content": chat["question"]
        })

        messages.append({
            "role": "assistant",
            "content": chat["answer"]
        })

    # Add current question and PDF context

    messages.append({
        "role": "user",

        "content": f"""
PDF Context:
{context}

Current Question:
{question}
"""
    })

    # Generate answer

    answer = generate_response(messages)

    # Validate numerical information

    answer = remove_unsupported_numbers(
        answer,
        context
    )

    # Collect source pages

    sources = []

    for metadata in results["metadatas"][0]:

        page = metadata["page"]

        if page not in sources:
            sources.append(page)

    return {
        "answer": answer,
        "sources": sources
    }


# ==========================================
# 4. SUMMARIZE THE PDF
# ==========================================

def summarize_document(document_text):

    messages = [
        {
            "role": "system",

            "content": """
Summarize the document in simple English.

Include:
1. Overview
2. Important concepts
3. Key points

Use only the information in the document.
"""
        },

        {
            "role": "user",
            "content": document_text
        }
    ]

    return generate_response(messages)


# ==========================================
# 5. GENERATE MCQ QUIZ
# ==========================================

def generate_quiz(document_text):

    messages = [
        {
            "role": "system",

            "content": """
Generate exactly 5 MCQs.

Return valid JSON in this format:

{
  "questions": [
    {
      "question": "Question text",
      "options": [
        "Option A",
        "Option B",
        "Option C",
        "Option D"
      ],
      "answer": "Option A",
      "explanation": "Short explanation"
    }
  ]
}

Rules:
1. Use only the provided document.
2. The answer must exactly match one option.
3. Do not invent facts.
"""
        },

        {
            "role": "user",
            "content": document_text[:6000]
        }
    ]

    return generate_response(
        messages,
        json_mode=True
    )
