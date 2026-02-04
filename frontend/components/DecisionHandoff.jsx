'use client';

import { Flag, MessageSquare, ArrowRight } from 'lucide-react';

export default function DecisionHandoff({ onDecision }) {
    return (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
            <h4 className="text-white font-semibold mb-4">Decision Handoff</h4>
            <p className="text-slate-400 text-sm mb-4">
                Review complete. Choose an action to proceed with this application.
            </p>

            <div className="space-y-3">
                <button
                    onClick={() => onDecision('flag')}
                    className="w-full flex items-center justify-center gap-2 bg-amber-500/20 hover:bg-amber-500/30 text-amber-400 py-2.5 rounded-lg transition-colors"
                >
                    <Flag size={16} />
                    Flag for Review
                </button>

                <button
                    onClick={() => onDecision('request-info')}
                    className="w-full flex items-center justify-center gap-2 bg-slate-700 hover:bg-slate-600 text-slate-200 py-2.5 rounded-lg transition-colors"
                >
                    <MessageSquare size={16} />
                    Request Info
                </button>

                <button
                    onClick={() => onDecision('continue')}
                    className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white py-2.5 rounded-lg transition-colors"
                >
                    <ArrowRight size={16} />
                    Continue to Underwriting
                </button>
            </div>
        </div>
    );
}
