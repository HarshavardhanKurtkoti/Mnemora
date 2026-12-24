import { WorkspaceGate } from "@/components/workspace-gate";
import type { Metadata } from "next";
import "@fontsource-variable/geist/index.css";
import "@fontsource-variable/jetbrains-mono/index.css";
import "./globals.css";
import { Header } from "@/components/layout/header";
import { Sidebar } from "@/components/layout/sidebar";

export const metadata: Metadata = {
  title: "Mnemora — RAG Engineering Platform",
  description: "Production Retrieval-Augmented Generation engineering workspace and observability console.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="h-dvh w-full overflow-hidden flex flex-col bg-background text-foreground antialiased selection:bg-mint/20">
        <WorkspaceGate>
          <Header />
          <div className="flex flex-col md:flex-row flex-1 overflow-hidden min-h-0">
            <Sidebar />
            <main className="flex-1 flex flex-col min-h-0 min-w-0 overflow-hidden bg-background">
              {children}
            </main>
          </div>
        </WorkspaceGate>
      </body>
    </html>
  );
}
