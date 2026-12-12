import pytest

from ragagent.ingest import Chunk
from ragagent.retrieval import HybridRetriever, LSAEmbedder

TOY = [
    (
        "errors",
        "Handling Errors",
        "Raise HTTPException",
        "To return an HTTP error such as 404 Not Found, raise HTTPException with a status_code. "
        "The client receives a JSON body with the detail message.",
    ),
    (
        "cors",
        "CORS",
        "Use CORSMiddleware",
        "Cross-Origin Resource Sharing lets a frontend running on another origin call your API. "
        "Add CORSMiddleware with the list of allowed origins.",
    ),
    (
        "lifespan",
        "Lifespan Events",
        "Lifespan",
        "Use the lifespan parameter to run startup and shutdown logic, for example loading a machine "
        "learning model once before the application starts receiving requests.",
    ),
    (
        "files",
        "Request Files",
        "UploadFile",
        "Clients can upload files using UploadFile. Files are received as form data, so install python-multipart.",
    ),
    (
        "testing",
        "Testing",
        "TestClient",
        "Use TestClient to call your application in tests without running a server. Write test functions with pytest.",
    ),
    (
        "docker",
        "FastAPI in Containers - Docker",
        "Build a Docker Image",
        "Write a Dockerfile that installs the requirements, copies the app, and runs the server with uvicorn.",
    ),
]


@pytest.fixture(scope="session")
def toy_chunks() -> list[Chunk]:
    return [
        Chunk(f"{p}#{s.lower().replace(' ', '-')}-0", p, t, s, f"https://example.test/{p}/", txt)
        for p, t, s, txt in TOY
    ]


@pytest.fixture(scope="session")
def toy_retriever(toy_chunks) -> HybridRetriever:
    return HybridRetriever(toy_chunks, LSAEmbedder(dim=4))
