'use client';

import { User, BadgeCheck, Store } from 'lucide-react';

export default function UserContextCard({ userData }) {
    return (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
            <div className="flex items-center gap-4">
                {/* Avatar */}
                <div className="w-14 h-14 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-full flex items-center justify-center">
                    <User className="text-white" size={24} />
                </div>

                {/* Info */}
                <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                        <h3 className="text-lg font-semibold text-white">{userData.user_id}</h3>
                        <span className="bg-indigo-500/20 text-indigo-400 text-xs px-2 py-0.5 rounded">
                            {userData.profile_type || 'Retail Merchant'}
                        </span>
                    </div>
                    <div className="flex items-center gap-3 text-sm text-slate-400">
                        <span className="flex items-center gap-1">
                            <Store size={14} />
                            {userData.transaction_count || 0} transactions
                        </span>
                        <span className="flex items-center gap-1 text-green-400">
                            <BadgeCheck size={14} />
                            KYC Verified
                        </span>
                    </div>
                </div>
            </div>
        </div>
    );
}
