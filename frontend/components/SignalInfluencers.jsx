'use client';

import { Users, Repeat, Clock } from 'lucide-react';

const iconMap = {
    users: Users,
    repeat: Repeat,
    clock: Clock,
};

export default function SignalInfluencers({ influencers }) {
    const defaultInfluencers = [
        {
            title: 'Diverse Payer Base',
            description: 'Inflows originate from >15 distinct sources monthly.',
            icon: 'users',
            color: '#06B6D4'
        },
        {
            title: 'Recurring Revenue Pattern',
            description: 'Regular monthly inflows detected from 3+ repeat payers.',
            icon: 'repeat',
            color: '#22C55E'
        },
        {
            title: 'Consistent Activity Window',
            description: 'Transactions cluster between 9AM-6PM on weekdays.',
            icon: 'clock',
            color: '#8B5CF6'
        }
    ];

    const items = influencers.length > 0 ? influencers : defaultInfluencers;

    return (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
            <h4 className="text-white font-semibold mb-4">Signal Influencers</h4>

            <div className="space-y-4">
                {items.map((item, index) => {
                    const Icon = iconMap[item.icon] || Users;
                    return (
                        <div key={index} className="flex items-start gap-3">
                            <div
                                className="p-2 rounded-lg"
                                style={{ backgroundColor: `${item.color}20` }}
                            >
                                <Icon size={18} style={{ color: item.color }} />
                            </div>
                            <div>
                                <h5 className="text-white font-medium text-sm">{item.title}</h5>
                                <p className="text-slate-400 text-xs mt-0.5">{item.description}</p>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
