import React from 'react';
import { 
  Camera, 
  FileText, 
  QrCode, 
  Sparkles, 
  Eye, 
  BarChart3, 
  CheckCircle2, 
  Video,
  Wifi, 
  WifiOff 
} from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab, selectedBatchCode, isOffline }) {
  const navItems = [
    { id: 'dashboard', label: 'Factory KPI', icon: BarChart3 },
    { id: 'inspection', label: 'Single Unit', icon: Camera },
    { id: 'video', label: 'Conveyor Video Stream', icon: Video },
    { id: 'batches', label: 'Batch Records', icon: FileText },
    { id: 'passport', label: 'Quality Passport', icon: QrCode },
    { id: 'copilot', label: 'AI Copilot', icon: Sparkles },
    { id: 'buyer', label: 'Buyer Scan Portal', icon: Eye },
  ];

  return (
    <header className="bg-cream/90 backdrop-blur-md sticky top-0 z-40 border-b border-sand shadow-soft">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo Brand */}
          <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveTab('dashboard')}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-walnut to-darkWalnut flex items-center justify-center text-ivory font-serif font-bold text-xl shadow-md border border-caramel/40">
              QS
            </div>
            <div>
              <div className="flex items-center space-x-1.5">
                <span className="font-serif font-bold text-xl text-espresso tracking-tight">QualitySaathi</span>
                <span className="text-xs px-1.5 py-0.5 rounded bg-sand text-darkWalnut font-mono font-semibold uppercase tracking-wider">AI</span>
              </div>
              <p className="text-[10px] text-caramel tracking-wide uppercase font-medium">Edge Inspection Station</p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="hidden md:flex space-x-1 bg-ivory/80 p-1 rounded-xl border border-sand">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg text-xs font-semibold transition-smooth ${
                    isActive
                      ? 'bg-walnut text-ivory shadow-sm'
                      : 'text-espresso/70 hover:text-espresso hover:bg-cream'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-sand' : 'text-caramel'}`} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Active Batch Indicator */}
          <div className="flex items-center space-x-3">
            <div className="hidden sm:flex flex-col text-right">
              <span className="text-[10px] text-caramel uppercase tracking-wider font-semibold">Active Batch</span>
              <span className="text-xs font-mono font-bold text-espresso">{selectedBatchCode}</span>
            </div>
            <button
              onClick={() => setActiveTab('inspection')}
              className="px-3.5 py-2 rounded-xl bg-espresso text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center space-x-2 transition-smooth shadow-sm"
            >
              <Camera className="w-3.5 h-3.5 text-sand" />
              <span>Capture Line</span>
            </button>
          </div>
        </div>

        {/* Mobile Navigation bar */}
        <div className="md:hidden flex overflow-x-auto py-2 space-x-1 border-t border-sand/60">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-smooth ${
                  isActive
                    ? 'bg-walnut text-ivory font-semibold'
                    : 'text-espresso/70 hover:bg-cream'
                }`}
              >
                <Icon className="w-3 h-3" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      </div>
    </header>
  );
}
