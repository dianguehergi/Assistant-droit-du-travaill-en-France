import { useRef, useState } from "react";
import api, { formatApiErrorDetail } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "sonner";
import {
  UploadCloudIcon, GlobeIcon, FileTextIcon, BookMarkedIcon, Trash2Icon, LoaderIcon,
} from "lucide-react";

const EMPTY_IMG =
  "https://images.unsplash.com/photo-1775163024488-e88e4a71179f?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1ODh8MHwxfHNlYXJjaHwyfHxwcm9mZXNzaW9uYWwlMjBkZXNrJTIwbGVnYWwlMjBkb2N1bWVudHN8ZW58MHx8fHwxNzg0ODAxMzE0fDA&ixlib=rb-4.1.0&q=85";

const TYPE_META = {
  seed: { icon: BookMarkedIcon, label: "Référence officielle", tone: "bg-citation-bg text-citation-text" },
  web: { icon: GlobeIcon, label: "Page web", tone: "bg-navy text-white" },
  upload: { icon: FileTextIcon, label: "Importé", tone: "bg-muted text-navy" },
};

export default function DocumentsPanel({ documents, onChanged, onOpenDocument }) {
  const fileRef = useRef(null);
  const [url, setUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [scraping, setScraping] = useState(false);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    const form = new FormData();
    form.append("file", file);
    try {
      const { data } = await api.post("/documents/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      toast.success(`« ${data.title} » ajouté (${data.chunk_count} extraits indexés).`);
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const handleScrape = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;
    setScraping(true);
    try {
      const { data } = await api.post("/documents/web", { url: url.trim() });
      toast.success(`« ${data.title} » récupéré (${data.chunk_count} extraits indexés).`);
      setUrl("");
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setScraping(false);
    }
  };

  const handleDelete = async (doc) => {
    try {
      await api.delete(`/documents/${doc.id}`);
      toast.success("Document supprimé.");
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    }
  };

  return (
    <div className="h-full flex flex-col bg-background">
      <div className="px-8 py-4 border-b border-border bg-card">
        <h2 className="font-serif text-xl font-semibold text-navy">Base documentaire</h2>
        <p className="text-sm text-muted-foreground mt-0.5">
          Alimentez la base : importez des PDF officiels ou récupérez une page d'un site gouvernemental.
        </p>
      </div>

      <ScrollArea className="flex-1">
        <div className="max-w-4xl mx-auto px-8 py-8 space-y-8">
          {/* Ingestion controls */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="border border-border rounded-sm bg-card p-5">
              <div className="flex items-center gap-2 mb-3">
                <UploadCloudIcon className="w-5 h-5 text-navy" aria-hidden="true" />
                <h3 className="font-serif text-lg font-semibold text-navy">Importer un document</h3>
              </div>
              <p className="text-sm text-muted-foreground mb-4">PDF ou fichier texte (.pdf, .txt, .md).</p>
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.txt,.md,.csv"
                onChange={handleUpload}
                className="hidden"
                data-testid="file-input"
              />
              <Button
                onClick={() => fileRef.current?.click()}
                disabled={uploading}
                className="bg-navy hover:bg-navy-hover text-white rounded-sm transition-colors gap-2"
                data-testid="upload-button"
              >
                {uploading ? <LoaderIcon className="w-4 h-4 animate-spin" /> : <UploadCloudIcon className="w-4 h-4" />}
                {uploading ? "Import en cours…" : "Choisir un fichier"}
              </Button>
            </div>

            <div className="border border-border rounded-sm bg-card p-5">
              <div className="flex items-center gap-2 mb-3">
                <GlobeIcon className="w-5 h-5 text-navy" aria-hidden="true" />
                <h3 className="font-serif text-lg font-semibold text-navy">Récupérer une page officielle</h3>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                legifrance.gouv.fr · service-public.fr · travail-emploi.gouv.fr
              </p>
              <form onSubmit={handleScrape} className="flex gap-2">
                <Input
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://www.service-public.fr/..."
                  className="rounded-sm"
                  data-testid="web-url-input"
                />
                <Button
                  type="submit"
                  disabled={scraping || !url.trim()}
                  className="bg-brandred hover:bg-brandred-hover text-white rounded-sm transition-colors shrink-0"
                  data-testid="scrape-button"
                >
                  {scraping ? <LoaderIcon className="w-4 h-4 animate-spin" /> : "Récupérer"}
                </Button>
              </form>
            </div>
          </div>

          {/* Documents list */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-serif text-lg font-semibold text-navy">
                Documents indexés
              </h3>
              <Badge className="bg-muted text-navy rounded-sm font-mono">{documents.length}</Badge>
            </div>

            {documents.length === 0 ? (
              <div className="text-center py-12 border border-dashed border-border rounded-sm">
                <img src={EMPTY_IMG} alt="Documents juridiques" className="w-40 h-28 object-cover rounded-sm mx-auto mb-4 opacity-90" />
                <p className="text-muted-foreground text-sm">Aucun document pour l'instant.</p>
              </div>
            ) : (
              <div className="space-y-2">
                {documents.map((doc) => {
                  const meta = TYPE_META[doc.source_type] || TYPE_META.upload;
                  const Icon = meta.icon;
                  return (
                    <div
                      key={doc.id}
                      className="group flex items-center gap-4 border border-border rounded-sm bg-card px-4 py-3 hover:border-navy hover:shadow-sm transition-colors"
                      data-testid={`document-row-${doc.id}`}
                    >
                      <div className="w-9 h-9 rounded-sm bg-muted flex items-center justify-center shrink-0">
                        <Icon className="w-4 h-4 text-navy" aria-hidden="true" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <button
                          onClick={() => onOpenDocument(doc.id)}
                          className="text-sm font-semibold text-navy hover:underline text-left truncate block w-full"
                          data-testid={`open-doc-${doc.id}`}
                        >
                          {doc.title}
                        </button>
                        <p className="text-xs text-muted-foreground truncate">
                          {doc.official_ref || doc.source_ref}
                        </p>
                      </div>
                      <Badge className={`rounded-sm font-mono text-[10px] ${meta.tone}`}>{meta.label}</Badge>
                      <span className="text-xs text-muted-foreground font-mono w-16 text-right hidden sm:block">
                        {doc.chunk_count} extr.
                      </span>
                      {doc.source_type !== "seed" && (
                        <button
                          onClick={() => handleDelete(doc)}
                          className="text-muted-foreground hover:text-brandred transition-colors"
                          data-testid={`delete-doc-${doc.id}`}
                          aria-label="Supprimer"
                        >
                          <Trash2Icon className="w-4 h-4" aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </ScrollArea>
    </div>
  );
}
