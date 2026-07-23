import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { ScaleIcon, SendIcon, SparklesIcon, AlertTriangleIcon } from "lucide-react";

const SUGGESTIONS = [
  "Combien de jours de congés payés par mois de travail ?",
  "Quelle est la durée maximale de la période d'essai en CDI ?",
  "Comment fonctionne une rupture conventionnelle ?",
  "Quel est le préavis en cas de licenciement ?",
];

function renderInline(text, onCite, keyPrefix) {
  // handles **bold** and [n] citations
  const tokens = text.split(/(\*\*[^*]+\*\*|\[\d+\])/g).filter(Boolean);
  return tokens.map((tok, i) => {
    const cite = tok.match(/^\[(\d+)\]$/);
    if (cite) {
      return (
        <button
          key={`${keyPrefix}-${i}`}
          onClick={() => onCite(parseInt(cite[1], 10))}
          className="inline-flex items-center justify-center align-super text-[10px] font-mono font-medium mx-0.5 px-1.5 py-0.5 rounded-sm bg-citation-bg text-citation-text hover:bg-citation-text hover:text-white transition-colors"
          data-testid={`citation-ref-${cite[1]}`}
        >
          {cite[1]}
        </button>
      );
    }
    const bold = tok.match(/^\*\*([^*]+)\*\*$/);
    if (bold) return <strong key={`${keyPrefix}-${i}`} className="font-semibold">{bold[1]}</strong>;
    return <span key={`${keyPrefix}-${i}`}>{tok}</span>;
  });
}

const isTableRow = (l) => /^\s*\|.*\|\s*$/.test(l.trim());
const isSeparator = (l) => /^\s*\|?[\s:|-]+\|?\s*$/.test(l.trim()) && l.includes("-");
function splitCells(line) {
  let t = line.trim();
  if (t.startsWith("|")) t = t.slice(1);
  if (t.endsWith("|")) t = t.slice(0, -1);
  return t.split("|").map((c) => c.trim());
}

function renderContent(content, onCite) {
  const lines = content.split("\n");
  const blocks = [];
  let list = [];
  const flushList = (k) => {
    if (list.length) {
      blocks.push(
        <ul key={`ul-${k}`} className="list-disc pl-5 space-y-1 my-2">
          {list.map((item, j) => <li key={j}>{renderInline(item, onCite, `li-${k}-${j}`)}</li>)}
        </ul>
      );
      list = [];
    }
  };

  let i = 0;
  while (i < lines.length) {
    const line = lines[i].trimEnd();

    // Markdown table
    if (isTableRow(line) && i + 1 < lines.length && isSeparator(lines[i + 1])) {
      flushList(i);
      const header = splitCells(line);
      let j = i + 2;
      const rows = [];
      while (j < lines.length && isTableRow(lines[j])) { rows.push(splitCells(lines[j])); j++; }
      blocks.push(
        <div key={`tbl-${i}`} className="my-3 overflow-x-auto border border-border rounded-sm">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="bg-secondary">
                {header.map((h, hi) => (
                  <th key={hi} className="text-left font-semibold text-navy px-3 py-2 border-b border-border">
                    {renderInline(h, onCite, `th-${i}-${hi}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri} className="border-b border-border last:border-0">
                  {r.map((c, ci) => (
                    <td key={ci} className="px-3 py-2 align-top text-navy">
                      {renderInline(c, onCite, `td-${i}-${ri}-${ci}`)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      i = j;
      continue;
    }

    const bullet = line.match(/^\s*[-*•]\s+(.*)/);
    const h3 = line.match(/^###\s+(.*)/);
    const h2 = line.match(/^##\s+(.*)/);
    const h1 = line.match(/^#\s+(.*)/);
    if (bullet) { list.push(bullet[1]); i++; continue; }
    flushList(i);
    if (h2 || h1) {
      blocks.push(<h3 key={i} className="font-serif text-xl font-semibold text-navy mt-4 mb-1">{renderInline((h2 || h1)[1], onCite, `h-${i}`)}</h3>);
    } else if (h3) {
      blocks.push(<h4 key={i} className="font-semibold text-navy mt-3 mb-1">{renderInline(h3[1], onCite, `h-${i}`)}</h4>);
    } else if (line.trim() === "") {
      blocks.push(<div key={i} className="h-2" />);
    } else {
      blocks.push(<p key={i} className="my-1">{renderInline(line, onCite, `p-${i}`)}</p>);
    }
    i++;
  }
  flushList("end");
  return blocks;
}

function MessageBubble({ msg, onCite }) {
  const isUser = msg.role === "user";
  return (
    <div className={`animate-fade-up ${isUser ? "flex justify-end" : ""}`} data-testid={`message-${msg.role}`}>
      {isUser ? (
        <div className="max-w-[80%] bg-navy text-white rounded-sm rounded-tr-none px-4 py-3 text-sm leading-relaxed">
          {msg.content}
        </div>
      ) : (
        <div className="flex gap-3 max-w-[92%]">
          <div className="w-8 h-8 rounded-sm bg-navy flex items-center justify-center shrink-0 mt-0.5">
            <ScaleIcon className="w-4 h-4 text-white" aria-hidden="true" />
          </div>
          <div className="flex-1">
            <p className="text-xs font-mono text-muted-foreground mb-1">WorkLaw AI</p>
            <div className="text-[15px] leading-relaxed text-navy">
              {renderContent(msg.content, onCite)}
              {msg.streaming && <span className="cursor-blink">▍</span>}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function ChatPanel({ messages, streaming, onSend, onCite }) {
  const [input, setInput] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    const el = scrollRef.current?.querySelector("[data-radix-scroll-area-viewport]");
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, streaming]);

  const submit = (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || streaming) return;
    onSend(text);
    setInput("");
  };

  const isEmpty = messages.length === 0;

  return (
    <div className="h-full flex flex-col bg-background">
      <div className="px-8 py-4 border-b border-border bg-card flex items-center gap-2">
        <SparklesIcon className="w-4 h-4 text-brandred" aria-hidden="true" />
        <h2 className="font-serif text-xl font-semibold text-navy">Assistant droit du travail</h2>
      </div>

      <ScrollArea className="flex-1 chat-scroll" ref={scrollRef}>
        <div className="max-w-3xl mx-auto px-8 py-8 space-y-7">
          {isEmpty ? (
            <div className="pt-6" data-testid="chat-empty-state">
              <div className="w-12 h-12 rounded-sm bg-navy flex items-center justify-center mb-5">
                <ScaleIcon className="w-6 h-6 text-white" aria-hidden="true" />
              </div>
              <h3 className="font-serif text-3xl font-semibold text-navy leading-tight">
                Posez votre question<br />en droit du travail français.
              </h3>
              <p className="text-muted-foreground mt-3 text-sm max-w-lg">
                Les réponses s'appuient exclusivement sur des documents officiels (Code du travail,
                service-public.fr) et citent précisément leurs sources.
              </p>
              <div className="grid sm:grid-cols-2 gap-3 mt-8">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => onSend(s)}
                    className="text-left text-sm border border-border bg-card rounded-sm px-4 py-3 hover:border-navy hover:shadow-sm transition-colors text-navy"
                    data-testid="suggestion-chip"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, i) => <MessageBubble key={i} msg={m} onCite={onCite} />)
          )}
        </div>
      </ScrollArea>

      <div className="border-t border-border bg-card px-8 py-4">
        <form onSubmit={submit} className="max-w-3xl mx-auto" data-testid="chat-form">
          <div className="flex items-end gap-2 border border-border rounded-sm bg-background focus-within:ring-2 focus-within:ring-ring focus-within:border-navy transition-colors px-3 py-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) submit(e); }}
              rows={1}
              placeholder="Ex : Quelle est la durée du préavis de démission ?"
              className="flex-1 resize-none bg-transparent outline-none text-sm py-1.5 max-h-32 text-navy"
              data-testid="chat-input"
            />
            <Button
              type="submit"
              disabled={streaming || !input.trim()}
              className="bg-brandred hover:bg-brandred-hover text-white rounded-sm h-9 w-9 p-0 shrink-0 transition-colors"
              data-testid="chat-send-button"
            >
              <SendIcon className="w-4 h-4" aria-hidden="true" />
            </Button>
          </div>
          <p className="flex items-center gap-1.5 text-xs text-muted-foreground mt-2">
            <AlertTriangleIcon className="w-3 h-3" aria-hidden="true" />
            Outil d'information — ne remplace pas un conseil juridique professionnel.
          </p>
        </form>
      </div>
    </div>
  );
}
