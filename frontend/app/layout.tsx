import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
    title: "Mnemos",
    description: "AI-assisted crypto wallet recovery",
};

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="en">
            <body className="bg-gray-950 text-white min-h-screen font-sans">
                {children}
            </body>
        </html>
    );
}
