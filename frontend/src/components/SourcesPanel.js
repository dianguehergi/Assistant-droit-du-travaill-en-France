import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { FileTextIcon, GlobeIcon, BookMarkedIcon, ExternalLinkIcon, LibraryIcon } from "lucide-react";

const TYPE_META = {
  seed: { icon: BookMarkedIcon, label: "Référence officielle" },
  web: { icon: GlobeIcon, label: "Page web officielle" },
  upload: { icon: FileTextIcon, label: "Document importé" },
};

export default function SourcesPanel({ sources, onOpenDocument }) {
  return (
    <aside className="h-full flex flex-col bg-card border-l border-border" data-testid="sources-panel">
      <div className="px-5 py-4 border-b border-border flex items-center gap-2">
        <LibraryIcon className="w-4 h-4 text-navy" aria-hidden="true" />
        <h3 className="font-serif text-lg font-semibold text-navy">Sources citées</h3>
        {sources.length > 0 && (
          <Badge className="ml-auto bg-navy text-white rounded-sm font-mono">{sources.length}</Badge>
        )}
      </div>

      <ScrollArea className="flex-1">
        <div className="p-4 space-y-3">
          {sources.length === 0 ? (
            <p className="text-sm text-muted-foreground px-1 py-6 leading-relaxed">
              Les documents officiels utilisés pour répondre apparaîtront ici, avec leurs références
              d'articles. Posez une question pour commencer.
            </p>
          ) : (
            sources.map((s) => {
              const meta = TYPE_META[s.source_type] || TYPE_META.upload;
              const Icon = meta.icon;
              return (
                <div
                  key={s.n}
                  className="border border-border rounded-sm p-3.5 hover:border-navy hover:shadow-sm transition-colors bg-card"
                  data-testid={`source-card-${s.n}`}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span className="inline-flex items-center justify-center w-5 h-5 rounded-sm bg-citation-bg text-citation-text text-xs font-mono font-medium shrink-0">
                      {s.n}
                    </span>
                    <span className="text-sm font-semibold text-navy leading-tight">{s.doc_title}</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-xs text-muted-foreground mb-2">
                    <Icon className="w-3 h-3" aria-hidden="true" />
                    <span>{meta.label}</span>
                  </div>
                  {s.official_ref && (
                    <p className="font-mono text-xs text-citation-text bg-citation-bg rounded-sm px-2 py-1 mb-2 inline-block">
                      {s.official_ref}
                    </p>
                  )}
                  <p className="text-xs text-muted-foreground leading-relaxed line-clamp-3">{s.snippet}…</p>
                  <div className="flex items-center gap-3 mt-3">
                    <button
                      onClick={() => onOpenDocument(s.document_id)}
                      className="text-xs font-medium text-citation-text hover:underline"
                      data-testid={`open-document-${s.n}`}
                    >
                      Lire le document
                    </button>
                    {s.source_ref?.startsWith("http") && (
                      <a
                        href={s.source_ref}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-navy transition-colors"
                      >
                        <ExternalLinkIcon className="w-3 h-3" aria-hidden="true" /> Site officiel
                      </a>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </ScrollArea>
    </aside>
  );
}
