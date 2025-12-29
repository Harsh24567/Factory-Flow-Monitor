import { FileCode, Download, Terminal, Database, Server, FileText, Clock, Users, BarChart3 } from "lucide-react";

const Index = () => {
  const files = [
    { name: "app.py", desc: "Main Flask application with API endpoints", icon: Server },
    { name: "init_db.py", desc: "Database initialization with sample data", icon: Database },
    { name: "templates/base.html", desc: "Base HTML template with navigation", icon: FileCode },
    { name: "templates/dashboard.html", desc: "Real-time dashboard page", icon: BarChart3 },
    { name: "templates/daily_report.html", desc: "Daily attendance report page", icon: FileText },
    { name: "README.md", desc: "Setup instructions and documentation", icon: FileText },
  ];

  const endpoints = [
    { method: "GET", path: "/api/status", desc: "Currently active operators" },
    { method: "GET", path: "/api/logs/today", desc: "Today's attendance logs" },
    { method: "GET", path: "/api/operators", desc: "All active operators" },
    { method: "GET", path: "/api/export/today", desc: "Export CSV report" },
  ];

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      {/* Header */}
      <header className="border-b border-slate-700 bg-slate-800/50">
        <div className="container mx-auto px-6 py-8">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-lg bg-emerald-500/20 text-emerald-400">
              <Server className="w-8 h-8" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-white">Factory Attendance System</h1>
              <p className="text-slate-400 mt-1">Flask Backend + Industrial Dashboard</p>
            </div>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-10">
        {/* Notice Banner */}
        <div className="mb-10 p-6 rounded-xl bg-amber-500/10 border border-amber-500/30">
          <div className="flex items-start gap-4">
            <div className="p-2 rounded-lg bg-amber-500/20 text-amber-400">
              <Download className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-amber-300">Download & Run Locally</h2>
              <p className="text-slate-300 mt-1">
                This Flask application cannot run in Lovable's preview. Download the files from the 
                <strong className="text-white"> flask-attendance-system/</strong> folder and run on your Python server.
              </p>
            </div>
          </div>
        </div>

        {/* Quick Start */}
        <section className="mb-10">
          <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
            <Terminal className="w-5 h-5 text-emerald-400" />
            Quick Start
          </h2>
          <div className="bg-slate-800 rounded-xl border border-slate-700 overflow-hidden">
            <div className="p-1 bg-slate-700/50 flex gap-1.5">
              <div className="w-3 h-3 rounded-full bg-red-500/70" />
              <div className="w-3 h-3 rounded-full bg-yellow-500/70" />
              <div className="w-3 h-3 rounded-full bg-green-500/70" />
            </div>
            <pre className="p-6 text-sm overflow-x-auto">
              <code className="text-slate-300">
{`# 1. Install Flask
pip install flask

# 2. Initialize database with sample data
python init_db.py

# 3. Run the server
python app.py

# Server starts at: http://localhost:5000`}
              </code>
            </pre>
          </div>
        </section>

        {/* Generated Files */}
        <section className="mb-10">
          <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
            <FileCode className="w-5 h-5 text-emerald-400" />
            Generated Files
          </h2>
          <div className="grid md:grid-cols-2 gap-4">
            {files.map((file) => (
              <div
                key={file.name}
                className="p-4 rounded-xl bg-slate-800 border border-slate-700 hover:border-slate-600 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-slate-700">
                    <file.icon className="w-5 h-5 text-emerald-400" />
                  </div>
                  <div>
                    <p className="font-mono text-sm text-white">{file.name}</p>
                    <p className="text-sm text-slate-400">{file.desc}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* API Endpoints */}
        <section className="mb-10">
          <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
            <Server className="w-5 h-5 text-emerald-400" />
            API Endpoints
          </h2>
          <div className="bg-slate-800 rounded-xl border border-slate-700 overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-700/50">
                  <th className="text-left px-6 py-3 text-slate-300 font-medium">Method</th>
                  <th className="text-left px-6 py-3 text-slate-300 font-medium">Endpoint</th>
                  <th className="text-left px-6 py-3 text-slate-300 font-medium">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {endpoints.map((ep) => (
                  <tr key={ep.path} className="hover:bg-slate-700/30">
                    <td className="px-6 py-4">
                      <span className="px-2 py-1 rounded text-xs font-bold bg-emerald-500/20 text-emerald-400">
                        {ep.method}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-mono text-white">{ep.path}</td>
                    <td className="px-6 py-4 text-slate-400">{ep.desc}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Features */}
        <section className="mb-10">
          <h2 className="text-xl font-bold text-white mb-4">Dashboard Features</h2>
          <div className="grid md:grid-cols-3 gap-4">
            <div className="p-6 rounded-xl bg-slate-800 border border-slate-700">
              <div className="p-3 rounded-lg bg-blue-500/20 text-blue-400 w-fit mb-4">
                <Clock className="w-6 h-6" />
              </div>
              <h3 className="font-semibold text-white">Real-time Updates</h3>
              <p className="text-sm text-slate-400 mt-2">
                Auto-refresh every 10 seconds to show current operator status
              </p>
            </div>
            <div className="p-6 rounded-xl bg-slate-800 border border-slate-700">
              <div className="p-3 rounded-lg bg-purple-500/20 text-purple-400 w-fit mb-4">
                <Users className="w-6 h-6" />
              </div>
              <h3 className="font-semibold text-white">Operator Tracking</h3>
              <p className="text-sm text-slate-400 mt-2">
                View active operators, departments, and shift durations
              </p>
            </div>
            <div className="p-6 rounded-xl bg-slate-800 border border-slate-700">
              <div className="p-3 rounded-lg bg-orange-500/20 text-orange-400 w-fit mb-4">
                <Download className="w-6 h-6" />
              </div>
              <h3 className="font-semibold text-white">CSV Export</h3>
              <p className="text-sm text-slate-400 mt-2">
                Download daily attendance reports for record keeping
              </p>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-700 bg-slate-800/30">
        <div className="container mx-auto px-6 py-6 text-center text-sm text-slate-500">
          Factory Attendance System — Industrial Grade Dashboard
        </div>
      </footer>
    </div>
  );
};

export default Index;
