import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  ScaleIcon, PlusIcon, MessageSquareIcon, LibraryIcon,
  Trash2Icon, LogOutIcon, UserIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";

export default function Sidebar({
  view, setView, conversations, activeConvId,
  onNewConversation, onSelectConversation, onDeleteConversation,
  user, onLogout,
}) {
  return (
    <aside className="h-full flex flex-col bg-navy text-white/90" data-testid="sidebar">
      <div className="p-5 flex items-center gap-2.5 border-b border-white/10">
        <ScaleIcon className="w-6 h-6 text-white" aria-hidden="true" />
        <span className="font-serif text-xl font-semibold tracking-tight text-white">WorkLaw AI</span>
      </div>

      <div className="p-4 space-y-2">
        <Button
          onClick={onNewConversation}
          className="w-full justify-start gap-2 bg-brandred hover:bg-brandred-hover text-white rounded-sm h-10 transition-colors"
          data-testid="new-conversation-button"
        >
          <PlusIcon className="w-4 h-4" aria-hidden="true" />
          Nouvelle question
        </Button>

        <div className="grid grid-cols-2 gap-2 pt-1">
          <button
            onClick={() => setView("chat")}
            className={cn(
              "flex items-center justify-center gap-1.5 h-9 rounded-sm text-sm transition-colors",
              view === "chat" ? "bg-white/15 text-white" : "text-white/60 hover:bg-white/10"
            )}
            data-testid="nav-chat"
          >
            <MessageSquareIcon className="w-4 h-4" aria-hidden="true" /> Assistant
          </button>
          <button
            onClick={() => setView("documents")}
            className={cn(
              "flex items-center justify-center gap-1.5 h-9 rounded-sm text-sm transition-colors",
              view === "documents" ? "bg-white/15 text-white" : "text-white/60 hover:bg-white/10"
            )}
            data-testid="nav-documents"
          >
            <LibraryIcon className="w-4 h-4" aria-hidden="true" /> Sources
          </button>
        </div>
      </div>

      <div className="px-5 pb-2 text-xs uppercase tracking-widest text-white/40 font-mono">
        Historique
      </div>
      <ScrollArea className="flex-1 px-3">
        <div className="space-y-1 pb-4">
          {conversations.length === 0 && (
            <p className="text-white/40 text-sm px-2 py-4">Aucune conversation pour l'instant.</p>
          )}
          {conversations.map((c) => (
            <div
              key={c.id}
              className={cn(
                "group flex items-center gap-2 rounded-sm px-2.5 py-2 cursor-pointer transition-colors",
                activeConvId === c.id ? "bg-white/15" : "hover:bg-white/10"
              )}
              onClick={() => onSelectConversation(c.id)}
              data-testid={`conversation-item-${c.id}`}
            >
              <MessageSquareIcon className="w-4 h-4 shrink-0 text-white/50" aria-hidden="true" />
              <span className="flex-1 truncate text-sm text-white/80">{c.title}</span>
              <button
                onClick={(e) => { e.stopPropagation(); onDeleteConversation(c.id); }}
                className="opacity-0 group-hover:opacity-100 text-white/40 hover:text-brandred transition-colors"
                data-testid={`delete-conversation-${c.id}`}
                aria-label="Supprimer la conversation"
              >
                <Trash2Icon className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>
          ))}
        </div>
      </ScrollArea>

      <div className="border-t border-white/10 p-4 flex items-center gap-3">
        <div className="w-9 h-9 rounded-sm bg-white/10 flex items-center justify-center shrink-0">
          <UserIcon className="w-4 h-4 text-white/70" aria-hidden="true" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm text-white truncate" data-testid="sidebar-user-name">{user?.name}</p>
          <p className="text-xs text-white/40 truncate">{user?.email}</p>
        </div>
        <button
          onClick={onLogout}
          className="text-white/50 hover:text-white transition-colors"
          data-testid="logout-button"
          aria-label="Se déconnecter"
        >
          <LogOutIcon className="w-4 h-4" aria-hidden="true" />
        </button>
      </div>
    </aside>
  );
}
