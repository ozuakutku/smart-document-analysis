"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { me } from "@/lib/api";

export default function DashboardPage() {
  const router = useRouter();

  useEffect(() => {
    const storedToken = localStorage.getItem("token");
    if (!storedToken) {
      router.push("/");
      return;
    }

    (async () => {
      try {
        const currentUser = await me(storedToken);

        // Role'e göre yönlendir
        if (currentUser.role === "admin") {
          router.push("/dashboard/admin");
        } else {
          router.push("/dashboard/user");
        }
      } catch (err) {
        localStorage.removeItem("token");
        router.push("/");
      }
    })();
  }, [router]);

  return (
    <main className="grid-overlay flex min-h-screen items-center justify-center">
      <div className="text-center">
        <div className="mb-4 h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto"></div>
        <p className="text-lg font-medium">Yönlendiriliyor...</p>
      </div>
    </main>
  );
}
