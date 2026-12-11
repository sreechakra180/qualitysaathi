import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import InspectionStation from './pages/InspectionStation';
import VideoInspection from './pages/VideoInspection';
import BatchReport from './pages/BatchReport';
import PassportView from './pages/PassportView';
import BuyerView from './pages/BuyerView';
import AgentsCopilot from './pages/AgentsCopilot';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [selectedBatchCode, setSelectedBatchCode] = useState('QSA-1142');
  const [isOfflineSimulated, setIsOfflineSimulated] = useState(false);
  const [syncCount, setSyncCount] = useState(0);

  // QR deep link: /?verify=QSA-1142 opens the buyer verification view directly
  useEffect(() => {
    const code = new URLSearchParams(window.location.search).get('verify');
    if (code) {
      setSelectedBatchCode(code);
      setActiveTab('buyer');
    }
  }, []);

  // Sync state poll
  useEffect(() => {
    fetch('/api/sync/status')
      .then(res => res.json())
      .then(data => {
        setIsOfflineSimulated(!data.network.is_online);
        setSyncCount(data.pending_sync_queue || 0);
      })
      .catch(() => {});
  }, []);

  const toggleOffline = async () => {
    const nextState = !isOfflineSimulated;
    try {
      const res = await fetch('/api/sync/toggle-network', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_online: !nextState })
      });
      const data = await res.json();
      setIsOfflineSimulated(!data.is_online);
    } catch (e) {
      setIsOfflineSimulated(nextState);
    }
  };

  return (
    <div className="min-h-screen bg-ivory text-espresso flex flex-col font-sans selection:bg-sand selection:text-espresso">
      {/* Top Banner: Tech4Bharat Vice President Initiative */}
      <div className="bg-espresso text-ivory text-xs py-2 px-4 border-b border-caramel/30 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <span className="inline-block w-2 h-2 rounded-full bg-caramel animate-pulse"></span>
          <span className="font-semibold tracking-wide text-sand">TECH4BHARAT 2026 · GAVS HACKATHON</span>
          <span className="hidden sm:inline text-caramel/80">|</span>
          <span className="hidden sm:inline text-ivory/80 font-medium">Problem 4.2 · Applied AI Systems · Industrial Manufacturing</span>
        </div>
        <div className="flex items-center space-x-3 text-xs">
          <button 
            onClick={toggleOffline}
            className={`px-2.5 py-0.5 rounded-full text-[11px] font-medium border transition-colors ${
              isOfflineSimulated 
                ? 'bg-amber-900/40 text-amber-200 border-amber-600/50' 
                : 'bg-emerald-900/40 text-emerald-200 border-emerald-600/50'
            }`}
            title="Click to simulate zero-internet shop-floor mode"
          >
            {isOfflineSimulated ? '⚡ Offline Station Mode' : '● Edge Connected'}
          </button>
          <span className="hidden md:inline text-caramel/80 font-serif italic">
            "Detect Defects. Prove Quality. Unlock Bigger Markets."
          </span>
        </div>
      </div>

      {/* Main Navigation Bar */}
      <Navbar 
        activeTab={activeTab} 
        setActiveTab={setActiveTab} 
        selectedBatchCode={selectedBatchCode}
        isOffline={isOfflineSimulated}
      />

      {/* Content Container */}
      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activeTab === 'dashboard' && (
          <Dashboard 
            onNavigate={(tab, batchCode) => {
              if (batchCode) setSelectedBatchCode(batchCode);
              setActiveTab(tab);
            }} 
          />
        )}
        {activeTab === 'inspection' && (
          <InspectionStation 
            batchCode={selectedBatchCode}
            onBatchChange={setSelectedBatchCode}
            onViewReport={() => setActiveTab('batches')}
          />
        )}
        {activeTab === 'video' && (
          <VideoInspection 
            batchCode={selectedBatchCode}
          />
        )}
        {activeTab === 'batches' && (
          <BatchReport 
            batchCode={selectedBatchCode}
            onSelectBatch={setSelectedBatchCode}
            onInspectBatch={(code) => {
              setSelectedBatchCode(code);
              setActiveTab('inspection');
            }}
            onViewPassport={(code) => {
              setSelectedBatchCode(code);
              setActiveTab('passport');
            }}
          />
        )}
        {activeTab === 'passport' && (
          <PassportView 
            batchCode={selectedBatchCode}
            onSelectBatch={setSelectedBatchCode}
            onOpenBuyerView={() => setActiveTab('buyer')}
          />
        )}
        {activeTab === 'copilot' && (
          <AgentsCopilot 
            batchCode={selectedBatchCode} 
          />
        )}
        {activeTab === 'buyer' && (
          <BuyerView 
            batchCode={selectedBatchCode}
            onBack={() => setActiveTab('passport')}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="bg-cream border-t border-sand py-6 text-center text-xs text-caramel">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div className="flex items-center space-x-2">
            <span className="font-serif font-bold text-espresso text-sm tracking-tight">QualitySaathi AI</span>
            <span className="text-sand">·</span>
            <span>Offline-First Visual Quality Intelligence & Digital Passport for Bharat MSMEs</span>
          </div>
          <div className="text-[11px] text-espresso/60 font-mono">
            Normal-only anomaly model · OpenCV quality gates · 3 bounded agents · Local edge node
          </div>
        </div>
      </footer>
    </div>
  );
}
