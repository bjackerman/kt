import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Kill Tony Transcript Scraper Console',
  description: 'Next.js + Tailwind + Material UI rewrite of the Streamlit scraper UI.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
