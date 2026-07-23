import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { ExternalLinkIcon } from "lucide-react";

export default function DocumentDialog({ open, onOpenChange, doc, loading }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl bg-card p-0 gap-0 rounded-sm" data-testid="document-dialog">
        <DialogHeader className="px-6 pt-6 pb-4 border-b border-border">
          <DialogTitle className="font-serif text-2xl text-navy pr-6">
            {loading ? "Chargement…" : doc?.title}
          </DialogTitle>
          <DialogDescription className="sr-only">
            Contenu intégral du document juridique et sa source officielle.
          </DialogDescription>
          {doc && (
            <div className="flex flex-wrap items-center gap-2 mt-2">
              {doc.official_ref && (
                <Badge className="bg-citation-bg text-citation-text rounded-sm font-mono text-xs">
                  {doc.official_ref}
                </Badge>
              )}
              {doc.source_ref?.startsWith("http") && (
                <a
                  href={doc.source_ref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs text-citation-text hover:underline"
                >
                  <ExternalLinkIcon className="w-3 h-3" aria-hidden="true" /> Consulter la source officielle
                </a>
              )}
            </div>
          )}
        </DialogHeader>
        <ScrollArea className="max-h-[60vh]">
          <div className="px-6 py-5 space-y-4">
            {doc?.chunks?.map((c) => (
              <p key={c.id} className="text-[15px] leading-relaxed text-navy whitespace-pre-wrap">
                {c.text}
              </p>
            ))}
          </div>
        </ScrollArea>
      </DialogContent>
    </Dialog>
  );
}
