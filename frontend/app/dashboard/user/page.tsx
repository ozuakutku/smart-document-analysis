"use client";

import React, { useEffect, useState, useRef } from "react";
import { useRouter } from "next/navigation";
import {
    LogOut,
    MessageSquare,
    Plus,
    Send,
    Trash2,
    Menu,
    X,
    Paperclip,
    FileUp,
    Image as ImageIcon,
    FileText,
    Loader2,
    Search,
    Brain,
    Shield,
    Clock,
    CheckCircle2,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { me } from "@/lib/api";
import { User, Doc } from "@/lib/types";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// Chat types
interface ChatSession {
    id: number;
    title: string;
    created_at: string;
    updated_at: string;
    message_count: number;
    last_message: string | null;
}

interface ChatMessage {
    id: number;
    role: "user" | "assistant";
    content: string;
    sources: string[];
    created_at: string;
}

export default function UserDashboard() {
    const [user, setUser] = useState<User | null>(null);
    const [sessions, setSessions] = useState<ChatSession[]>([]);
    const [documents, setDocuments] = useState<Doc[]>([]);
    const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [sidebarOpen, setSidebarOpen] = useState(true);
    const [token, setToken] = useState<string | null>(null);

    const router = useRouter();
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        const tkn = localStorage.getItem("token");
        if (!tkn) {
            router.push("/");
            return;
        }
        setToken(tkn);

        // Fetch user data
        me(tkn)
            .then((u) => {
                if (u.role !== "user") {
                    router.push("/dashboard/admin");
                } else {
                    setUser(u);
                    loadSessions(tkn);
                    loadDocuments(tkn);
                }
            })
            .catch(() => {
                localStorage.removeItem("token");
                router.push("/");
            });
    }, [router]);

    // Periodically refresh documents if any are processing
    useEffect(() => {
        if (!token) return;
        const hasProcessing = documents.some(d => d.status === "processing");
        if (hasProcessing) {
            const interval = setInterval(() => loadDocuments(token), 3000);
            return () => clearInterval(interval);
        }
    }, [documents, token]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages]);

    async function loadSessions(tkn: string) {
        try {
            const res = await fetch("http://localhost:8000/api/v1/chat/sessions", {
                headers: { Authorization: `Bearer ${tkn}` },
            });
            const data = await res.json();
            setSessions(data);
        } catch (err) {
            console.error("Error loading sessions:", err);
        }
    }

    async function loadDocuments(tkn: string) {
        try {
            const res = await fetch("http://localhost:8000/api/v1/documents", {
                headers: { Authorization: `Bearer ${tkn}` },
            });
            const data = await res.json();
            setDocuments(data);
        } catch (err) {
            console.error("Error loading documents:", err);
        }
    }

    async function createNewSession() {
        if (!token) return;
        try {
            const res = await fetch("http://localhost:8000/api/v1/chat/sessions", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    Authorization: `Bearer ${token}`,
                },
                body: JSON.stringify({ title: "Yeni Sohbet" }),
            });
            const newSession = await res.json();
            setSessions([newSession, ...sessions]);
            setCurrentSession(newSession);
            setMessages([]);
        } catch (err) {
            console.error("Error creating session:", err);
        }
    }

    async function loadMessages(sessionId: number) {
        if (!token) return;
        try {
            const res = await fetch(
                `http://localhost:8000/api/v1/chat/sessions/${sessionId}/messages`,
                {
                    headers: { Authorization: `Bearer ${token}` },
                }
            );
            const data = await res.json();
            setMessages(data);
        } catch (err) {
            console.error("Error loading messages:", err);
        }
    }

    async function sendMessage() {
        if (!token || !input.trim() || !currentSession) return;

        setLoading(true);
        const userInput = input;
        setInput("");

        // Kullanıcı mesajını hemen ekle
        const userMessage: ChatMessage = {
            id: Date.now(),
            role: "user",
            content: userInput,
            sources: [],
            created_at: new Date().toISOString(),
        };

        // AI mesajı placeholder (streaming sırasında güncellenecek)
        const aiMessage: ChatMessage = {
            id: Date.now() + 1,
            role: "assistant",
            content: "",
            sources: [],
            created_at: new Date().toISOString(),
        };

        setMessages([...messages, userMessage, aiMessage]);

        try {
            // SSE Streaming
            const response = await fetch(
                `http://localhost:8000/api/v1/chat/stream`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Authorization: `Bearer ${token}`,
                    },
                    body: JSON.stringify({
                        question: userInput,
                        document_ids: null,
                        session_id: currentSession.id,
                    }),
                }
            );

            if (!response.ok) throw new Error("Failed to send message");

            const reader = response.body?.getReader();
            const decoder = new TextDecoder();

            let aiContent = "";
            let aiSources: string[] = [];

            while (reader) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value);
                const lines = chunk.split("\n");

                for (const line of lines) {
                    if (line.startsWith("data: ")) {
                        const jsonStr = line.substring(6);
                        try {
                            const event = JSON.parse(jsonStr);

                            if (event.type === "token") {
                                aiContent += event.data;
                                setMessages((prev) => {
                                    const updated = [...prev];
                                    const lastMsg = updated[updated.length - 1];
                                    if (lastMsg.role === "assistant") {
                                        lastMsg.content = aiContent;
                                    }
                                    return updated;
                                });
                            } else if (event.type === "sources") {
                                aiSources = event.data;
                                setMessages((prev) => {
                                    const updated = [...prev];
                                    const lastMsg = updated[updated.length - 1];
                                    if (lastMsg.role === "assistant") {
                                        lastMsg.sources = aiSources;
                                    }
                                    return updated;
                                });
                            } else if (event.type === "error") {
                                console.error("Stream error:", event.data);
                                aiContent = "Hata: " + event.data;
                                setMessages((prev) => {
                                    const updated = [...prev];
                                    const lastMsg = updated[updated.length - 1];
                                    if (lastMsg.role === "assistant") {
                                        lastMsg.content = aiContent;
                                    }
                                    return updated;
                                });
                            }
                        } catch (e) {
                            console.error("JSON parse error:", e);
                        }
                    }
                }
            }

            await loadSessions(token); // Refresh sessions list (title might have changed)
        } catch (err) {
            console.error("Error sending message:", err);
            setMessages((prev) => {
                const updated = [...prev];
                const lastMsg = updated[updated.length - 1];
                if (lastMsg.role === "assistant") {
                    lastMsg.content = "Hata: Mesaj gönderilemedi";
                }
                return updated;
            });
        } finally {
            setLoading(false);
        }
    }

    async function deleteSession(sessionId: number) {
        if (!token) return;
        try {
            const res = await fetch(
                `http://localhost:8000/api/v1/chat/sessions/${sessionId}`,
                {
                    method: "DELETE",
                    headers: { Authorization: `Bearer ${token}` },
                }
            );
            if (!res.ok) throw new Error("Failed to delete session");

            setSessions(sessions.filter((s) => s.id !== sessionId));
            if (currentSession?.id === sessionId) {
                setCurrentSession(null);
                setMessages([]);
            }
        } catch (err) {
            console.error("Error deleting session:", err);
        }
    }

    async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
        const file = e.target.files?.[0];
        if (!file || !token || !currentSession) return;

        // Check file types (PDF, PNG, JPG, JPEG)
        const allowedTypes = ["application/pdf", "image/png", "image/jpeg", "image/jpg"];
        if (!allowedTypes.includes(file.type)) {
            alert("Sadece PDF, PNG veya JPG dosyaları yükleyebilirsiniz.");
            return;
        }

        setUploading(true);
        const formData = new FormData();
        formData.append("file", file);
        formData.append("use_advanced_parsing", "true");

        const isImage = file.type.startsWith("image/");
        const fileIcon = isImage ? "🖼️" : "📄";

        try {
            const res = await fetch(`http://localhost:8000/api/v1/documents/upload?use_advanced_parsing=true&session_id=${currentSession.id}`, {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${token}`,
                },
                body: formData,
            });

            if (!res.ok) throw new Error("Yükleme başarısız");

            // Başarılı yükleme bildirimi
            const aiMessage: ChatMessage = {
                id: Date.now(),
                role: "assistant",
                content: `${fileIcon} **"${file.name}"** başarıyla yüklendi.\n${isImage ? "Görsel OCR ve Vision AI ile analiz edildi." : "Belge layout-aware parser ile işlendi."}\n\nArtık bu dosya içeriği hakkında sorular sorabilirsiniz.`,
                sources: [file.name],
                created_at: new Date().toISOString(),
            };
            setMessages((prev) => [...prev, aiMessage]);

            await loadDocuments(token);
        } catch (err) {
            console.error("Yükleme hatası:", err);
            alert("Dosya yüklenirken bir hata oluştu.");
        } finally {
            setUploading(false);
            if (fileInputRef.current) fileInputRef.current.value = "";
        }
    }

    function logout() {
        localStorage.removeItem("token");
        router.push("/");
    }

    if (!user) {
        return (
            <main className="grid-overlay flex min-h-screen items-center justify-center">
                <div className="flex flex-col items-center gap-4">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    <div className="text-lg text-primary font-bold">Oturum Açılıyor...</div>
                </div>
            </main>
        );
    }

    return (
        <div className="grid-overlay flex h-screen overflow-hidden">
            {/* Sidebar */}
            <aside
                className={`${sidebarOpen ? "w-80" : "w-0"
                    } flex flex-col border-r bg-slate-50/80 backdrop-blur-2xl transition-all duration-300 ease-in-out z-20 overflow-hidden`}
            >
                <div className="flex flex-1 flex-col overflow-hidden">
                    <div className="p-5">
                        <div className="flex items-center gap-3 mb-8">
                            <img src="/logo.png" alt="TUSAŞ Logo" className="h-8 w-auto object-contain" />
                            <div className="h-6 w-px bg-slate-200" />
                            <div>
                                <h1 className="text-sm font-black tracking-tight text-slate-800">TUSAŞ <span className="text-primary">Vision</span></h1>
                                <p className="text-[8px] font-black uppercase tracking-widest text-slate-400">Analiz Paneli</p>
                            </div>
                        </div>

                        <div className="flex items-center justify-between mb-6">
                            <div className="flex flex-col">
                                <h2 className="text-[10px] font-black tracking-[0.2em] text-primary/60 uppercase">Yönetim</h2>
                                <h3 className="text-xl font-black text-slate-800 tracking-tight">Sohbet Geçmişi</h3>
                            </div>
                            <Button variant="ghost" size="icon" onClick={() => setSidebarOpen(false)} className="hover:bg-primary/10 rounded-xl h-8 w-8 p-0">
                                <X size={18} />
                            </Button>
                        </div>
                        <Button
                            onClick={createNewSession}
                            className="w-full justify-start gap-3 shadow-lg shadow-primary/15 hover:scale-[1.02] transition-transform font-semibold h-11"
                        >
                            <Plus size={18} className="stroke-[3px]" />
                            Yeni Oturum Başlat
                        </Button>
                    </div>

                    <Tabs defaultValue="chats" className="flex flex-1 flex-col overflow-hidden">
                        <div className="px-5">
                            <TabsList className="w-full h-11 p-1 bg-slate-200/50 border border-slate-300/30">
                                <TabsTrigger value="chats" className="flex-1 gap-2 rounded-md data-[state=active]:bg-white data-[state=active]:shadow-sm">
                                    <MessageSquare size={14} /> Sohbetler
                                </TabsTrigger>
                                <TabsTrigger value="docs" className="flex-1 gap-2 rounded-md data-[state=active]:bg-white data-[state=active]:shadow-sm">
                                    <FileUp size={14} /> Belgeler
                                </TabsTrigger>
                            </TabsList>
                        </div>

                        <TabsContent value="chats" className="m-0 flex-1 overflow-y-auto px-5 py-6">
                            <div className="space-y-2.5">
                                {sessions.length === 0 ? (
                                    <p className="py-12 text-center text-xs text-muted-foreground/60 italic">
                                        Henüz aktif bir sohbet bulunmuyor.
                                    </p>
                                ) : (
                                    sessions.map((s) => (
                                        <button
                                            key={s.id}
                                            onClick={() => {
                                                setCurrentSession(s);
                                                loadMessages(s.id);
                                            }}
                                            className={`group relative flex w-full flex-col items-start gap-1.5 rounded-xl p-3.5 text-left transition-all ${currentSession?.id === s.id
                                                ? "bg-white shadow-md ring-1 ring-primary/10 border-l-4 border-l-primary"
                                                : "hover:bg-white/60 border-l-4 border-l-transparent"
                                                }`}
                                        >
                                            <div className="flex w-full items-center justify-between">
                                                <span className={`truncate pr-6 text-sm font-semibold ${currentSession?.id === s.id ? "text-primary" : "text-foreground/80"}`}>
                                                    {s.title || "Yeni Sohbet"}
                                                </span>
                                                <Trash2
                                                    size={14}
                                                    className="absolute right-3 hidden text-destructive/60 hover:text-destructive group-hover:block transition-colors"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        deleteSession(s.id);
                                                    }}
                                                />
                                            </div>
                                            <div className="flex w-full items-center justify-between text-[10px] text-muted-foreground">
                                                <span className="flex items-center gap-1 font-medium">
                                                    <Clock size={10} />
                                                    {new Date(s.updated_at).toLocaleDateString("tr-TR")}
                                                </span>
                                                <span className="bg-primary/5 px-1.5 py-0.5 rounded-full font-bold text-primary/80">{s.message_count || 0} mesaj</span>
                                            </div>
                                        </button>
                                    ))
                                )}
                            </div>
                        </TabsContent>

                        <TabsContent value="docs" className="m-0 flex-1 overflow-y-auto px-5 py-6">
                            <div className="space-y-3">
                                {documents.map((doc) => (
                                    <div
                                        key={doc.id}
                                        className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white/40 p-3.5 hover:bg-white/60 transition-colors"
                                    >
                                        <div className="flex items-center gap-2.5">
                                            <div className={`p-1.5 rounded-lg ${doc.filename.toLowerCase().endsWith(".pdf") ? "bg-blue-50 text-blue-600" : "bg-emerald-50 text-emerald-600"}`}>
                                                {doc.filename.toLowerCase().endsWith(".pdf") ? (
                                                    <FileText className="h-4 w-4" />
                                                ) : (
                                                    <ImageIcon className="h-4 w-4" />
                                                )}
                                            </div>
                                            <span className="flex-1 truncate text-xs font-bold text-slate-700" title={doc.filename}>
                                                {doc.filename}
                                            </span>
                                        </div>

                                        <div className="flex items-center justify-between mt-1">
                                            {doc.status === "processing" ? (
                                                <Badge variant="secondary" className="text-[9px] h-5 gap-1 border-yellow-200 bg-yellow-50 text-yellow-700 font-bold">
                                                    <Loader2 className="h-2.5 w-2.5 animate-spin" />
                                                    İşleniyor
                                                </Badge>
                                            ) : doc.status === "ready" ? (
                                                <Badge variant="secondary" className="text-[9px] h-5 gap-1 border-emerald-200 bg-emerald-50 text-emerald-700 font-bold">
                                                    <CheckCircle2 size={10} />
                                                    Hazır
                                                </Badge>
                                            ) : (
                                                <Badge variant="destructive" className="text-[9px] h-5">Hata</Badge>
                                            )}
                                            <span className="text-[9px] text-slate-400 font-mono">
                                                #{doc.id}
                                            </span>
                                        </div>
                                    </div>
                                ))}
                                {documents.length === 0 && (
                                    <div className="py-12 text-center text-xs text-muted-foreground/50 italic">
                                        Analiz için döküman yüklenmedi.
                                    </div>
                                )}
                            </div>
                        </TabsContent>
                    </Tabs>

                    <div className="p-4 bg-slate-100/50 border-t border-slate-200">
                        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm">
                            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-white font-bold shadow-md shadow-primary/20 shrink-0">
                                {user.email[0].toUpperCase()}
                            </div>
                            <div className="flex-1 overflow-hidden">
                                <p className="truncate text-sm font-bold text-slate-800">{user.email.split('@')[0]}</p>
                                <p className="text-[10px] text-slate-500 uppercase tracking-tighter font-black">{user.role}</p>
                            </div>
                            <Button
                                variant="ghost"
                                size="icon"
                                onClick={logout}
                                className="h-9 w-9 text-slate-400 hover:text-destructive hover:bg-destructive/10 rounded-xl p-0"
                                title="Çıkış Yap"
                            >
                                <LogOut size={16} />
                            </Button>
                        </div>
                    </div>
                </div>
            </aside>

            {/* Sub-toggle for sidebar */}
            {!sidebarOpen && (
                <div className="absolute left-6 top-6 z-50">
                    <Button
                        variant="outline"
                        size="icon"
                        onClick={() => setSidebarOpen(true)}
                        className="bg-white/80 backdrop-blur-md rounded-xl shadow-lg hover:scale-105 transition-transform h-10 w-10"
                    >
                        <Menu size={20} className="text-primary" />
                    </Button>
                </div>
            )}

            {/* Main Chat Area */}
            <main className="flex flex-1 flex-col relative overflow-hidden bg-slate-50/30">
                {!currentSession ? (
                    <div className="flex flex-1 flex-col items-center justify-center p-8 text-center animate-in fade-in duration-500">
                        <div className="mb-8 rounded-[2.5rem] bg-white p-10 shadow-2xl shadow-primary/5 ring-1 ring-slate-100 relative group hover:scale-[1.02] transition-transform duration-500">
                            <div className="absolute -top-4 -right-4 bg-primary text-white p-3 rounded-2xl shadow-xl shadow-primary/20 scale-110">
                                <Shield size={24} />
                            </div>
                            <img src="/logo.png" alt="TUSAŞ Logo" className="h-24 w-auto object-contain" />
                        </div>
                        <h1 className="mb-3 text-4xl font-extrabold tracking-tight text-slate-800">
                            Akıllı Analiz Merkezi
                        </h1>
                        <p className="mb-10 max-w-sm text-slate-500 text-lg leading-relaxed">
                            Dokümanlarınızı derinlemesine incelemek ve sorularınıza ispatlı yanıtlar almak için ilk adımı atın.
                        </p>
                        <Button onClick={createNewSession} size="lg" className="rounded-2xl px-10 h-14 text-lg shadow-2xl shadow-primary/25 hover:shadow-primary/35 transition-all hover:-translate-y-1">
                            Hemen Başlayın
                        </Button>
                    </div>
                ) : (
                    <>
                        <header className="flex h-20 items-center justify-between border-b bg-white/60 px-8 backdrop-blur-md z-10 transition-colors">
                            <div className="flex items-center gap-4">
                                <div className="h-10 w-10 rounded-xl bg-primary/5 flex items-center justify-center border border-primary/10">
                                    <MessageSquare className="h-5 w-5 text-primary" />
                                </div>
                                <div className="flex flex-col">
                                    <h2 className="text-lg font-bold text-slate-800 leading-none mb-1">{currentSession.title}</h2>
                                    <div className="flex items-center gap-2">
                                        <div className="h-1.5 w-1.5 rounded-full bg-green-500 animate-pulse" />
                                        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Sistem Analize Hazır</span>
                                    </div>
                                </div>
                            </div>
                            <div className="flex items-center gap-3">
                                <Badge variant="secondary" className="bg-primary/5 text-primary border-primary/20 font-bold px-3 py-1">
                                    RAG v2.0
                                </Badge>
                            </div>
                        </header>

                        <div className="flex-1 overflow-y-auto px-6 py-10 scroll-smooth">
                            <div className="mx-auto max-w-3xl space-y-8">
                                {messages.map((message) => (
                                    <div
                                        key={message.id}
                                        className={`flex ${message.role === "user" ? "justify-end" : "justify-start"
                                            } animate-in slide-in-from-bottom-2 duration-300`}
                                    >
                                        <div className={`flex flex-col gap-2 max-w-[85%] ${message.role === "user" ? "items-end" : "items-start"}`}>
                                            <div className="flex items-center gap-2 px-1">
                                                <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">
                                                    {message.role === "user" ? "Siz" : "Asistan"}
                                                </span>
                                            </div>
                                            <Card
                                                className={`p-5 shadow-2xl ${message.role === "user"
                                                    ? "bg-primary text-primary-foreground rounded-2xl rounded-tr-none shadow-primary/10 border-none"
                                                    : "bg-white text-slate-800 rounded-2xl rounded-tl-none border border-slate-100 shadow-slate-200/50"
                                                    }`}
                                            >
                                                <div className={`prose prose-sm max-w-none ${message.role === "user" ? "prose-invert" : "prose-slate"}`}>
                                                    <ReactMarkdown
                                                        remarkPlugins={[remarkGfm]}
                                                        components={{
                                                            p: ({ node, ...props }) => {
                                                                const children = React.Children.toArray(props.children);
                                                                const textContent = children.map(child => {
                                                                    if (typeof child === 'string') return child;
                                                                    if (typeof child === 'number') return String(child);
                                                                    return '';
                                                                }).join('');

                                                                const isAnswer = textContent.startsWith('Cevap:') || textContent.startsWith('Answer:');
                                                                const isEvidence = textContent.startsWith('Evidence:') || textContent.startsWith('Kanıt:') || textContent.startsWith('Delil:');
                                                                const isConfidence = textContent.startsWith('Confidence:') || textContent.startsWith('Güven:');

                                                                if (isAnswer) {
                                                                    return (
                                                                        <p className={`text-base font-bold mb-4 leading-relaxed pl-4 border-l-4 ${message.role === 'user' ? 'border-white/40' : 'border-primary'}`}>
                                                                            {React.Children.map(props.children, (child, i) => {
                                                                                if (i === 0 && typeof child === 'string') {
                                                                                    return child.replace(/^(Cevap:|Answer:)\s*/, '');
                                                                                }
                                                                                return child;
                                                                            })}
                                                                        </p>
                                                                    );
                                                                }
                                                                if (isEvidence) {
                                                                    return (
                                                                        <div className="my-5 p-4 bg-slate-50 rounded-xl border border-slate-200 italic text-slate-500 text-xs flex gap-3 shadow-inner">
                                                                            <Search className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                                                                            <div>
                                                                                <span className="font-black block mb-1.5 uppercase tracking-widest text-[9px] text-primary/70">Doküman</span>
                                                                                {React.Children.map(props.children, (child, i) => {
                                                                                    if (i === 0 && typeof child === 'string') {
                                                                                        return child.replace(/^(Evidence:|Kanıt:|Delil:)\s*/, '');
                                                                                    }
                                                                                    return child;
                                                                                })}
                                                                            </div>
                                                                        </div>
                                                                    );
                                                                }
                                                                if (isConfidence) {
                                                                    const levelMatch = textContent.match(/^(Confidence:|Güven:)\s*(.*)$/i);
                                                                    const level = levelMatch ? levelMatch[2].trim() : 'Bilinmiyor';
                                                                    const color = level.toLowerCase().includes('high') || level.toLowerCase().includes('yüksek')
                                                                        ? 'bg-emerald-500 text-white shadow-emerald-200'
                                                                        : 'bg-amber-500 text-white shadow-amber-200';
                                                                    return (
                                                                        <div className="flex items-center gap-2 mt-4">
                                                                            <div className={`text-[9px] font-black px-3 py-1 rounded-full shadow-lg ${color} uppercase tracking-widest`}>
                                                                                Güven Skoru: {level}
                                                                            </div>
                                                                        </div>
                                                                    );
                                                                }
                                                                return <p className="mb-3 last:mb-0 leading-relaxed font-medium" {...props} />;
                                                            },
                                                            ul: ({ node, ...props }) => <ul className="mb-4 list-disc pl-5 space-y-1" {...props} />,
                                                            ol: ({ node, ...props }) => <ol className="mb-4 list-decimal pl-5 space-y-1" {...props} />,
                                                            li: ({ node, ...props }) => <li className="marker:text-primary font-medium" {...props} />,
                                                            strong: ({ node, ...props }) => <strong className="font-black text-slate-900" {...props} />,
                                                            code: ({ node, ...props }) => <code className="bg-slate-100 rounded-md px-1.5 py-0.5 font-mono text-xs text-primary font-bold" {...props} />,
                                                            h1: ({ node, ...props }) => <h1 className="text-xl font-black mb-4 mt-6 text-slate-900" {...props} />,
                                                            h2: ({ node, ...props }) => <h2 className="text-lg font-black mb-3 mt-5 text-slate-800" {...props} />,
                                                            h3: ({ node, ...props }) => <h3 className="text-base font-black mb-2 mt-4 text-slate-800" {...props} />,
                                                        }}
                                                    >
                                                        {message.content}
                                                    </ReactMarkdown>
                                                </div>

                                                {message.sources.length > 0 && (
                                                    <div className={`mt-5 pt-4 border-t ${message.role === 'user' ? 'border-white/10' : 'border-slate-100'}`}>
                                                        <span className={`text-[9px] font-black uppercase tracking-[0.2em] mb-3 block ${message.role === 'user' ? 'text-white/40' : 'text-slate-400'}`}>
                                                            Referans Kaynaklar
                                                        </span>
                                                        <div className="flex flex-wrap gap-2">
                                                            {message.sources.map((source, idx) => (
                                                                <div
                                                                    key={idx}
                                                                    className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[10px] font-bold shadow-sm ${message.role === "user"
                                                                        ? "bg-white/10 text-white border border-white/10"
                                                                        : "bg-slate-50 text-primary border border-slate-200"
                                                                        }`}
                                                                >
                                                                    <FileText className="h-3 w-3" />
                                                                    {source}
                                                                </div>
                                                            ))}
                                                        </div>
                                                    </div>
                                                )}
                                            </Card>
                                        </div>
                                    </div>
                                ))}
                                {loading && messages[messages.length - 1]?.role !== "assistant" && (
                                    <div className="flex items-center gap-3 text-slate-400 animate-pulse ml-1">
                                        <Loader2 className="h-4 w-4 animate-spin" />
                                        <span className="text-[10px] font-black uppercase tracking-widest italic">Yanıt oluşturuluyor...</span>
                                    </div>
                                )}
                                <div ref={messagesEndRef} />
                            </div>
                        </div>

                        <div className="p-8 bg-gradient-to-t from-slate-50 to-transparent">
                            <div className="mx-auto max-w-3xl">
                                <div className="relative group transition-all">
                                    <div className="absolute -inset-1 bg-gradient-to-r from-primary/10 to-primary/5 rounded-[2rem] blur opacity-0 group-focus-within:opacity-100 transition duration-500" />
                                    <div className="relative flex items-end gap-3 rounded-[1.5rem] border border-slate-200 bg-white p-3 shadow-2xl transition-all shadow-slate-200/50">
                                        <input
                                            type="file"
                                            ref={fileInputRef}
                                            onChange={handleFileUpload}
                                            className="hidden"
                                            accept=".pdf,.png,.jpg,.jpeg"
                                        />
                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            onClick={() => fileInputRef.current?.click()}
                                            disabled={loading || uploading}
                                            title="PDF veya Görsel Yükle"
                                            className="h-11 w-11 p-0 hover:bg-slate-100 rounded-xl shrink-0"
                                        >
                                            {uploading ? (
                                                <Loader2 className="h-5 w-5 animate-spin text-primary" />
                                            ) : (
                                                <Paperclip className="h-5 w-5 text-slate-400" />
                                            )}
                                        </Button>
                                        <Textarea
                                            value={input}
                                            onChange={(e) => setInput(e.target.value)}
                                            onKeyDown={(e) => {
                                                if (e.key === "Enter" && !e.shiftKey) {
                                                    e.preventDefault();
                                                    sendMessage();
                                                }
                                            }}
                                            placeholder="Belgeleriniz hakkında soru sorun..."
                                            className="min-h-[44px] max-h-40 flex-1 border-none bg-transparent p-3 text-sm focus-visible:ring-0 resize-none font-medium"
                                            rows={1}
                                        />
                                        <Button
                                            onClick={sendMessage}
                                            disabled={loading || !input.trim()}
                                            className="h-11 w-11 p-0 rounded-xl bg-primary hover:bg-primary/90 shadow-lg shadow-primary/20 shrink-0"
                                        >
                                            {loading ? (
                                                <Loader2 className="h-5 w-5 animate-spin" />
                                            ) : (
                                                <Send className="h-5 w-5" />
                                            )}
                                        </Button>
                                    </div>
                                </div>
                                <div className="flex justify-between items-center px-4 mt-3">
                                    <p className="text-[9px] text-slate-400 font-bold uppercase tracking-widest">
                                        Powered by TUSAŞ Vision & RAG Pipeline
                                    </p>
                                    <p className="text-[9px] text-slate-400 font-bold uppercase tracking-widest hidden md:block">
                                        Enter ile gönder, Shift+Enter ile alt satır
                                    </p>
                                </div>
                            </div>
                        </div>
                    </>
                )}
            </main>
        </div>
    );
}
