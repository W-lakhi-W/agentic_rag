from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException, status
from auth.models import User
from rag.models import Chat, Document
from rag.Ingesting.upload_pdf import upload_pdfs
from rag.Ingesting.loader import load_pdf
from rag.Ingesting.splitter import split_documents
from rag.query.create_chat import create_chat
from rag.query.save_message import save_message
from rag.query.retrive_chat_history import get_chat_history, get_chat_messages
from rag.llm import agent, extract_agent_response_content
from rag.vectordb import vector_db
from fastapi.responses import FileResponse


async def ingest_pdf(
    files: list[UploadFile],
    db: Session,
    current_user: User,
):
    documents = await upload_pdfs(files, db, current_user)

    try:
        all_chunks = []

        for document in documents["documents"]:
            file_path = document["file_path"]
            documents_content = load_pdf(file_path)
            chunks = split_documents(documents_content)

            for chunk in chunks:
                chunk.metadata.update(
                    {
                        "user_id": current_user.id,
                        "document_id": document["document_id"],
                        "filename": document["filename"],
                    }
                )
            all_chunks.extend(chunks)

        if all_chunks:
            vector_db.add_documents(all_chunks)
        db.commit()
        return {"message": "PDFs ingested and stored successfully."}
    except Exception:
        db.rollback()
        for document in documents["documents"]:
            from pathlib import Path
            Path(document["file_path"]).unlink(missing_ok=True)
            vector_db.delete(where={"document_id": document["document_id"]})
        raise


async def new_chat(
    title: str,
    db: Session,
    current_user: User,
):
    new_chat = create_chat(db, current_user.id, title)
    save_message(db, new_chat.id, "user", content=new_chat.title)
    chat_history = get_chat_history(db, new_chat.id, current_user.id)
    agent_response = await agent.ainvoke(
        {"messages": chat_history},
        context={"user_id": current_user.id},
    )
    response_content = extract_agent_response_content(agent_response)
    save_message(db, new_chat.id, "assistant", content=response_content)

    return {
            "message": {
                "role": "assistant",
                "content": response_content,
                "chat_id": new_chat.id
            }
        }


async def send_message(
    chat_id: int,
    message: str,
    db: Session,
    current_user: User,
):
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found.",
        )

    save_message(db, chat_id, "user", content=message)
    chat_history = get_chat_history(db, chat_id, current_user.id)
    agent_response = await agent.ainvoke(
        {"messages": chat_history},
        context={"user_id": current_user.id},
    )
    response_content = extract_agent_response_content(agent_response)
    save_message(db, chat_id, "assistant", content=response_content)

    return {
        "message": {
            "role": "assistant",
            "content": response_content,
        }
    }


async def get_chat(
    chat_id: int,
    db: Session,
    current_user: User,
):
    chat_history = get_chat_messages(db, chat_id, current_user.id)
    return {"chat_history": chat_history}


async def get_all_chats(
    db: Session,
    current_user: User,
):
    chats = db.query(Chat).filter(Chat.user_id == current_user.id).all()
    return {"chats": chats}


async def delete_chat(
    chat_id: int,
    db: Session,
    current_user: User,
):
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found.",
        )

    db.delete(chat)
    db.commit()
    return {"message": "Chat deleted successfully."}


async def delete_document(
    document_id: int,
    db: Session,
    current_user: User,
):
    # Assuming you have a Document model and a relationship with User
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    db.delete(document)
    db.commit()
    from pathlib import Path
    Path(document.file_path).unlink(missing_ok=True)
    vector_db.delete(where={"document_id": document_id})
    return {"message": "Document deleted successfully."}


async def get_all_documents(
    db: Session,
    current_user: User,
):
    documents = db.query(Document).filter(Document.user_id == current_user.id).all()
    return {"documents": documents}


async def view_document(
    document_id: int,
    db: Session,
    current_user: User,
):
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found or you do not have permission to view it.",
        )

    return FileResponse(
        path=document.file_path,
        media_type="application/pdf",
        filename=document.filename,
    )
