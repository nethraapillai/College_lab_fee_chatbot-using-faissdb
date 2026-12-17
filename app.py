import os
from pathlib import Path
from typing import Any

from flask import Flask, current_app, jsonify, render_template, request, send_from_directory
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings


ROOT_DIR = Path(__file__).resolve().parent
INDEX_DIR = ROOT_DIR / "faiss_db"
PDF_DIR = ROOT_DIR / "pdfs"
MAX_MESSAGE_LENGTH = 2_000

ANSWER_PROMPT = ChatPromptTemplate.from_template(
    """You are a helpful college assistant. Answer using only the supplied context.
If the context does not contain the answer, say you could not find that information
in the available college circulars. Do not guess.

Context:
{context}

Question: {question}
"""
)


class CollegeAssistant:
    def __init__(self) -> None:
        embeddings = OllamaEmbeddings(model="nomic-embed-text")
        self.vector_store = FAISS.load_local(
            str(INDEX_DIR),
            embeddings,
            allow_dangerous_deserialization=True,
        )
        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 4})
        self.chain = ANSWER_PROMPT | ChatOllama(model="llama3.2", temperature=0) | StrOutputParser()

    def answer(self, message: str) -> dict[str, Any]:
        documents = self.retriever.invoke(message)
        context = "\n\n".join(document.page_content for document in documents)
        answer = self.chain.invoke({"context": context, "question": message})

        sources = []
        seen_sources = set()
        for document in documents:
            source = document.metadata.get("source")
            page = document.metadata.get("page")
            if source and page is not None and (source, page) not in seen_sources:
                seen_sources.add((source, page))
                sources.append({"file": source, "page": page})

        return {"answer": answer, "sources": sources}


def create_app(assistant: Any | None = None) -> Flask:
    app = Flask(__name__)
    college_assistant = assistant or CollegeAssistant()

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify(
            status="ready",
            indexed_chunks=college_assistant.vector_store.index.ntotal,
        )

    @app.post("/api/chat")
    def chat():
        if not request.is_json:
            return jsonify(error="Send a JSON object with a message field."), 415

        payload = request.get_json(silent=True)
        message = payload.get("message") if isinstance(payload, dict) else None
        if not isinstance(message, str) or not message.strip():
            return jsonify(error="Enter a message before sending."), 400
        if len(message) > MAX_MESSAGE_LENGTH:
            return jsonify(error=f"Messages must be {MAX_MESSAGE_LENGTH} characters or fewer."), 400

        result = college_assistant.answer(message.strip())
        return jsonify(result)

    @app.get("/documents/<path:filename>")
    def documents(filename: str):
        return send_from_directory(PDF_DIR, filename, mimetype="application/pdf")

    @app.errorhandler(500)
    def internal_error(error):
        current_app.logger.error("Request failed: %s", error)
        return jsonify(error="The assistant could not complete your request. Please try again."), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")))
