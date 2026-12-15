from mcp.server.mcpserver.prompts import base
from mcp.server.mcpserver import MCPServer
from mcp.types import Completion, PromptReference, ResourceTemplateReference
from pydantic import Field

mcp = MCPServer("DocumentMCP", description="Document Management MCP", log_level="ERROR")


docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}


@mcp.tool(
    name="read_doc_content",
    description="Read the content of a document and return it as a string"
)
def read_doc_content(
    doc_id: str = Field(description="The ID of the document to read")
):
    if doc_id not in docs:
        raise ValueError(f"Document with id '{doc_id}' not found")
    
    return docs[doc_id]


@mcp.tool(
    name="edit_document",
    description="Edit a document by replacing a string in the documents content with a new string."
)
def edit_document(
    doc_id: str = Field(description="Id of the document that will be edited"),
    old_str: str = Field(description="The text to replace. Must match exactly, including whitespace."),
    new_str: str = Field(description="The new text to insert in place of the old text.")
):
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")
    
    docs[doc_id] = docs[doc_id].replace(old_str, new_str)


@mcp.resource(
    "docs://documents",
    mime_type="application/json"
)
def list_docs() -> list[str]:
    return list(docs.keys())


@mcp.resource(
    "docs://documents/{doc_id}",
    mime_type="text/plain"
)
def doc(doc_id: str) -> str:
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    return docs[doc_id]


@mcp.prompt(
    name="format",
    description="Rewrites the contents of the documents in Markdown format."
)
def format_document(
        doc_id: str = Field(description="Id of the document to format") 
) -> list[base.Message]:
    prompt = f"""
Your goal is to reformat a document to be written with markdown syntax.

The id of the document you need to reformat is:
<document_id>
{doc_id}
</document_id>

Add in headers, bullet points, tables, etc as necessary. Feel free to add in structure.
Use the 'edit_document' tool to edit the document. After the document has been edited, respond with the final version of the doc. Don't explain your changes.
"""

    return [base.UserMessage(prompt)]

# TODO: Write a prompt to summarize a doc

@mcp.completion()
async def handle_completion(
    ref: PromptReference | ResourceTemplateReference, 
    argument, 
    context
) -> Completion | None:
    if isinstance(ref, PromptReference):
        if ref.name in ("format", "summarize"):
            if argument.name == "doc_id":
                matching_docs = [d for d in list_docs() if d.lower().startswith(argument.value.lower())]
                return Completion(
                    values=sorted(matching_docs),
                    total=len(matching_docs),
                    has_more=False,
                )
            
    return None

if __name__ == "__main__":
    mcp.run(transport="stdio")
