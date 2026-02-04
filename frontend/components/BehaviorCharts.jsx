'use client';

import { BarChart, Bar, XAxis, ResponsiveContainer } from 'recharts';

const defaultVolumeData = [
    { month: 'AUG', inflow: 45, outflow: 38 },
    { month: 'SEP', inflow: 52, outflow: 42 },
    { month: 'OCT', inflow: 48, outflow: 40 },
    { month: 'NOV', inflow: 60, outflow: 45 },
    { month: 'DEC', inflow: 55, outflow: 48 },
    { month: 'JAN', inflow: 65, outflow: 50 },
];

const defaultHeatmapData = Array.from({ length: 35 }, (_, i) => ({
    day: ['M', 'T', 'W', 'T', 'F', 'S', 'S'][i % 7],
    week: Math.floor(i / 7),
    intensity: Math.random(),
    color: `hsl(${180 + Math.random() * 30}, 80%, ${40 + Math.random() * 30}%)`
}));

function VolumeChart({ data }) {
    const chartData = data && data.length > 0 ? data : defaultVolumeData;

    return (
        <div>
            <h5 className="text-slate-400 text-xs mb-3">6-Month Volume Trend</h5>
            <ResponsiveContainer width="100%" height={120}>
                <BarChart data={chartData} barGap={2}>
                    <XAxis
                        dataKey="month"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#94A3B8', fontSize: 10 }}
                    />
                    <Bar dataKey="inflow" fill="#6366F1" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="outflow" fill="#475569" radius={[3, 3, 0, 0]} />
                </BarChart>
            </ResponsiveContainer>
            <div className="flex items-center gap-4 mt-2">
                <span className="flex items-center gap-1.5 text-xs text-slate-400">
                    <span className="w-2.5 h-2.5 bg-indigo-500 rounded" />
                    Inflow
                </span>
                <span className="flex items-center gap-1.5 text-xs text-slate-400">
                    <span className="w-2.5 h-2.5 bg-slate-600 rounded" />
                    Outflow
                </span>
            </div>
        </div>
    );
}

function ActivityHeatmap({ data }) {
    const heatmapData = data && data.length > 0 ? data : defaultHeatmapData;

    return (
        <div>
            <h5 className="text-slate-400 text-xs mb-3">Weekly Activity Pattern</h5>
            <div className="grid grid-cols-7 gap-1">
                {heatmapData.map((cell, index) => (
                    <div
                        key={index}
                        className="aspect-square rounded-sm hover:opacity-80 transition-opacity cursor-pointer"
                        style={{ backgroundColor: cell.color }}
                        title={`${cell.day} - Week ${cell.week + 1}`}
                    />
                ))}
            </div>
            <div className="flex justify-between mt-2">
                {['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((day, i) => (
                    <span key={i} className="text-[10px] text-slate-500 w-full text-center">{day}</span>
                ))}
            </div>
        </div>
    );
}

export default function BehaviorCharts({ charts }) {
    return (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
            <h4 className="text-white font-semibold mb-4">Behavior Snapshot</h4>

            <div className="space-y-6">
                <VolumeChart data={charts?.volume_6month} />
                <ActivityHeatmap data={charts?.activity_heatmap} />
            </div>
        </div>
    );
}
