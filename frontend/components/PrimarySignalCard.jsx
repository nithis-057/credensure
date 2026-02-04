'use client';

export default function PrimarySignalCard({ probability }) {
    const radius = 45;
    const circumference = 2 * Math.PI * radius;
    const strokeDashoffset = circumference - (probability / 100) * circumference;

    return (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
            <h4 className="text-slate-400 text-sm mb-4">Business Intent Probability</h4>

            <div className="flex items-center gap-6">
                {/* Circular Gauge */}
                <div className="relative">
                    <svg width="110" height="110" className="-rotate-90">
                        {/* Background circle */}
                        <circle
                            cx="55"
                            cy="55"
                            r={radius}
                            fill="none"
                            stroke="#334155"
                            strokeWidth="8"
                        />
                        {/* Progress circle */}
                        <circle
                            cx="55"
                            cy="55"
                            r={radius}
                            fill="none"
                            stroke="#6366F1"
                            strokeWidth="8"
                            strokeLinecap="round"
                            strokeDasharray={circumference}
                            strokeDashoffset={strokeDashoffset}
                            className="transition-all duration-500"
                        />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                        <span className="text-3xl font-bold text-white">{probability}%</span>
                    </div>
                </div>

                {/* Description */}
                <div className="flex-1">
                    <p className="text-slate-300 text-sm leading-relaxed">
                        High likelihood of <span className="text-white font-medium">sustained business activity</span> based on transaction patterns and behavioral signals.
                    </p>
                    <div className="mt-3 flex items-center gap-2">
                        <span className="text-xs text-slate-500">Confidence:</span>
                        <span className="text-xs text-green-400">High</span>
                    </div>
                </div>
            </div>
        </div>
    );
}
