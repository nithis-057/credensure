'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { login } from '@/lib/auth';
import LoginForm from '@/components/LoginForm';

export default function LoginPage() {
    const router = useRouter();
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const handleLogin = async (email, password) => {
        setLoading(true);
        setError('');

        try {
            await login(email, password);
            router.push('/users');
        } catch (err) {
            setError('Invalid email or password');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-slate-900 px-4">
            <div className="w-full max-w-md">
                <div className="text-center mb-8">
                    <h1 className="text-3xl font-bold text-white mb-2">CredenSure</h1>
                    <p className="text-slate-400">Behavioral Intelligence Platform</p>
                </div>

                <LoginForm
                    onSubmit={handleLogin}
                    loading={loading}
                    error={error}
                />
            </div>
        </div>
    );
}
