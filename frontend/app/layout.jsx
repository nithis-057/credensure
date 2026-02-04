import './globals.css';

export const metadata = {
    title: 'CredenSure - Behavioral Intelligence Platform',
    description: 'AI-powered financial behavior analysis for smarter lending decisions',
};

export default function RootLayout({ children }) {
    return (
        <html lang="en">
            <body>{children}</body>
        </html>
    );
}
