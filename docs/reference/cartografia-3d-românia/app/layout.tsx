import type { Metadata } from 'next';
import { Fraunces, Plus_Jakarta_Sans, IBM_Plex_Mono } from 'next/font/google';
import './globals.css';

const fraunces = Fraunces({
  subsets: ['latin', 'latin-ext'],
  weight: ['400', '600', '700'],
  variable: '--font-fraunces',
  display: 'swap',
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ['latin', 'latin-ext'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-jakarta',
  display: 'swap',
});

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ['latin', 'latin-ext'],
  weight: ['400', '500', '600'],
  variable: '--font-ibm-mono',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'Cartografia 3D România — Rotatable 3D Town Maps Feasibility Report',
  description:
    'Technical feasibility report, geospatial data audit, stack architecture, and interactive 3D prototype for rotatable Romanian town maps.',
  openGraph: {
    title: 'Cartografia 3D România — Rotatable 3D Town Maps Feasibility Report',
    description:
      'Technical feasibility report, geospatial data audit, stack architecture, and interactive 3D prototype for rotatable Romanian town maps.',
    type: 'website',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Cartografia 3D România — Rotatable 3D Town Maps Feasibility Report',
    description:
      'Technical feasibility report, geospatial data audit, stack architecture, and interactive 3D prototype for rotatable Romanian town maps.',
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${fraunces.variable} ${plusJakarta.variable} ${ibmPlexMono.variable}`}
    >
      <body
        suppressHydrationWarning
        className="font-sans antialiased bg-[#FBF9F5] text-[#1C1917]"
      >
        {children}
      </body>
    </html>
  );
}
