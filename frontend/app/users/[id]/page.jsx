'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { isAuthenticated } from '@/lib/auth';
import api from '@/lib/axios';
import { ArrowRight } from 'lucide-react';
import { BarChart, Bar, XAxis, ResponsiveContainer, Cell } from 'recharts';

// Mock data for demo
const mockUserData = {
    user_id: 'U-103',
    profile_type: 'RETAIL MERCHANT',
    data_window: '6-month',
    transaction_count: 423,
    kyc_verified: true,
    business_intent_probability: 78,
    confidence: 'High',
    income_stability: { level: 'High', trend: '+12% vs peer', progress: 95 },
    cash_reliability: { level: 'Med-High', detail: 'Consistent buffer', progress: 70 },
    risk_flags: { level: 'None', detail: '0 NSF events (90d)', count: 0 },
    signal_influencers: [
        { title: 'Diverse Payer Base', description: 'Inflows originate from >15 distinct sources monthly.', icon: 'users' },
        { title: 'Regular Inflow Cadence', description: 'Weekly settlement cycles are highly predictable.', icon: 'calendar' },
        { title: 'Healthy EOD Balance', description: 'Maintains >₹32k avg daily balance.', icon: 'wallet' }
    ],
    charts: {
        volume_6month: [
            { month: 'AUG', inflow: 45, outflow: 38 },
            { month: 'SEP', inflow: 52, outflow: 42 },
            { month: 'OCT', inflow: 48, outflow: 40 },
            { month: 'NOV', inflow: 58, outflow: 45 },
            { month: 'DEC', inflow: 55, outflow: 48 },
            { month: 'JAN', inflow: 65, outflow: 50 }
        ]
    }
};

// Generate heatmap data
const generateHeatmap = () => {
    const intensities = [0.9, 0.7, 0.5, 0.8, 0.6, 0.3, 0.4, 0.8, 0.9, 0.6, 0.7, 0.5, 0.3, 0.2,
        0.6, 0.8, 0.9, 0.7, 0.5, 0.4, 0.3, 0.5, 0.7, 0.8, 0.6, 0.9, 0.4, 0.2,
        0.7, 0.6, 0.8, 0.5, 0.3, 0.2, 0.1];
    return intensities.map((intensity, i) => ({
        intensity,
        color: intensity > 0.7 ? '#22D3EE' : intensity > 0.4 ? '#0891B2' : '#164E63'
    }));
};

export default function UserDetailPage() {
    const params = useParams();
    const router = useRouter();
    const [userData, setUserData] = useState(null);
    const [loading, setLoading] = useState(true);
    const heatmapData = generateHeatmap();

    useEffect(() => {
        if (!isAuthenticated()) {
            router.push('/login');
            return;
        }
        // Use mock data for demo
        setTimeout(() => {
            setUserData(mockUserData);
            setLoading(false);
        }, 300);
    }, [params.id, router]);

    if (loading) {
        return (
            <div className="min-h-screen bg-[#0B1120] flex items-center justify-center">
                <p className="text-slate-400">Loading...</p>
            </div>
        );
    }

    if (!userData) {
        return (
            <div className="min-h-screen bg-[#0B1120] flex items-center justify-center">
                <p className="text-slate-400">User not found</p>
            </div>
        );
    }

    const chartData = userData.charts?.volume_6month || mockUserData.charts.volume_6month;

    return (
        <div className="min-h-screen bg-[#0B1120] text-white">
            {/* Header */}
            <header className="px-6 py-4 flex items-center justify-between border-b border-slate-800/50">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-gradient-to-br from-cyan-400 to-teal-500 flex items-center justify-center">
                        <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                        </svg>
                    </div>
                    <div>
                        <h1 className="font-semibold text-white">CredenSure</h1>
                        <p className="text-xs text-slate-500">Pre-Underwriting Intelligence</p>
                    </div>
                </div>
                <button className="px-4 py-2 border border-cyan-500/50 text-cyan-400 rounded-full text-sm hover:bg-cyan-500/10 transition-colors">
                    ● Simulated Account Aggregator Feed
                </button>
            </header>

            {/* User Context */}
            <div className="px-6 py-4 flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-full bg-slate-700 flex items-center justify-center text-lg font-semibold">
                        U
                    </div>
                    <div>
                        <div className="flex items-center gap-3">
                            <span className="text-white font-medium">User ID {userData.user_id}</span>
                            <span className="px-2 py-0.5 bg-cyan-500/20 text-cyan-400 text-xs font-medium rounded">
                                {userData.profile_type}
                            </span>
                        </div>
                        <p className="text-sm text-slate-500">
                            {userData.data_window} data window • <span className="text-cyan-400">{userData.transaction_count} transactions</span> analyzed
                        </p>
                    </div>
                </div>
                <div className="flex items-center gap-2 text-cyan-400 text-sm">
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                    </svg>
                    KYC Verified
                </div>
            </div>

            {/* Main Content */}
            <div className="px-6 py-4">
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                    {/* Primary Signal Card - Takes 2 columns */}
                    <div className="lg:col-span-2 bg-[#111827] border border-slate-800 rounded-xl p-6">
                        <div className="flex items-center gap-2 mb-4">
                            <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
                            <span className="text-xs text-slate-400 uppercase tracking-wider">Primary Signal</span>
                        </div>

                        <div className="flex items-center justify-between">
                            <div>
                                <div className="text-6xl font-bold text-cyan-400 mb-2">
                                    78<span className="text-4xl">%</span>
                                </div>
                                <h3 className="text-xl text-white mb-2">Likelihood of Stable Cashflow</h3>
                                <p className="text-sm text-slate-500 max-w-md">
                                    Based on recurring inflow patterns and expense categorization.
                                </p>
                            </div>

                            {/* Confidence Gauge */}
                            <div className="relative w-32 h-32">
                                <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
                                    <circle cx="50" cy="50" r="40" fill="none" stroke="#1E293B" strokeWidth="8" />
                                    <circle
                                        cx="50" cy="50" r="40"
                                        fill="none"
                                        stroke="#22D3EE"
                                        strokeWidth="8"
                                        strokeLinecap="round"
                                        strokeDasharray={`${78 * 2.51} ${100 * 2.51}`}
                                    />
                                </svg>
                                <div className="absolute inset-0 flex flex-col items-center justify-center">
                                    <span className="text-[10px] text-slate-500 uppercase tracking-wider">Confidence</span>
                                    <span className="text-lg font-semibold text-white">High</span>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Right Column - Trust Cards */}
                    <div className="space-y-4">
                        {/* Income Stability */}
                        <div className="bg-[#111827] border border-slate-800 rounded-xl p-4">
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-xs text-slate-500 uppercase tracking-wider">Income Stability</span>
                                <svg className="w-4 h-4 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                                </svg>
                            </div>
                            <div className="text-2xl font-semibold text-white mb-1">High</div>
                            <div className="h-1 bg-slate-700 rounded-full overflow-hidden mb-2">
                                <div className="h-full bg-cyan-400 rounded-full" style={{ width: '95%' }}></div>
                            </div>
                            <p className="text-xs text-slate-500">+12% vs peer</p>
                        </div>

                        {/* Cash Reliability */}
                        <div className="bg-[#111827] border border-slate-800 rounded-xl p-4">
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-xs text-slate-500 uppercase tracking-wider">Cash Reliability</span>
                                <svg className="w-4 h-4 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                            </div>
                            <div className="text-2xl font-semibold text-white mb-1">Med-High</div>
                            <div className="h-1 bg-slate-700 rounded-full overflow-hidden mb-2">
                                <div className="h-full bg-amber-400 rounded-full" style={{ width: '70%' }}></div>
                            </div>
                            <p className="text-xs text-slate-500">Consistent buffer</p>
                        </div>

                        {/* Risk Flags */}
                        <div className="bg-[#111827] border border-slate-800 rounded-xl p-4">
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-xs text-slate-500 uppercase tracking-wider">Risk Flags</span>
                                <svg className="w-4 h-4 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                                </svg>
                            </div>
                            <div className="text-2xl font-semibold text-white mb-3">None</div>
                            <p className="text-xs text-slate-500">0 NSF events (90d)</p>
                        </div>
                    </div>
                </div>

                {/* Bottom Section */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-4">
                    {/* Signal Influencers */}
                    <div className="bg-[#111827] border border-slate-800 rounded-xl p-6">
                        <h4 className="text-white font-semibold mb-5">Signal Influencers</h4>

                        <div className="space-y-4">
                            <div className="flex items-start gap-3">
                                <div className="w-8 h-8 rounded-lg bg-cyan-500/20 flex items-center justify-center flex-shrink-0">
                                    <svg className="w-4 h-4 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                                    </svg>
                                </div>
                                <div>
                                    <h5 className="text-white font-medium text-sm">Diverse Payer Base</h5>
                                    <p className="text-slate-500 text-xs">Inflows originate from &gt;15 distinct sources monthly.</p>
                                </div>
                            </div>

                            <div className="flex items-start gap-3">
                                <div className="w-8 h-8 rounded-lg bg-indigo-500/20 flex items-center justify-center flex-shrink-0">
                                    <svg className="w-4 h-4 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                                    </svg>
                                </div>
                                <div>
                                    <h5 className="text-white font-medium text-sm">Regular Inflow Cadence</h5>
                                    <p className="text-slate-500 text-xs">Weekly settlement cycles are highly predictable.</p>
                                </div>
                            </div>

                            <div className="flex items-start gap-3">
                                <div className="w-8 h-8 rounded-lg bg-violet-500/20 flex items-center justify-center flex-shrink-0">
                                    <svg className="w-4 h-4 text-violet-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
                                    </svg>
                                </div>
                                <div>
                                    <h5 className="text-white font-medium text-sm">Healthy EOD Balance</h5>
                                    <p className="text-slate-500 text-xs">Maintains &gt;₹32k avg daily balance.</p>
                                </div>
                            </div>
                        </div>

                        <button className="flex items-center gap-2 text-cyan-400 text-sm mt-6 hover:text-cyan-300 transition-colors">
                            View full factor analysis
                            <ArrowRight size={14} />
                        </button>
                    </div>

                    {/* Behavior Snapshot */}
                    <div className="bg-[#111827] border border-slate-800 rounded-xl p-6">
                        <h4 className="text-white font-semibold mb-5">Behavior Snapshot</h4>

                        <div className="grid grid-cols-2 gap-6">
                            {/* Volume Chart */}
                            <div>
                                <div className="flex items-center justify-between mb-3">
                                    <span className="text-xs text-slate-500 uppercase tracking-wider">6-Month Volume</span>
                                    <div className="flex items-center gap-3">
                                        <span className="flex items-center gap-1 text-xs text-slate-400">
                                            <span className="w-2 h-2 rounded-full bg-indigo-500"></span>
                                            Inflow
                                        </span>
                                        <span className="flex items-center gap-1 text-xs text-slate-400">
                                            <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                                            Outflow
                                        </span>
                                    </div>
                                </div>
                                <ResponsiveContainer width="100%" height={140}>
                                    <BarChart data={chartData} barGap={2}>
                                        <XAxis
                                            dataKey="month"
                                            axisLine={false}
                                            tickLine={false}
                                            tick={{ fill: '#64748B', fontSize: 10 }}
                                        />
                                        <Bar dataKey="inflow" fill="#6366F1" radius={[3, 3, 0, 0]} />
                                        <Bar dataKey="outflow" fill="#22D3EE" radius={[3, 3, 0, 0]} />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>

                            {/* Activity Heatmap */}
                            <div>
                                <div className="mb-3">
                                    <span className="text-xs text-slate-500 uppercase tracking-wider">Activity Heatmap</span>
                                </div>
                                <div className="flex">
                                    {/* Day labels */}
                                    <div className="flex flex-col gap-1.5 mr-2 text-[10px] text-slate-500">
                                        <span className="h-5 flex items-center">M</span>
                                        <span className="h-5 flex items-center">T</span>
                                        <span className="h-5 flex items-center">W</span>
                                        <span className="h-5 flex items-center">T</span>
                                        <span className="h-5 flex items-center">F</span>
                                        <span className="h-5 flex items-center">S</span>
                                        <span className="h-5 flex items-center">S</span>
                                    </div>
                                    {/* Heatmap grid */}
                                    <div className="grid grid-cols-7 gap-1.5 flex-1">
                                        {[0, 1, 2, 3, 4, 5, 6].map(row => (
                                            [0, 1, 2, 3, 4, 5, 6].map(col => {
                                                const idx = row * 7 + col;
                                                const cell = heatmapData[idx % heatmapData.length];
                                                return (
                                                    <div
                                                        key={`${row}-${col}`}
                                                        className="w-5 h-5 rounded-sm"
                                                        style={{ backgroundColor: cell.color }}
                                                    />
                                                );
                                            })
                                        )).flat()}
                                    </div>
                                </div>
                                {/* Column labels */}
                                <div className="flex mt-2 ml-6">
                                    {['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((day, i) => (
                                        <span key={i} className="flex-1 text-center text-[10px] text-slate-500">{day}</span>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
