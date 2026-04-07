import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Texto",
  description: "Tela simples com texto",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
