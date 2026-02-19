import { useState } from "react";
import { Plus, Settings, Trash2, MessageSquare, Edit2 } from "lucide-react";
import { useChats } from "../../hooks/useChats";
import { SettingsModal } from "../settings/SettingsModal";
import clsx from "clsx";

export function Sidebar() {
  const { chats, activeChatId, setActiveChatId, createChat, deleteChat, renameChat } =
    useChats();
  const [showSettings, setShowSettings] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");

  const handleRename = async (id: string) => {
    if (editTitle.trim()) {
      await renameChat(id, editTitle.trim());
    }
    setEditingId(null);
    setEditTitle("");
  };

  return (
    <>
      <aside className="w-64 bg-gray-900 border-r border-gray-700 flex flex-col h-full">
        {/* Header */}
        <div className="px-4 py-3 border-b border-gray-700">
          <div className="flex items-center justify-between">
            <h1 className="text-base font-bold text-gray-100">AI Analytics</h1>
            <button
              onClick={() => setShowSettings(true)}
              className="p-1.5 text-gray-400 hover:text-gray-200 hover:bg-gray-800 rounded-lg transition-colors"
              title="Settings"
            >
              <Settings size={16} />
            </button>
          </div>
          <button
            onClick={createChat}
            className="mt-2 w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm transition-colors"
          >
            <Plus size={16} />
            New Chat
          </button>
        </div>

        {/* Chat list */}
        <nav className="flex-1 overflow-y-auto py-2 px-2">
          {chats.length === 0 && (
            <p className="text-gray-600 text-xs text-center mt-4">No chats yet</p>
          )}
          {chats.map((chat) => (
            <div
              key={chat.id}
              onClick={() => setActiveChatId(chat.id)}
              className={clsx(
                "group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors text-sm mb-0.5",
                activeChatId === chat.id
                  ? "bg-gray-700 text-gray-100"
                  : "text-gray-400 hover:bg-gray-800 hover:text-gray-200"
              )}
            >
              <MessageSquare size={14} className="shrink-0" />

              {editingId === chat.id ? (
                <input
                  autoFocus
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  onBlur={() => handleRename(chat.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") handleRename(chat.id);
                    if (e.key === "Escape") setEditingId(null);
                  }}
                  onClick={(e) => e.stopPropagation()}
                  className="flex-1 bg-gray-600 rounded px-1 text-gray-100 text-sm focus:outline-none"
                />
              ) : (
                <span className="flex-1 truncate">{chat.title}</span>
              )}

              {/* Actions */}
              <div
                className="shrink-0 hidden group-hover:flex items-center gap-1"
                onClick={(e) => e.stopPropagation()}
              >
                <button
                  onClick={() => {
                    setEditingId(chat.id);
                    setEditTitle(chat.title);
                  }}
                  className="p-0.5 text-gray-500 hover:text-gray-300"
                  title="Rename"
                >
                  <Edit2 size={12} />
                </button>
                <button
                  onClick={() => deleteChat(chat.id)}
                  className="p-0.5 text-gray-500 hover:text-red-400"
                  title="Delete"
                >
                  <Trash2 size={12} />
                </button>
              </div>
            </div>
          ))}
        </nav>
      </aside>

      {showSettings && <SettingsModal onClose={() => setShowSettings(false)} />}
    </>
  );
}
