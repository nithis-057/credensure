'use client';

import { TrendingUp, Wallet, AlertTriangle } from 'lucide-react';

function TrustCard({ icon: Icon, title, level, detail, progress, color }) {
    return (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
            <div className="flex items-center gap-3 mb-3">
                <div className={`p-2 rounded-lg ${color}`}>
                    <Icon size={18} />
                </div>
                <div>
                    <h4 className="text-slate-400 text-xs">{title}</h4>
                    <p className="text-white font-semibold">{level}</p>
                </div>
            </div>

            {/* Progress bar */}
            <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden mb-2">
                <div
                    className="h-full bg-indigo-500 rounded-full transition-all duration-500"
                    style={{ width: `${progress}%` }}
                />
            </div>

            <p className="text-slate-400 text-xs">{detail}</p>
        </div>
    );
}

export default function TrustCards({ incomeStability, cashReliability, riskFlags }) {
    return (
        <div className="grid grid-cols-1 gap-4">
            <TrustCard
                icon={TrendingUp}
                title="Income Stability"
                level={incomeStability?.level || 'High'}
                detail={incomeStability?.trend || '+12% vs peer'}
                progress={incomeStability?.progress || 85}
                color="bg-green-500/20 text-green-400"
            />

            <TrustCard
                icon={Wallet}
                title="Cash Reliability"
                level={cashReliability?.level || 'Med-High'}
                detail={cashReliability?.detail || 'Consistent buffer'}
                progress={cashReliability?.progress || 70}
                color="bg-cyan-500/20 text-cyan-400"
            />

            <TrustCard
                icon={AlertTriangle}
                title="Risk Flags"
                level={riskFlags?.level || 'None'}
                detail={riskFlags?.detail || '0 NSF events (90d)'}
                progress={100 - (riskFlags?.count || 0) * 10}
                color="bg-amber-500/20 text-amber-400"
            />
        </div>
    );
}
