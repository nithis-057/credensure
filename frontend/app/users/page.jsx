'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { isAuthenticated } from '@/lib/auth';
import api from '@/lib/axios';
import UsersTable from '@/components/UsersTable';
import FileUploadModal from '@/components/FileUploadModal';
import { Plus, Users, TrendingUp, Shield } from 'lucide-react';

export default function UsersListPage() {
    const router = useRouter();
    const [users, setUsers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [uploadModalOpen, setUploadModalOpen] = useState(false);
    const [uploading, setUploading] = useState(false);

    useEffect(() => {
        if (!isAuthenticated()) {
            router.push('/login');
            return;
        }
        fetchUsers();
    }, [router]);

    const fetchUsers = async () => {
        setLoading(true);
        try {
            const response = await api.get('/users');
            setUsers(response.data.users || []);
        } catch (error) {
            console.error('Failed to fetch users:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleFileUpload = async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        setUploading(true);

        try {
            const response = await api.post('/analyze', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            await fetchUsers();
            setUploadModalOpen(false);
            router.push(`/users/${response.data.user_id}`);
        } catch (error) {
            console.error('Upload failed:', error);
        } finally {
            setUploading(false);
        }
    };

    const handleUserClick = (userId) => {
        router.push(`/users/${userId}`);
    };

    // Calculate stats
    const totalUsers = users.length;
    const highStability = users.filter(u => u.stability === 'High').length;
    const avgIntent = users.length > 0
        ? Math.round(users.reduce((sum, u) => sum + (u.business_intent || 0), 0) / users.length)
        : 0;

    return (
        <div className="min-h-screen bg-slate-900">
            {/* Header */}
            <header className="border-b border-slate-700 px-6 py-4">
                <div className="flex items-center justify-between">
                    <h1 className="text-xl font-bold text-white">CredenSure</h1>
                    <button
                        onClick={() => setUploadModalOpen(true)}
                        className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg transition-colors"
                    >
                        <Plus size={18} />
                        Add AA File
                    </button>
                </div>
            </header>

            {/* Stats Cards */}
            <div className="px-6 py-6">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                    <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
                        <div className="flex items-center gap-3">
                            <div className="bg-indigo-500/20 p-2 rounded-lg">
                                <Users className="text-indigo-400" size={20} />
                            </div>
                            <div>
                                <p className="text-slate-400 text-sm">Total Users</p>
                                <p className="text-2xl font-bold text-white">{totalUsers}</p>
                            </div>
                        </div>
                    </div>

                    <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
                        <div className="flex items-center gap-3">
                            <div className="bg-green-500/20 p-2 rounded-lg">
                                <TrendingUp className="text-green-400" size={20} />
                            </div>
                            <div>
                                <p className="text-slate-400 text-sm">High Stability</p>
                                <p className="text-2xl font-bold text-white">{highStability}</p>
                            </div>
                        </div>
                    </div>

                    <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
                        <div className="flex items-center gap-3">
                            <div className="bg-cyan-500/20 p-2 rounded-lg">
                                <Shield className="text-cyan-400" size={20} />
                            </div>
                            <div>
                                <p className="text-slate-400 text-sm">Avg Intent Score</p>
                                <p className="text-2xl font-bold text-white">{avgIntent}%</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Users Table */}
                <div className="bg-slate-800 border border-slate-700 rounded-xl">
                    <div className="px-4 py-3 border-b border-slate-700">
                        <h2 className="font-semibold text-white">Analyzed Users</h2>
                    </div>
                    <UsersTable
                        users={users}
                        loading={loading}
                        onUserClick={handleUserClick}
                    />
                </div>
            </div>

            {/* Upload Modal */}
            {uploadModalOpen && (
                <FileUploadModal
                    onClose={() => setUploadModalOpen(false)}
                    onUpload={handleFileUpload}
                    uploading={uploading}
                />
            )}
        </div>
    );
}
