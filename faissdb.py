import os, time
from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import FAISS

start = time.time()

# STEP 1: Read every page of every PDF
docs = []
for file in os.listdir("pdfs"):
    if file.endswith(".pdf"):
        for i, page in enumerate(PdfReader(f"pdfs/{file}").pages):
            docs.append(Document(page_content=page.extract_text() or "",
                                 metadata={"source": file, "page": i + 1}))
print("Pages loaded:", len(docs))

# STEP 2: Split into chunks
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
chunks = splitter.split_documents(docs)
print("Chunks:", len(chunks))

# STEP 3: Embed in small batches
embeddings = OllamaEmbeddings(model="nomic-embed-text")
batch_size = 50

# The first batch creates the FAISS index
db = FAISS.from_documents(chunks[:batch_size], embeddings)
print(f"Saved {min(batch_size, len(chunks))} / {len(chunks)} chunks")

# The other batches are added to it
for i in range(batch_size, len(chunks), batch_size):
    db.add_documents(chunks[i:i + batch_size])
    print(f"Saved {min(i + batch_size, len(chunks))} / {len(chunks)} chunks")

# STEP 4: Save to disk (FAISS keeps everything in memory until you save)
db.save_local("faiss_db")
print(f"Done in {time.time() - start:.0f} seconds")


################################# New File ################################# 


from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# STEP 1: Load the saved FAISS index (same embedding model as build_faiss.py)
embeddings = OllamaEmbeddings(model="nomic-embed-text")
db = FAISS.load_local("faiss_db", embeddings,
                      allow_dangerous_deserialization=True)
retriever = db.as_retriever(search_kwargs={"k": 4})
print("Chunks in database:", db.index.ntotal)

# STEP 2: The LLM and the prompt
llm = ChatOllama(model="llama3.2", temperature=0)

prompt = ChatPromptTemplate.from_template("""
You are a helpful college assistant.
Answer ONLY using the context below.
If the answer is not in the context, say "I don't know".

Context:
{context}

Question: {question}
""")

chain = prompt | llm | StrOutputParser()

# STEP 3: Chat loop
print("\nCollege chatbot ready! Type 'exit' to stop.\n")

while True:
    question = input("You: ")
    if question.lower() in ["exit", "quit", "bye"]:
        print("Bot: Goodbye!")
        break

    docs = retriever.invoke(question)
    context = "\n\n".join(d.page_content for d in docs)

    answer = chain.invoke({"context": context, "question": question})
    print("Bot:", answer)

    print("Sources:", ", ".join(f"{d.metadata['source']} (page {d.metadata['page']})" for d in docs))
    print()