'use client';

import { useEffect, useState } from 'react';

interface AuditLog {
  id: number;
  command_executed: string;
  timestamp: string;
  status: string;
  user_id: number;
}

export default function Home() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    // Authenticate and fetch logs
    // In a real app, auth is handled via context/middleware.
    // Here we simulate login to get token then fetch.
    const loginAndFetch = async () => {
      try {
        // Hardcoded login for demo
        const loginRes = await fetch('http://localhost:8000/token', {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({
            'username': 'client_user',
            'password': 'client_password',
          })
        });

        if (!loginRes.ok) throw new Error("Login failed");

        const loginData = await loginRes.json();
        setToken(loginData.access_token);

        const logsRes = await fetch('http://localhost:8000/audit?limit=20', {
          headers: { 'Authorization': `Bearer ${loginData.access_token}` }
        });

        if (logsRes.ok) {
          const data = await logsRes.json();
          setLogs(data);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    loginAndFetch();
  }, []);

  return (
    <main className="flex min-h-screen flex-col items-center justify-between p-24 bg-gray-900 text-white">
      <div className="z-10 max-w-5xl w-full flex-col items-center justify-between font-mono text-sm lg:flex">
        <h1 className="text-4xl font-bold mb-8">Personal Voice Assistant Dashboard</h1>

        <div className="w-full bg-gray-800 rounded-lg p-6 shadow-xl">
          <h2 className="text-2xl font-semibold mb-4 border-b border-gray-700 pb-2">Audit Logs</h2>

          {loading ? (
            <p>Loading...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="text-gray-400 border-b border-gray-700">
                    <th className="py-2">ID</th>
                    <th className="py-2">Command</th>
                    <th className="py-2">Status</th>
                    <th className="py-2">Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log) => (
                    <tr key={log.id} className="border-b border-gray-800 hover:bg-gray-700/50">
                      <td className="py-2">{log.id}</td>
                      <td className="py-2 font-medium text-blue-400">{log.command_executed}</td>
                      <td className={`py-2 ${log.status === 'success' ? 'text-green-400' : 'text-red-400'}`}>
                        {log.status}
                      </td>
                      <td className="py-2 text-gray-500">{new Date(log.timestamp).toLocaleString()}</td>
                    </tr>
                  ))}
                  {logs.length === 0 && (
                    <tr><td colSpan={4} className="py-4 text-center text-gray-500">No logs found</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
