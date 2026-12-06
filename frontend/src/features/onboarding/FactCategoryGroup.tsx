import { Check, Pencil, Plus, RotateCcw, Trash2, X } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import type { FactItem } from "@/types/api";

interface FactCategoryGroupProps {
  title: string;
  section: "fromResume" | "fromAnswers";
  category: string;
  items: FactItem[];
  placeholder?: string;
  onAdd: (section: "fromResume" | "fromAnswers", category: string, text: string) => void;
  onUpdate: (factId: string, patch: { text?: string; removed?: boolean }) => void;
}

function sourceLabel(source: FactItem["source"]): string {
  if (source === "resume") return "CV";
  if (source === "answers") return "Answers";
  return "Added";
}

export function FactCategoryGroup({
  title,
  section,
  category,
  items,
  placeholder = "Add a verifiable fact...",
  onAdd,
  onUpdate,
}: FactCategoryGroupProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editText, setEditText] = useState("");
  const [adding, setAdding] = useState(false);
  const [newText, setNewText] = useState("");

  const handleSaveEdit = (factId: string) => {
    const trimmed = editText.trim();
    if (!trimmed) return;
    onUpdate(factId, { text: trimmed });
    setEditingId(null);
  };

  const handleAdd = () => {
    const trimmed = newText.trim();
    if (!trimmed) return;
    onAdd(section, category, trimmed);
    setNewText("");
    setAdding(false);
  };

  return (
    <div className="space-y-2 border-b border-slate-100 pb-4 last:border-b-0 last:pb-0">
      <div className="flex items-center justify-between">
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          {title}
        </h4>
        <button
          type="button"
          onClick={() => setAdding((v) => !v)}
          className="inline-flex items-center gap-1 text-xs font-medium text-teal-700 hover:text-teal-800 cursor-pointer"
        >
          <Plus className="h-3.5 w-3.5" />
          Add
        </button>
      </div>

      {items.length === 0 && !adding ? (
        <p className="text-xs italic text-slate-400">None recorded yet.</p>
      ) : (
        <ul className="space-y-1.5">
          {items.map((item) => {
            const isEditing = editingId === item.id;
            return (
              <li
                key={item.id}
                className={cn(
                  "flex items-start justify-between gap-2 rounded-lg border px-3 py-2 text-sm transition-colors",
                  item.removed
                    ? "border-slate-100 bg-slate-50 text-slate-400"
                    : "border-slate-200 bg-white text-slate-800"
                )}
              >
                {isEditing ? (
                  <div className="flex flex-1 items-center gap-1.5">
                    <Input
                      value={editText}
                      onChange={(e) => setEditText(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") handleSaveEdit(item.id);
                        if (e.key === "Escape") setEditingId(null);
                      }}
                      className="h-8 text-xs"
                      autoFocus
                    />
                    <Button
                      size="sm"
                      type="button"
                      onClick={() => handleSaveEdit(item.id)}
                      aria-label="Save fact"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      type="button"
                      onClick={() => setEditingId(null)}
                      aria-label="Cancel edit"
                    >
                      <X className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                ) : (
                  <>
                    <div className="min-w-0 flex-1">
                      <span className={cn("break-words", item.removed && "line-through")}>
                        {item.text}
                      </span>
                      <span className="ml-2 inline-block align-middle">
                        <Badge
                          variant={item.source === "user_added" ? "indigo" : "neutral"}
                          className="px-1.5 py-0 text-[10px]"
                        >
                          {sourceLabel(item.source)}
                        </Badge>
                      </span>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      {!item.removed && (
                        <button
                          type="button"
                          onClick={() => {
                            setEditingId(item.id);
                            setEditText(item.text);
                          }}
                          title="Edit fact"
                          className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => onUpdate(item.id, { removed: !item.removed })}
                        title={item.removed ? "Restore fact" : "Remove fact"}
                        className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-rose-600 cursor-pointer"
                      >
                        {item.removed ? (
                          <RotateCcw className="h-3.5 w-3.5 text-teal-700" />
                        ) : (
                          <Trash2 className="h-3.5 w-3.5" />
                        )}
                      </button>
                    </div>
                  </>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {adding && (
        <div className="flex items-center gap-2 pt-1">
          <Input
            value={newText}
            onChange={(e) => setNewText(e.target.value)}
            placeholder={placeholder}
            onKeyDown={(e) => {
              if (e.key === "Enter") handleAdd();
              if (e.key === "Escape") setAdding(false);
            }}
            className="h-8 text-xs"
            autoFocus
          />
          <Button size="sm" type="button" onClick={handleAdd}>
            Save
          </Button>
          <Button
            size="sm"
            variant="ghost"
            type="button"
            onClick={() => setAdding(false)}
          >
            Cancel
          </Button>
        </div>
      )}
    </div>
  );
}
