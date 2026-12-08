
from rag_pipeline import ask_question

question = "What is Software Engineering?"

answer = ask_question(question)

print("\nQuestion:", question)
print("\nAI Answer:")
print(answer)
