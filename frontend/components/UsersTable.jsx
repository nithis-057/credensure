'use client';

export default function UsersTable({ users, loading, onUserClick }) {
    if (loading) {
        return (
            <div className="p-8 text-center text-slate-400">
                Loading users...
            </div>
        );
    }

    if (users.length === 0) {
        return (
            <div className="p-8 text-center text-slate-400">
                No users analyzed yet. Click "Add AA File" to get started.
            </div>
        );
    }

    return (
        <div className="overflow-x-auto">
            <table className="w-full">
                <thead>
                    <tr className="text-left text-slate-400 text-sm">
                        <th className="px-4 py-3 font-medium">User ID</th>
                        <th className="px-4 py-3 font-medium">Profile</th>
                        <th className="px-4 py-3 font-medium">Intent</th>
                        <th className="px-4 py-3 font-medium">Stability</th>
                        <th className="px-4 py-3 font-medium">Risk Flags</th>
                        <th className="px-4 py-3 font-medium">Analyzed</th>
                    </tr>
                </thead>
                <tbody>
                    {users.map((user) => (
                        <tr
                            key={user.user_id}
                            onClick={() => onUserClick(user.user_id)}
                            className="border-t border-slate-700 hover:bg-slate-700/50 cursor-pointer transition-colors"
                        >
                            <td className="px-4 py-3 text-white font-medium">{user.user_id}</td>
                            <td className="px-4 py-3 text-slate-300">{user.profile_type}</td>
                            <td className="px-4 py-3">
                                <span className="text-indigo-400 font-medium">{user.business_intent}%</span>
                            </td>
                            <td className="px-4 py-3">
                                <span className={`px-2 py-1 rounded text-xs font-medium ${user.stability === 'High' ? 'bg-green-500/20 text-green-400' :
                                        user.stability === 'Medium' ? 'bg-yellow-500/20 text-yellow-400' :
                                            'bg-red-500/20 text-red-400'
                                    }`}>
                                    {user.stability}
                                </span>
                            </td>
                            <td className="px-4 py-3 text-slate-300">{user.risk_flags}</td>
                            <td className="px-4 py-3 text-slate-400 text-sm">{user.analyzed_date}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}
