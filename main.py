import http.server
import socketserver
import json
import time
import urllib.parse

PORT = 8080

# Simulated Vector Database & Knowledge Base for RAG (Retrieval-Augmented Generation)
KNOWLEDGE_BASE = [
    {
        "id": "doc-1",
        "content": "Spring Boot makes it easy to stand up production-ready applications with minimal configuration.",
        "source": "Spring Boot Official Guide"
    },
    {
        "id": "doc-2",
        "content": "RAG (Retrieval-Augmented Generation) combines external knowledge bases with LLMs to provide cited sources.",
        "source": "AI Architecture Handbook"
    },
    {
        "id": "doc-3",
        "content": "Streaming responses improve user experience by sending tokens incrementally via Server-Sent Events (SSE).",
        "source": "Modern Web Development Patterns"
    }
]

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Spring Boot RAG Chat Demo</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 700px; margin: 40px auto; padding: 20px; background: #f4f4f9; }
        .chat-box { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        #messages { height: 300px; overflow-y: auto; border: 1px solid #ddd; padding: 10px; margin-bottom: 10px; background: #fafafa; }
        .message { margin-bottom: 12px; line-height: 1.4; }
        .user { color: #0066cc; font-weight: bold; }
        .assistant { color: #2e7d32; }
        .sources { font-size: 0.85em; color: #555; background: #e8f5e9; padding: 4px 8px; border-radius: 4px; margin-top: 4px; display: inline-block; }
        input[type="text"] { width: 80%; padding: 8px; }
        button { padding: 8px 16px; }
    </style>
</head>
<body>
    <div class="chat-box">
        <h2>Spring Boot RAG Chat & Streaming Demo</h2>
        <div id="messages"></div>
        <input type="text" id="query" placeholder="Ask about Spring Boot, RAG, or Streaming..." onkeydown="if(event.key==='Enter') sendQuery()">
        <button onclick="sendQuery()">Send</button>
    </div>

    <script>
        async function sendQuery() {
            const input = document.getElementById('query');
            const messages = document.getElementById('messages');
            const query = input.value.trim();
            if (!query) return;

            messages.innerHTML += `<div class="message"><span class="user">You:</span> ${query}</div>`;
            input.value = '';
            messages.scrollTop = messages.scrollHeight;

            const assistantDiv = document.createElement('div');
            assistantDiv.className = 'message assistant';
            assistantDiv.innerHTML = '<span class="user">Assistant:</span> <span class="text"></span>';
            messages.appendChild(assistantDiv);
            const textSpan = assistantDiv.querySelector('.text');

            // Connect to SSE (Server-Sent Events) streaming endpoint
            const eventSource = new EventSource(`/stream?q=${encodeURIComponent(query)}`);
            
            let accumulatedText = '';
            let sources = [];

            eventSource.onmessage = function(event) {
                const data = JSON.parse(event.data);
                if (data.type === 'token') {
                    accumulatedText += data.content;
                    textSpan.textContent = accumulatedText;
                } else if (data.type === 'sources') {
                    sources = data.content;
                } else if (data.type === 'done') {
                    eventSource.close();
                    if (sources.length > 0) {
                        const sourceHtml = `<div class="sources"><strong>Sources:</strong> ${sources.join(', ')}</div>`;
                        assistantDiv.insertAdjacentHTML('beforeend', sourceHtml);
                    }
                }
                messages.scrollTop = messages.scrollHeight;
            };

            eventSource.onerror = function() {
                eventSource.close();
            };
        }
    </script>
</body>
</html>
"""

class RAGHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query_params = urllib.parse.parse_qs(parsed_url.query)

        if path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))

        elif path == "/stream":
            # Simulating Spring Boot SseEmitter endpoint for streaming RAG responses
            query = query_params.get("q", [""])[0].lower()
            
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            # RAG Retrieval Step: Find matching docs from knowledge base
            matched_docs = [doc for doc in KNOWLEDGE_BASE if any(word in doc["content"].lower() for word in query.split())]
            if not matched_docs:
                matched_docs = [KNOWLEDGE_BASE[0]] # fallback

            sources = [doc["source"] for doc in matched_docs]
            context = " ".join([doc["content"] for doc in matched_docs])

            # Simulated LLM response generation based on context
            response_text = f"Based on retrieved documents: {context} This answers your query regarding '{query}'."
            
            # Stream tokens one by one (Simulating LLM token generation)
            words = response_text.split()
            for word in words:
                payload = json.dumps({"type": "token", "content": word + " "})
                self.wfile.write(f"data: {payload}\n\n".encode("utf-8"))
                self.wfile.flush()
                time.sleep(0.08)

            # Send cited sources
            sources_payload = json.dumps({"type": "sources", "content": sources})
            self.wfile.write(f"data: {sources_payload}\n\n".encode("utf-8"))
            self.wfile.flush()

            # Send completion signal
            done_payload = json.dumps({"type": "done"})
            self.wfile.write(f"data: {done_payload}\n\n".encode("utf-8"))
            self.wfile.flush()
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == "__main__":
    with socketserver.TCPServer(("", PORT), RAGHandler) as httpd:
        print(f"Serving RAG Chat demo at http://localhost:{PORT}")
        httpd.serve_forever()
