import { useEffect } from "react";
import { chatsApi } from "../api/chats";
import { useChatStore } from "../store/chatStore";

export function useChats() {
  const { chats, activeChatId, setChats, addChat, removeChat, updateChatTitle, setActiveChatId } =
    useChatStore();

  useEffect(() => {
    chatsApi.list().then(setChats).catch(console.error);
  }, []);

  const createChat = async () => {
    const chat = await chatsApi.create();
    addChat(chat);
    setActiveChatId(chat.id);
    return chat;
  };

  const deleteChat = async (id: string) => {
    await chatsApi.delete(id);
    removeChat(id);
  };

  const renameChat = async (id: string, title: string) => {
    await chatsApi.update(id, title);
    updateChatTitle(id, title);
  };

  return { chats, activeChatId, setActiveChatId, createChat, deleteChat, renameChat };
}
