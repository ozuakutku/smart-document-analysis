"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, Lock, Mail, MessageSquare, Shield, User, Brain, Clock, CheckCircle2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Loader2 } from "lucide-react";

export default function HomePage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");

    if (mode === "register" && password !== confirmPassword) {
      setError("Şifreler eşleşmiyor");
      return;
    }

    if (password.length < 8) {
      setError("Şifre en az 8 karakter olmalıdır");
      return;
    }

    setLoading(true);

    try {
      const endpoint = mode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";

      let body: string;
      let headers: Record<string, string>;

      if (mode === "login") {
        const formData = new URLSearchParams();
        formData.append("username", email);
        formData.append("password", password);
        body = formData.toString();
        headers = { "Content-Type": "application/x-www-form-urlencoded" };
      } else {
        body = JSON.stringify({ email, password });
        headers = { "Content-Type": "application/json" };
      }

      const res = await fetch(`http://localhost:8000${endpoint}`, {
        method: "POST",
        headers,
        body,
      });

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || JSON.stringify(data) || "İşlem başarısız");
      }

      const data = await res.json();
      localStorage.setItem("token", data.access_token);
      router.push("/dashboard");
    } catch (err) {
      console.error("Auth error:", err);
      setError(err instanceof Error ? err.message : "Bir hata oluştu");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="grid-overlay min-h-screen">
      <div className="flex min-h-screen flex-col">
        {/* Header */}
        <header className="border-b bg-white/40 backdrop-blur-md z-10">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-8 py-5">
            <div className="flex items-center gap-5">
              <img src="/logo.png" alt="TUSAŞ Logo" className="h-10 w-auto object-contain" />
              <div className="h-8 w-px bg-slate-200 ml-1" />
              <div>
                <h1 className="text-2xl font-black tracking-tight text-slate-800">TUSAŞ <span className="text-primary">Vision</span></h1>
                <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">Akıllı Doküman Analizi</p>
              </div>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <div className="flex flex-1 items-center justify-center p-8 lg:p-12">
          <div className="grid w-full max-w-6xl gap-16 lg:grid-cols-2 lg:items-center">
            {/* Left Side - Info */}
            <div className="flex flex-col space-y-10 animate-in slide-in-from-left duration-700">
              <div className="space-y-4">
                <Badge variant="secondary" className="bg-primary/5 text-primary border-primary/10 px-4 py-1.5 text-xs font-bold uppercase tracking-[0.2em]">
                  Kurumsal Yapay Zeka Çözümleri
                </Badge>
                <h2 className="text-5xl lg:text-6xl font-black tracking-tighter text-slate-900 leading-[1.1]">
                  Belgelerinize <br />
                  <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-blue-600">Akıl Katın</span>
                </h2>
                <p className="max-w-md text-xl text-slate-500 font-medium leading-relaxed">
                  TUSAŞ'ın gelişmiş RAG teknolojisi ile dökümanlarınızı saniyeler içinde analiz edin, ispatlı ve güvenli yanıtlar alın.
                </p>
              </div>

              <div className="grid gap-6">
                {[
                  { icon: MessageSquare, title: "Dinamik Etkileşim", desc: "PDF ve görsellerinizle doğal bir dilde canlı sohbet edin.", color: "bg-blue-500" },
                  { icon: Shield, title: "Maksimum Güvenlik", desc: "Verileriniz izole ve şifrelenmiş altyapımızda güvenli tutulur.", color: "bg-indigo-500" },
                  { icon: Clock, title: "Zaman Tasarrufu", desc: "Binlerce sayfalık teknik dökümanı saniyeler içinde tarayın.", color: "bg-emerald-500" }
                ].map((feature, i) => (
                  <div key={i} className="flex items-start gap-4 group">
                    <div className={`rounded-2xl ${feature.color} p-3 shadow-lg shadow-black/5 shrink-0 group-hover:scale-110 transition-transform`}>
                      <feature.icon className="h-6 w-6 text-white" />
                    </div>
                    <div>
                      <h3 className="font-black text-slate-800 tracking-tight">{feature.title}</h3>
                      <p className="text-sm text-slate-400 font-medium leading-normal mt-0.5">
                        {feature.desc}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right Side - Auth Form */}
            <div className="flex items-center justify-center animate-in slide-in-from-right duration-700">
              <Card className="w-full max-w-md border-none shadow-[0_32px_64px_-16px_rgba(0,0,0,0.1)] rounded-[2.5rem] p-4 bg-white/80 backdrop-blur-xl ring-1 ring-slate-100">
                <CardHeader className="space-y-2 pb-8">
                  <div className="h-14 w-14 rounded-2xl bg-primary/10 flex items-center justify-center mb-4">
                    <User className="h-7 w-7 text-primary" />
                  </div>
                  <CardTitle className="text-3xl font-black tracking-tighter text-slate-900">
                    {mode === "login" ? "Hoş Geldiniz" : "Kayıt Olun"}
                  </CardTitle>
                  <CardDescription className="text-slate-500 font-medium text-base">
                    {mode === "login"
                      ? "Oturum açarak analizlerinize devam edin"
                      : "Sisteme giriş için yeni bir hesap oluşturun"}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleSubmit} className="space-y-5">
                    <div className="space-y-2">
                      <Label htmlFor="email" className="text-[11px] font-black uppercase tracking-widest text-slate-400 ml-1">E-posta Adresi</Label>
                      <div className="relative group">
                        <Mail className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-300 group-focus-within:text-primary transition-colors" />
                        <Input
                          id="email"
                          type="email"
                          placeholder="ornek@tusas.com"
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          className="h-14 pl-12 rounded-2xl border-slate-100 bg-slate-50/50 focus-visible:ring-primary/20 placeholder:text-slate-300 font-medium"
                          required
                        />
                      </div>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="password" title="passwordLabel" className="text-[11px] font-black uppercase tracking-widest text-slate-400 ml-1">Şifre</Label>
                      <div className="relative group">
                        <Lock className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-300 group-focus-within:text-primary transition-colors" />
                        <Input
                          id="password"
                          type={showPassword ? "text" : "password"}
                          placeholder="••••••••"
                          value={password}
                          onChange={(e) => setPassword(e.target.value)}
                          className="h-14 pl-12 pr-12 rounded-2xl border-slate-100 bg-slate-50/50 focus-visible:ring-primary/20 placeholder:text-slate-300 font-medium"
                          required
                        />
                        <button
                          type="button"
                          onClick={() => setShowPassword(!showPassword)}
                          className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-300 hover:text-primary transition-colors"
                        >
                          {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                        </button>
                      </div>
                    </div>

                    {mode === "register" && (
                      <div className="space-y-2 animate-in fade-in duration-300">
                        <Label htmlFor="confirmPassword" title="confirmPasswordLabel" className="text-[11px] font-black uppercase tracking-widest text-slate-400 ml-1">Şifre Onayla</Label>
                        <div className="relative group">
                          <Lock className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-300 group-focus-within:text-primary transition-colors" />
                          <Input
                            id="confirmPassword"
                            type={showPassword ? "text" : "password"}
                            placeholder="••••••••"
                            value={confirmPassword}
                            onChange={(e) => setConfirmPassword(e.target.value)}
                            className="h-14 pl-12 rounded-2xl border-slate-100 bg-slate-50/50 focus-visible:ring-primary/20 placeholder:text-slate-300 font-medium"
                            required
                          />
                        </div>
                      </div>
                    )}

                    {error && (
                      <div className="rounded-2xl border border-red-100 bg-red-50/50 p-4 animate-in slide-in-from-top-2">
                        <p className="text-xs font-bold text-red-600 flex items-center gap-2">
                          <span className="h-2 w-2 rounded-full bg-red-500 animate-pulse" /> {error}
                        </p>
                      </div>
                    )}

                    <Button type="submit" className="w-full h-14 rounded-2xl text-base font-bold shadow-xl shadow-primary/20 hover:shadow-primary/30 transition-all hover:scale-[1.01] active:scale-[0.99]" size="lg" disabled={loading}>
                      {loading
                        ? <Loader2 className="h-6 w-6 animate-spin" />
                        : mode === "login"
                          ? "Giriş Yap"
                          : "Hesap Oluştur"}
                    </Button>

                    <div className="text-center mt-6">
                      {mode === "login" ? (
                        <p className="text-sm font-medium text-slate-500">
                          Hesabınız yok mu?{" "}
                          <button
                            type="button"
                            onClick={() => {
                              setMode("register");
                              setError("");
                            }}
                            className="font-black text-primary hover:text-primary/80 underline-offset-4 hover:underline transition-colors"
                          >
                            Kayıt Olun
                          </button>
                        </p>
                      ) : (
                        <p className="text-sm font-medium text-slate-500">
                          Zaten bir hesabınız var mı?{" "}
                          <button
                            type="button"
                            onClick={() => {
                              setMode("login");
                              setError("");
                              setConfirmPassword("");
                            }}
                            className="font-black text-primary hover:text-primary/80 underline-offset-4 hover:underline transition-colors"
                          >
                            Giriş Yapın
                          </button>
                        </p>
                      )}
                    </div>
                  </form>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>

        {/* Footer */}
        <footer className="border-t bg-white/20 backdrop-blur-md py-8">
          <div className="mx-auto max-w-7xl px-8">
            <div className="flex flex-col items-center justify-between gap-6 md:flex-row">
              <div className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-primary/40" />
                <p className="text-xs font-bold text-slate-400 uppercase tracking-widest">
                  © 2026 TUSAŞ Vision. Tüm hakları saklıdır.
                </p>
              </div>
              <div className="flex gap-8 text-[10px] font-black uppercase tracking-[0.2em] text-slate-400">
                <a href="#" className="hover:text-primary transition-colors">Gizlilik Politikası</a>
                <a href="#" className="hover:text-primary transition-colors">Kullanım Koşulları</a>
                <a href="#" className="hover:text-primary transition-colors">Destek Merkezi</a>
              </div>
            </div>
          </div>
        </footer>
      </div>
    </main>
  );
}
