"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { FileText, LogOut, MessageSquare, Upload, Users, Shield, Brain, Send, Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
    askQuestion,
    listAllDocuments,
    listUsers,
    me,
    uploadDocument,
} from "@/lib/api";
import { ChatResponse, Doc, User } from "@/lib/types";

export default function AdminDashboard() {
    const router = useRouter();
    const [token, setToken] = useState<string>("");
    const [user, setUser] = useState<User | null>(null);
    const [documents, setDocuments] = useState<Doc[]>([]);
    const [users, setUsers] = useState<User[]>([]);
    const [question, setQuestion] = useState("");
    const [chatResult, setChatResult] = useState<ChatResponse | null>(null);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);

    useEffect(() => {
        const storedToken = localStorage.getItem("token");
        if (!storedToken) {
            router.push("/");
            return;
        }
        setToken(storedToken);

        (async () => {
            try {
                const currentUser = await me(storedToken);
                setUser(currentUser);

                // Admin role kontrolü
                if (currentUser.role !== "admin") {
                    router.push("/dashboard/user");
                    return;
                }

                const docs = await listAllDocuments(storedToken);
                setDocuments(docs);

                const allUsers = await listUsers(storedToken);
                setUsers(allUsers);
            } catch (err) {
                localStorage.removeItem("token");
                router.push("/");
            }
        })();
    }, [router]);

    async function handleUpload() {
        if (!selectedFile || !token) return;

        setUploading(true);
        setError("");
        try {
            await uploadDocument(token, selectedFile);
            const docs = await listAllDocuments(token);
            setDocuments(docs);
            setSelectedFile(null);
            // Reset file input
            const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
            if (fileInput) fileInput.value = "";
        } catch (err) {
            setError(err instanceof Error ? err.message : "Dosya yüklenemedi");
        } finally {
            setUploading(false);
        }
    }

    async function handleAsk() {
        if (!token || !question.trim()) return;

        setLoading(true);
        setError("");
        setChatResult(null);

        try {
            const readyDocIds = documents.filter((d) => d.status === "ready").map((d) => d.id);
            const response = await askQuestion(token, question, readyDocIds);
            setChatResult(response);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Soru gönderilemedi");
        } finally {
            setLoading(false);
        }
    }

    function logout() {
        localStorage.removeItem("token");
        router.push("/");
    }

    if (!user) {
        return (
            <main className="grid-overlay flex min-h-screen items-center justify-center">
                <div className="text-lg">Yükleniyor...</div>
            </main>
        );
    }

    const readyDocs = documents.filter((d) => d.status === "ready");

    return (
        <div className="grid-overlay min-h-screen flex flex-col">
            {/* Header */}
            <header className="border-b bg-white/60 backdrop-blur-md sticky top-0 z-30">
                <div className="mx-auto flex max-w-7xl items-center justify-between px-8 py-5">
                    <div className="flex items-center gap-5">
                        <img src="/logo.png" alt="TUSAŞ Logo" className="h-10 w-auto object-contain" />
                        <div className="h-8 w-px bg-slate-200 ml-1" />
                        <div>
                            <h1 className="text-xl font-black tracking-tight text-slate-800">Yönetim <span className="text-primary">Paneli</span></h1>
                            <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">TUSAŞ Vision Admin Console</p>
                        </div>
                    </div>
                    <div className="flex items-center gap-4">
                        <div className="flex flex-col items-end mr-2 hidden md:flex">
                            <p className="text-xs font-black text-slate-800">{user.email}</p>
                            <Badge variant="secondary" className="bg-primary/10 text-primary border-primary/20 px-2 py-0 text-[9px] font-bold">SUPERUSER</Badge>
                        </div>
                        <Button variant="ghost" size="sm" onClick={logout} className="rounded-xl hover:bg-red-50 hover:text-red-600 transition-colors font-bold h-10 border border-slate-100 px-4">
                            <LogOut className="mr-2 h-4 w-4" />
                            Güvenli Çıkış
                        </Button>
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="flex-1 mx-auto w-full max-w-7xl px-8 py-10 space-y-10">
                {/* Stats Overview */}
                <div className="grid gap-6 md:grid-cols-3">
                    {[
                        { label: "Toplam Belge", value: documents.length, icon: FileText, color: "text-blue-600", bg: "bg-blue-50", desc: `${readyDocs.length} hazır döküman` },
                        { label: "Aktif Kullanıcılar", value: users.length, icon: Users, color: "text-emerald-600", bg: "bg-emerald-50", desc: `${users.filter(u => u.role === "admin").length} yönetici yetkili` },
                        { label: "Sistem Kapasitesi", value: documents.reduce((sum, d) => sum + (d.chunk_count || 0), 0), icon: Brain, color: "text-indigo-600", bg: "bg-indigo-50", desc: "Vektörlenmiş bilgi parçacığı" }
                    ].map((stat, i) => (
                        <Card key={i} className="border-none shadow-xl shadow-slate-200/50 bg-white/80 backdrop-blur-sm overflow-hidden group hover:scale-[1.02] transition-transform">
                            <CardContent className="p-6 relative">
                                <div className={`absolute top-0 right-0 h-24 w-24 ${stat.bg} rounded-bl-[4rem] opacity-20 -mr-8 -mt-8`} />
                                <div className="flex items-center justify-between relative z-10">
                                    <div className="space-y-1">
                                        <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">
                                            {stat.label}
                                        </p>
                                        <h3 className="text-4xl font-black text-slate-900">{stat.value}</h3>
                                    </div>
                                    <div className={`p-4 rounded-2xl ${stat.bg} ${stat.color} shadow-inner`}>
                                        <stat.icon className="h-8 w-8" />
                                    </div>
                                </div>
                                <p className="mt-4 text-xs font-bold text-slate-500 uppercase tracking-tight flex items-center gap-1.5">
                                    <span className={`h-1.5 w-1.5 rounded-full ${stat.color.replace('text', 'bg')}`} />
                                    {stat.desc}
                                </p>
                            </CardContent>
                        </Card>
                    ))}
                </div>

                <div className="grid gap-8 lg:grid-cols-3">
                    {/* Upload Section */}
                    <Card className="border-none shadow-2xl bg-white/40 ring-1 ring-slate-100 backdrop-blur-xl rounded-[2rem] overflow-hidden">
                        <CardHeader className="p-8 pb-4">
                            <div className="flex items-center gap-3 mb-2">
                                <div className="p-2 rounded-lg bg-primary/10">
                                    <Upload className="h-5 w-5 text-primary" />
                                </div>
                                <CardTitle className="text-xl font-extrabold text-slate-900">Merkezi Yükleme</CardTitle>
                            </div>
                            <CardDescription className="text-slate-500 font-medium">Sistem geneline döküman ekleyin</CardDescription>
                        </CardHeader>
                        <CardContent className="p-8 pt-4 space-y-6">
                            <div className="relative group">
                                <Input
                                    type="file"
                                    accept=".pdf,.docx,.txt,.md,.csv"
                                    onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                                    className="cursor-pointer file:bg-primary/5 file:text-primary file:border-none file:font-bold h-14 rounded-2xl bg-white border-slate-100"
                                />
                            </div>
                            <Button
                                disabled={uploading || !selectedFile}
                                className="w-full h-14 rounded-2xl font-black text-base shadow-lg shadow-primary/20 hover:shadow-primary/30 transition-all"
                                onClick={handleUpload}
                            >
                                {uploading ? <Loader2 className="h-5 w-5 animate-spin mr-2" /> : <Upload className="h-5 w-5 mr-2" />}
                                {uploading ? "İşleniyor..." : "Analizi Başlat"}
                            </Button>
                            {selectedFile && (
                                <div className="flex items-center gap-2 p-3 rounded-xl bg-blue-50 border border-blue-100 animate-in fade-in">
                                    <FileText className="h-4 w-4 text-blue-600" />
                                    <p className="text-xs font-bold text-blue-700 truncate">{selectedFile.name}</p>
                                </div>
                            )}
                        </CardContent>
                    </Card>

                    {/* Question Section */}
                    <Card className="border-none shadow-2xl bg-white/40 ring-1 ring-slate-100 backdrop-blur-xl rounded-[2rem] lg:col-span-2 overflow-hidden">
                        <CardHeader className="p-8 pb-4">
                            <div className="flex items-center gap-3 mb-2">
                                <div className="p-2 rounded-lg bg-indigo-100">
                                    <MessageSquare className="h-5 w-5 text-indigo-600" />
                                </div>
                                <CardTitle className="text-xl font-extrabold text-slate-900">Sistem Sorgulama</CardTitle>
                            </div>
                            <CardDescription className="text-slate-500 font-medium">Global döküman havuzunda derin arama yapın</CardDescription>
                        </CardHeader>
                        <CardContent className="p-8 pt-4 space-y-6">
                            <Textarea
                                value={question}
                                onChange={(e) => setQuestion(e.target.value)}
                                placeholder="Tüm sistemden cevap almak istediğiniz soruyu buraya yazın..."
                                className="min-h-[120px] rounded-2xl border-slate-100 bg-white shadow-inner p-5 focus-visible:ring-primary/20 font-medium"
                            />
                            <Button
                                onClick={handleAsk}
                                disabled={loading || readyDocs.length === 0}
                                className="w-full h-14 rounded-2xl font-black text-base bg-indigo-600 hover:bg-indigo-700 shadow-lg shadow-indigo-200"
                            >
                                {loading ? <Loader2 className="h-5 w-5 animate-spin mr-2" /> : <Send className="h-5 w-5 mr-2" />}
                                {loading ? "Yapay Zeka Analiz Ediyor..." : "Sorguyu Çalıştır"}
                            </Button>

                            {chatResult && (
                                <div className="rounded-3xl border border-slate-100 bg-white/80 p-6 shadow-xl animate-in slide-in-from-bottom-4">
                                    <div className="flex items-center gap-2 mb-4">
                                        <Badge className="bg-emerald-50 text-emerald-700 border-emerald-100 font-black tracking-widest px-3">AI RESPONSE</Badge>
                                    </div>
                                    <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700 font-medium">
                                        {chatResult.answer}
                                    </p>
                                    {chatResult.sources.length > 0 && (
                                        <div className="mt-6 pt-4 border-t border-slate-50">
                                            <p className="text-[10px] font-black text-slate-400 uppercase tracking-[0.2em] mb-3">İlişkili Kaynaklar</p>
                                            <div className="flex flex-wrap gap-2">
                                                {chatResult.sources.map((src, i) => (
                                                    <Badge key={i} variant="outline" className="rounded-lg py-1.5 px-3 bg-slate-50 border-slate-200 text-slate-600 font-bold flex items-center gap-2">
                                                        <FileText className="h-3 w-3" /> {src}
                                                    </Badge>
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            )}

                            {error && (
                                <div className="flex items-center gap-3 p-4 rounded-2xl bg-red-50 border border-red-100 text-red-600 animate-in shake">
                                    <div className="h-2 w-2 rounded-full bg-red-500 animate-pulse" />
                                    <p className="text-sm font-bold">Hata: {error}</p>
                                </div>
                            )}
                        </CardContent>
                    </Card>
                </div>

                <div className="grid gap-8 lg:grid-cols-2">
                    {/* Document Management */}
                    <Card className="border-none shadow-xl bg-white/60 backdrop-blur-lg rounded-[2.5rem] overflow-hidden">
                        <CardHeader className="p-8">
                            <div className="flex items-center justify-between">
                                <div className="space-y-1">
                                    <CardTitle className="text-2xl font-black text-slate-900 leading-none">Doküman Envanteri</CardTitle>
                                    <CardDescription className="font-medium text-slate-500">Sistemdeki tüm dosyalar</CardDescription>
                                </div>
                                <div className="h-12 w-12 rounded-2xl bg-blue-50 flex items-center justify-center">
                                    <FileText className="h-6 w-6 text-blue-500" />
                                </div>
                            </div>
                        </CardHeader>
                        <CardContent className="p-8 pt-0">
                            <div className="space-y-3 max-h-[500px] overflow-y-auto pr-2 custom-scrollbar">
                                {documents.length === 0 ? (
                                    <div className="py-20 text-center space-y-3">
                                        <FileText className="h-12 w-12 text-slate-200 mx-auto" />
                                        <p className="text-sm text-slate-400 font-bold uppercase tracking-widest italic">Henüz belge mevcut değil</p>
                                    </div>
                                ) : (
                                    documents.map((doc) => (
                                        <div key={doc.id} className="flex flex-col gap-3 rounded-2xl border border-slate-100 bg-white p-5 hover:border-primary/20 hover:shadow-lg transition-all group">
                                            <div className="flex items-center justify-between gap-4">
                                                <div className="flex items-center gap-3 overflow-hidden">
                                                    <div className="h-10 w-10 shrink-0 rounded-xl bg-slate-50 flex items-center justify-center group-hover:bg-primary/5 transition-colors">
                                                        <FileText className="h-5 w-5 text-slate-400 group-hover:text-primary transition-colors" />
                                                    </div>
                                                    <p className="text-sm font-black text-slate-800 truncate" title={doc.filename}>{doc.filename}</p>
                                                </div>
                                                <Badge variant={doc.status === "ready" ? "secondary" : "default"} className={`font-black tracking-widest text-[9px] uppercase px-2.5 py-1 ${doc.status === 'ready' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
                                                    {doc.status}
                                                </Badge>
                                            </div>
                                            <div className="flex items-center justify-between pt-1 text-[10px] font-bold text-slate-400 uppercase tracking-tighter">
                                                <span>Sahip: ID {doc.owner_id}</span>
                                                <span className="bg-slate-100 rounded px-1.5 py-0.5">{doc.chunk_count} CHUNKS</span>
                                                <span>Sıra: #{doc.id}</span>
                                            </div>
                                        </div>
                                    ))
                                )}
                            </div>
                        </CardContent>
                    </Card>

                    {/* User Management */}
                    <Card className="border-none shadow-xl bg-white/60 backdrop-blur-lg rounded-[2.5rem] overflow-hidden">
                        <CardHeader className="p-8">
                            <div className="flex items-center justify-between">
                                <div className="space-y-1">
                                    <CardTitle className="text-2xl font-black text-slate-900 leading-none">Kullanıcı Veritabanı</CardTitle>
                                    <CardDescription className="font-medium text-slate-500">Sistem yetkili listesi</CardDescription>
                                </div>
                                <div className="h-12 w-12 rounded-2xl bg-emerald-50 flex items-center justify-center">
                                    <Users className="h-6 w-6 text-emerald-500" />
                                </div>
                            </div>
                        </CardHeader>
                        <CardContent className="p-8 pt-0">
                            <div className="space-y-3 max-h-[500px] overflow-y-auto pr-2 custom-scrollbar">
                                {users.map((u) => (
                                    <div key={u.id} className="flex items-center justify-between rounded-2xl border border-slate-100 bg-white p-5 hover:border-primary/20 transition-all">
                                        <div className="flex items-center gap-4 overflow-hidden">
                                            <div className="h-12 w-12 rounded-2xl bg-slate-100 flex items-center justify-center font-black text-slate-400 text-lg">
                                                {u.email[0].toUpperCase()}
                                            </div>
                                            <div className="overflow-hidden">
                                                <p className="text-sm font-black text-slate-800 truncate">{u.email}</p>
                                                <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">DB-IDENTIFIER: {u.id}</p>
                                            </div>
                                        </div>
                                        <Badge className={`font-black tracking-widest text-[9px] uppercase px-3 py-1 ${u.role === 'admin' ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-200' : 'bg-slate-100 text-slate-500 border-none'}`}>
                                            {u.role}
                                        </Badge>
                                    </div>
                                ))}
                            </div>
                        </CardContent>
                    </Card>
                </div>
            </main>

            <footer className="p-8 text-center bg-white/40 mt-10">
                <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest">
                    TUSAŞ Vision Administration System v2.1.0 • Built for High Security & Reliability
                </p>
            </footer>
        </div>
    );
}
