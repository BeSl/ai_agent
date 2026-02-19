import { useChatStore } from "../../store/chatStore";
import { Sidebar } from "./Sidebar";
import { ChatWindow } from "../chat/ChatWindow";
import { MessageSquare } from "lucide-react";

export function AppShell() {
  const activeChatId = useChatStore((s) => s.activeChatId);

  return (
    <div className="flex h-screen bg-gray-950 text-gray-100 overflow-hidden">
      <Sidebar />
      <main className="flex-1 flex flex-col overflow-hidden">
        {activeChatId ? (
          <ChatWindow chatId={activeChatId} />
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-gray-600">
            <MessageSquare size={56} className="mb-4 opacity-30" />
            <h2 className="text-xl font-medium">AI Analytics Assistant</h2>
            <p className="text-sm mt-2 opacity-70">
              Create a new chat to get started
            </p>
          </div>
        )}
      </main>
    </div>
  );
}
