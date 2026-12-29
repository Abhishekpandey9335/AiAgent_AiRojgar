import { useCallback, useEffect, useRef, useState } from "react";
import { addLink, deleteChat, getChat, listChats, renameChat, sendChat, uploadFile } from "../services/api";
import { shrinkImage } from "../services/images";

const newId = () => globalThis.crypto?.randomUUID?.() ?? `s-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;

export function useChat() {
  const [chats, setChats] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(0);
  const [error, setError] = useState("");
  const [plugins, setPlugins] = useState({ jobs: true, knowledge: true });
  const session = useRef(newId());
  // Changes whenever the user switches chat, so late replies never land in the wrong one.
  const view = useRef(0);
  const working = useRef(false);

  const refresh = useCallback(() => listChats().then(setChats).catch((e) => setError(e.message)), []);
  useEffect(() => { refresh(); }, [refresh]);

  function clear() {
    view.current += 1;
    session.current = newId();
    setActiveId(null);
    setMessages([]);
    setFiles([]);
    setError("");
    setBusy(false);
    setLoading(false);
    setUploading(0);
    working.current = false;
  }

  async function open(id) {
    if (id === activeId) return;
    clear();
    const current = view.current;
    setActiveId(id);
    setLoading(true);
    try {
      const data = await getChat(id);
      if (current !== view.current) return;
      session.current = data.session_id || session.current;
      setMessages(data.messages);
      setFiles(data.files);
    } catch (e) {
      if (current === view.current) setError(e.message);
    }
    if (current === view.current) setLoading(false);
  }

  async function addAttachment(task) {
    const current = view.current;
    setError("");
    setUploading((n) => n + 1);
    try {
      const info = await task(session.current);
      if (current === view.current) setFiles((list) => [...list, { ...info, fresh: true }]);
    } catch (e) {
      if (current === view.current) setError(e.message);
    }
    if (current === view.current) setUploading((n) => n - 1);
  }

  const addFile = (file) =>
    addAttachment(async (id) => {
      const image = /^image\/(png|jpe?g|webp)$/.test(file.type);
      return uploadFile(image ? await shrinkImage(file) : file, id);
    });

  const addUrl = (url) => addAttachment((id) => addLink(url, id));

  async function send(text) {
    const message = text.trim();
    const fresh = files.filter((f) => f.fresh);
    if ((!message && !fresh.length) || working.current || uploading || loading) return false;
    working.current = true;
    const current = view.current;
    setBusy(true);
    setError("");
    setMessages((m) => [...m, { role: "user", text: message, files: fresh }]);
    setFiles((list) => list.map((f) => ({ ...f, fresh: false })));
    let answer;
    try {
      const data = await sendChat({
        message, plugins, conversation_id: activeId, session_id: session.current,
        files: files.map((f) => f.id), new_files: fresh.map((f) => f.id),
      });
      answer = { role: "bot", text: data.reply, jobs: data.jobs, sources: data.sources };
      if (current === view.current) setActiveId(data.conversation.id);
      refresh();
    } catch (e) {
      answer = { role: "bot", text: e.message, failed: true };
    }
    if (current === view.current) {
      setMessages((m) => [...m, answer]);
      working.current = false;
      setBusy(false);
    }
    return true;
  }

  async function rename(id, title) {
    try { await renameChat(id, title); refresh(); } catch (e) { setError(e.message); }
  }

  async function remove(id) {
    try {
      await deleteChat(id);
      if (id === activeId) clear();
      refresh();
    } catch (e) {
      setError(e.message);
    }
  }

  const removeFile = (id) => setFiles((list) => list.filter((f) => f.id !== id));

  return {
    chats, activeId, messages, files, busy, loading, uploading, error, plugins, setPlugins,
    addFile, addUrl, removeFile, send, open, rename, remove, refresh, newChat: clear,
  };
}
