import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import api, { API } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import ChatPanel from "@/components/ChatPanel";
import SourcesPanel from "@/components/SourcesPanel";
import DocumentsPanel from "@/components/DocumentsPanel";
import DocumentDialog from "@/components/DocumentDialog";
import { toast } from "sonner";

export default function Dashboard() {
  const { user, logout } = useAuth();
  const [view, setView] = useState("chat");

  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [sources, setSources] = useState([]);
  const [streaming, setStreaming] = useState(false);

  const [documents, setDocuments] = useState([]);

  const [docOpen, setDocOpen] = useState(false);
  const [docLoading, setDocLoading] = useState(false);
  const [activeDoc, setActiveDoc] = useState(null);

  const convIdRef = useRef(null);

  const loadConversations = useCallback(async () => {
    try {
      const { data } = await api.get("/conversations");
      setConversations(data);
    } catch {}
  }, []);

  const loadDocuments = useCallback(async () => {
    try {
      const { data } = await api.get("/documents");
      setDocuments(data);
    } catch {}
  }, []);

  useEffect(() => {
    loadConversations();
    loadDocuments();
  }, [loadConversations, loadDocuments]);

  const newConversation = () => {
    setActiveConvId(null);
    convIdRef.current = null;
    setMessages([]);
    setSources([]);
    setView("chat");
  };

  const selectConversation = async (id) => {
    setView("chat");
    try {
      const { data } = await api.get(`/conversations/${id}`);
      setActiveConvId(id);
      convIdRef.current = id;
      setMessages(data.messages || []);
      const lastAssistant = [...(data.messages || [])].reverse().find((m) => m.role === "assistant");
      setSources(lastAssistant?.sources || []);
    } catch {
      toast.error("Impossible de charger la conversation.");
    }
  };

  const deleteConversation = async (id) => {
    try {
      await api.delete(`/conversations/${id}`);
      if (activeConvId === id) newConversation();
      loadConversations();
    } catch {
      toast.error("Suppression impossible.");
    }
  };

  const sendMessage = async (text) => {
    if (streaming) return;
    setView("chat");
    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
      { role: "assistant", content: "", sources: [], streaming: true },
    ]);
    setStreaming(true);
    setSources([]);

    try {
      const token = localStorage.getItem("worklaw_token");
      const res = await fetch(`${API}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify({ message: text, conversation_id: convIdRef.current }),
      });
      if (!res.ok || !res.body) throw new Error("stream");

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop();
        for (const part of parts) {
          const line = part.replace(/^data:\s?/, "").trim();
          if (!line) continue;
          let evt;
          try { evt = JSON.parse(line); } catch { continue; }

          if (evt.type === "meta") {
            if (!convIdRef.current) {
              convIdRef.current = evt.conversation_id;
              setActiveConvId(evt.conversation_id);
            }
            setSources(evt.sources || []);
            setMessages((prev) =>
              prev.map((m, i) =>
                i === prev.length - 1 && m.role === "assistant"
                  ? { ...m, sources: evt.sources || [] }
                  : m
              )
            );
          } else if (evt.type === "delta") {
            setMessages((prev) =>
              prev.map((m, i) =>
                i === prev.length - 1 && m.role === "assistant"
                  ? { ...m, content: m.content + evt.content }
                  : m
              )
            );
          } else if (evt.type === "error") {
            toast.error(evt.message || "Erreur de génération.");
          } else if (evt.type === "done") {
            setMessages((prev) =>
              prev.map((m, i) =>
                i === prev.length - 1 && m.role === "assistant"
                  ? { ...m, streaming: false }
                  : m
              )
            );
          }
        }
      }
      loadConversations();
    } catch (err) {
      toast.error("La connexion à l'assistant a échoué.");
      setMessages((prev) =>
        prev.map((m, i) =>
          i === prev.length - 1 && m.role === "assistant"
            ? { ...m, streaming: false, content: m.content || "Erreur lors de la génération." }
            : m
        )
      );
    } finally {
      setStreaming(false);
    }
  };

  const openDocument = async (docId) => {
    setDocOpen(true);
    setDocLoading(true);
    setActiveDoc(null);
    try {
      const { data } = await api.get(`/documents/${docId}`);
      setActiveDoc(data);
    } catch {
      toast.error("Document introuvable.");
      setDocOpen(false);
    } finally {
      setDocLoading(false);
    }
  };

  const handleCite = (n) => {
    const src = sources.find((s) => s.n === n);
    if (src) openDocument(src.document_id);
  };

  return (
    <div className="h-screen grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
      <div className="hidden lg:block lg:col-span-3 xl:col-span-2 h-full">
        <Sidebar
          view={view}
          setView={setView}
          conversations={conversations}
          activeConvId={activeConvId}
          onNewConversation={newConversation}
          onSelectConversation={selectConversation}
          onDeleteConversation={deleteConversation}
          user={user}
          onLogout={logout}
        />
      </div>

      {view === "chat" ? (
        <>
          <div className="lg:col-span-6 xl:col-span-7 h-full min-h-0">
            <ChatPanel messages={messages} streaming={streaming} onSend={sendMessage} onCite={handleCite} />
          </div>
          <div className="hidden lg:block lg:col-span-3 h-full min-h-0">
            <SourcesPanel sources={sources} onOpenDocument={openDocument} />
          </div>
        </>
      ) : (
        <div className="lg:col-span-9 xl:col-span-10 h-full min-h-0">
          <DocumentsPanel documents={documents} onChanged={loadDocuments} onOpenDocument={openDocument} />
        </div>
      )}

      <DocumentDialog open={docOpen} onOpenChange={setDocOpen} doc={activeDoc} loading={docLoading} />
    </div>
  );
}
