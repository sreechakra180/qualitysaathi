import React, { useState, useEffect } from 'react';
import { 
  FileText, 
  ShieldCheck, 
  AlertCircle, 
  CheckCircle2, 
  Layers, 
  Clock, 
  Award, 
  UserCheck, 
  ExternalLink,
  Camera,
  Check,
  Building2,
  Sparkles
} from 'lucide-react';

export default function BatchReport({ batchCode, onSelectBatch, onInspectBatch, onViewPassport }) {
  const [batches, setBatches] = useState([]);
  const [selectedCode, setSelectedCode] = useState(batchCode || 'QSA-1142');
  const [batchData, setBatchData] = useState(null);
  const [auditReport, setAuditReport] = useState(null);
  const [ownerName, setOwnerName] = useState('');
  const [isApproving, setIsApproving] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/batches/')
      .then(r => r.json())
      .then(data => {
        setBatches(data);
        if (data.length > 0 && !batchCode) {
          setSelectedCode(data[0].batch_code);
        }
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedCode) return;
    setLoading(true);

    Promise.all([
      fetch(`/api/batches/${selectedCode}`).then(r => r.json()),
      fetch(`/api/agents/documentation/report/${selectedCode}`).then(r => r.json())
    ])
      .then(([bData, docData]) => {
        setBatchData(bData);
        setAuditReport(docData);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, [selectedCode]);

  const handleOwnerApprove = async () => {
    setIsApproving(true);
    try {
      const res = await fetch(`/api/batches/${selectedCode}/owner-approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          owner_name: ownerName
        })
      });
      const data = await res.json();
      if (!res.ok) {
        alert(data.detail || 'Approval blocked');
        return;
      }
      
      // Refresh batch
      const updated = await fetch(`/api/batches/${selectedCode}`).then(r => r.json());
      setBatchData(updated);

      if (onViewPassport) {
        onViewPassport(selectedCode);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsApproving(false);
    }
  };

  if (loading && !batchData) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-2 border-walnut border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const produced = batchData?.total_units ?? 0;
  const inspected = batchData?.inspected_units ?? 0;
  const passed = batchData?.passed_units ?? 0;
  const defects = batchData?.defect_units ?? 0;
  const uninspected = Math.max(0, produced - inspected);
  const coverage = batchData?.coverage_pct ?? 0;

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Header with Batch Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-cream/70 border border-sand p-5 rounded-2xl shadow-soft">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-walnut/10 border border-caramel/30 flex items-center justify-center text-walnut">
            <FileText className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="font-serif font-bold text-lg text-espresso">Batch Inspection Report</h1>
              <span className="font-mono text-xs px-2 py-0.5 rounded bg-sand font-bold text-espresso">{selectedCode}</span>
            </div>
            <p className="text-xs text-caramel">Stage 6 & 7: Documentation Assembly · Honest Coverage · Owner Sign-Off</p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <select
            value={selectedCode}
            onChange={(e) => {
              setSelectedCode(e.target.value);
              if (onSelectBatch) onSelectBatch(e.target.value);
            }}
            className="bg-ivory text-xs font-mono font-bold text-espresso px-3 py-2 rounded-xl border border-sand outline-none cursor-pointer"
          >
            {batches.map(b => (
              <option key={b.batch_code} value={b.batch_code}>
                Batch {b.batch_code} — {b.product_name}
              </option>
            ))}
          </select>

          <button
            onClick={() => onInspectBatch(selectedCode)}
            className="px-3.5 py-2 rounded-xl bg-espresso text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center space-x-1.5 transition-smooth"
          >
            <Camera className="w-3.5 h-3.5 text-sand" />
            <span>Continue Inspecting</span>
          </button>
        </div>
      </div>

      {/* Slide 6 Preview Card: Honest Coverage Accounting */}
      <div className="bg-cream/60 border border-sand rounded-2xl p-6 shadow-soft space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-sand/60">
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-xs font-mono uppercase tracking-wider text-caramel font-semibold">Manufacturing Unit</span>
              <span className="text-sand">·</span>
              <span className="text-xs text-espresso font-medium flex items-center space-x-1">
                <Building2 className="w-3 h-3 text-walnut" />
                <span>{batchData?.manufacturer_name || 'Not recorded'}</span>
              </span>
            </div>
            <h2 className="text-xl font-serif font-bold text-espresso mt-1">
              Batch {batchData?.batch_code} · {batchData?.product?.name || 'Cotton fabric · 220 GSM'}
            </h2>
          </div>

          <div>
            {batchData?.owner_approved ? (
              <span className="px-3 py-1.5 rounded-full text-xs font-bold bg-passBg text-passGreen border border-passGreen/40 flex items-center space-x-1.5">
                <CheckCircle2 className="w-4 h-4" />
                <span>OWNER APPROVED · {batchData.owner_name}</span>
              </span>
            ) : (
              <span className="px-3 py-1.5 rounded-full text-xs font-bold bg-warnBg text-warnAmber border border-warnAmber/40 flex items-center space-x-1.5">
                <Clock className="w-4 h-4" />
                <span>PENDING OWNER SIGN-OFF</span>
              </span>
            )}
          </div>
        </div>

        {/* 4 Block Honest Coverage Breakdown (Per Slide 6 & 10) */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-ivory border border-sand p-4 rounded-xl">
            <span className="text-[11px] font-mono text-caramel uppercase block">Total Produced</span>
            <span className="text-2xl font-serif font-bold text-espresso mt-1 block">{produced} units</span>
            <span className="text-[10px] text-espresso/60 block">Planned batch order</span>
          </div>

          <div className="bg-ivory border border-sand p-4 rounded-xl">
            <span className="text-[11px] font-mono text-caramel uppercase block">Inspected Units</span>
            <div className="flex items-baseline space-x-1.5 mt-1">
              <span className="text-2xl font-serif font-bold text-espresso">{inspected}</span>
              <span className="text-xs font-mono font-bold text-walnut">({coverage}%)</span>
            </div>
            <span className="text-[10px] text-passGreen font-medium block">Photographs on record: {inspected}</span>
          </div>

          <div className="bg-ivory border border-sand p-4 rounded-xl">
            <span className="text-[11px] font-mono text-caramel uppercase block">Passed Units</span>
            <span className="text-2xl font-serif font-bold text-passGreen mt-1 block">{passed} units</span>
            <span className="text-[10px] text-espresso/60 block">Verified defect-free</span>
          </div>

          <div className="bg-ivory border border-sand p-4 rounded-xl">
            <span className="text-[11px] font-mono text-caramel uppercase block">Flagged Defects</span>
            <span className="text-2xl font-serif font-bold text-rejectRed mt-1 block">{defects} units</span>
            <span className="text-[10px] text-espresso/60 block">Holes, stains, breaks</span>
          </div>
        </div>

        {/* The Honest Reporting Guarantee Box (Slide 10 Quote) */}
        <div className="bg-sand/30 border border-sand rounded-xl p-4 flex items-start space-x-3">
          <AlertCircle className="w-5 h-5 text-walnut flex-shrink-0 mt-0.5" />
          <div className="text-xs text-espresso/80 space-y-1">
            <p className="font-semibold text-espresso">
              Honest Quality Coverage Guarantee: {uninspected} units not inspected.
            </p>
            <p className="text-[11px] leading-relaxed">
              "Coverage reported honestly — uninspected units are never marked as passed. What the buyer sees is exactly what was inspected: photographs, coverage, and defects included. Inspection evidence, not statutory certification."
            </p>
          </div>
        </div>

        {/* Defect Breakdown Ledger */}
        <div className="space-y-3">
          <h3 className="font-serif font-bold text-sm text-espresso">Defect Categorization</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            {Object.entries(batchData?.defect_breakdown || { holes: 7, stains: 5, broken_threads: 4 }).map(([type, count]) => (
              <div key={type} className="bg-ivory p-3 rounded-xl border border-sand flex items-center justify-between">
                <div>
                  <span className="capitalize font-semibold text-espresso block">{type.replace('_', ' ')}</span>
                  <span className="text-[10px] text-caramel font-mono">Surface AI Detected</span>
                </div>
                <span className="text-lg font-serif font-bold text-rejectRed">{count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Stage 7: Owner Approval Signature Gate */}
        <div className="mt-8 pt-6 border-t border-sand/80 bg-gradient-to-r from-cream via-creamyLight to-sand/40 p-6 rounded-2xl border border-sand">
          <div className="max-w-2xl space-y-4">
            <div className="flex items-center space-x-2">
              <Award className="w-5 h-5 text-walnut" />
              <h3 className="font-serif font-bold text-base text-espresso">Stage 7: Owner Sign-Off Gate</h3>
            </div>
            <p className="text-xs text-espresso/80 leading-relaxed">
              Authorised factory owner sign-off seals the batch record, generates the cryptographic SHA-256 tamper hash, and creates the buyer-accessible QR Quality Passport.
            </p>

            {batchData?.owner_approved ? (
              <div className="p-4 rounded-xl bg-passBg border border-passGreen/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center space-x-1.5 text-passGreen font-semibold text-xs">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Signed by Factory Owner: {batchData.owner_name}</span>
                  </div>
                  <p className="text-[11px] text-passGreen/80">
                    Timestamp: {new Date(batchData.owner_approved_at || Date.now()).toLocaleString()}
                  </p>
                </div>
                <button
                  onClick={() => onViewPassport(selectedCode)}
                  className="px-4 py-2 rounded-xl bg-walnut text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center space-x-1.5 transition-smooth"
                >
                  <span>Open Digital Passport</span>
                  <ExternalLink className="w-3.5 h-3.5 text-sand" />
                </button>
              </div>
            ) : (
              <div className="flex flex-col sm:flex-row items-center gap-3 pt-2">
                <div className="w-full sm:w-64">
                  <input
                    type="text"
                    value={ownerName}
                    onChange={(e) => setOwnerName(e.target.value)}
                    placeholder="Owner full name"
                    className="w-full text-xs px-3.5 py-2.5 rounded-xl bg-ivory border border-sand outline-none focus:border-walnut"
                  />
                </div>
                <button
                  onClick={handleOwnerApprove}
                  disabled={isApproving || !ownerName.trim()}
                  className="w-full sm:w-auto px-5 py-2.5 rounded-xl bg-walnut text-ivory hover:bg-darkWalnut text-xs font-bold flex items-center justify-center space-x-2 transition-smooth shadow-md disabled:opacity-50"
                >
                  <UserCheck className="w-4 h-4 text-sand" />
                  <span>{isApproving ? 'Generating Passport...' : 'Sign Off & Issue Digital Passport'}</span>
                </button>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
