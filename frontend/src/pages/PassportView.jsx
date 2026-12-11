import React, { useState, useEffect } from 'react';
import { 
  Award, 
  QrCode, 
  ShieldCheck, 
  Download, 
  Share2, 
  ExternalLink, 
  Printer, 
  Building2, 
  CheckCircle2, 
  Clock, 
  Layers, 
  Hash, 
  Eye, 
  Lock
} from 'lucide-react';

export default function PassportView({ batchCode, onSelectBatch, onOpenBuyerView }) {
  const [passportData, setPassportData] = useState(null);
  const [batches, setBatches] = useState([]);
  const [selectedCode, setSelectedCode] = useState(batchCode || 'QSA-1142');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/batches/')
      .then(r => r.json())
      .then(data => {
        setBatches(data);
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedCode) return;
    setLoading(true);

    fetch(`/api/passport/verify/${selectedCode}`)
      .then(r => r.json())
      .then(data => {
        setPassportData(data);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, [selectedCode]);

  const handlePrint = () => {
    window.print();
  };

  if (loading && !passportData) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-2 border-walnut border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const p = passportData || {};
  const metrics = p.inspection_metrics || {
    total_produced: 0,
    total_inspected: 0,
    honest_coverage_pct: 0,
    passed_units: 0,
    defects_found: 0,
    uninspected_units: 0
  };

  return (
    <div className="space-y-6 animate-fadeIn max-w-4xl mx-auto">
      {/* Top Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-cream/70 border border-sand p-4 rounded-2xl shadow-soft">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-walnut/10 border border-caramel/30 flex items-center justify-center text-walnut">
            <Award className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-serif font-bold text-lg text-espresso">Digital Quality Passport</h1>
            <p className="text-xs text-caramel">Slide 10 Specification · Verifiable Quality Trust Infrastructure</p>
          </div>
        </div>

        <div className="flex items-center space-x-2 flex-wrap">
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
                Batch {b.batch_code}
              </option>
            ))}
          </select>

          <button
            onClick={onOpenBuyerView}
            className="px-3.5 py-2 rounded-xl bg-walnut text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center space-x-1.5 transition-smooth shadow-sm"
          >
            <Eye className="w-3.5 h-3.5 text-sand" />
            <span>Simulate Buyer Scan</span>
          </button>

          <button
            onClick={handlePrint}
            className="p-2 rounded-xl bg-ivory border border-sand hover:bg-sand/30 text-espresso transition-smooth"
            title="Print Passport Certificate"
          >
            <Printer className="w-4 h-4 text-caramel" />
          </button>
        </div>
      </div>

      {/* Official Certificate Container (Classy Warm Ivory & Cream Style) */}
      <div className="bg-gradient-to-b from-creamyLight to-cream border-2 border-caramel/50 rounded-3xl p-6 sm:p-10 shadow-elevated relative overflow-hidden space-y-8">
        
        {/* Certificate Header */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-6 border-b-2 border-sand">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <span className="text-[11px] font-mono tracking-widest uppercase font-bold text-caramel">
                OFFICIAL BATCH RECORD
              </span>
              <span className="text-sand">·</span>
              <span className="text-[11px] font-mono text-walnut font-bold">{p.passport_code || `QSA-PASS-${selectedCode}`}</span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-serif font-bold text-espresso tracking-tight">
              Digital Quality Passport
            </h2>
            <p className="text-xs text-caramel font-medium">
              Under Tech4Bharat Initiative · Applied AI Systems Problem 4.2
            </p>
          </div>

          {/* Tamper Seal Badge */}
          <div className="flex items-center space-x-2 bg-passBg px-3.5 py-2 rounded-2xl border border-passGreen/40 shadow-sm">
            <ShieldCheck className="w-5 h-5 text-passGreen" />
            <div>
              <span className="block text-[10px] font-mono font-bold text-passGreen uppercase tracking-wider">
                {p.verification_status || 'NOT SEALED'}
              </span>
              <span className="block text-xs font-serif font-bold text-espresso">
                {p.signatures?.owner?.status || 'PENDING APPROVAL'}
              </span>
            </div>
          </div>
        </div>

        {/* Manufacturing & Product Credentials */}
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 text-xs">
          <div className="bg-ivory/80 border border-sand/80 p-3.5 rounded-xl">
            <span className="text-caramel block text-[10px] font-mono uppercase">Manufacturer</span>
            <span className="font-serif font-bold text-espresso text-sm mt-0.5 block">
              {p.manufacturer || 'Not recorded'}
            </span>
          </div>

          <div className="bg-ivory/80 border border-sand/80 p-3.5 rounded-xl">
            <span className="text-caramel block text-[10px] font-mono uppercase">Product Spec</span>
            <span className="font-serif font-bold text-espresso text-sm mt-0.5 block">
              {p.product?.name || 'Cotton fabric · 220 GSM'}
            </span>
            <span className="text-[10px] text-espresso/60 block">
              Spec: {p.product?.spec_version || 'v1.3 (approved)'}
            </span>
          </div>

          <div className="bg-ivory/80 border border-sand/80 p-3.5 rounded-xl">
            <span className="text-caramel block text-[10px] font-mono uppercase">Batch Code</span>
            <span className="font-mono font-bold text-espresso text-base mt-0.5 block">
              {p.batch_code || selectedCode}
            </span>
            <span className="text-[10px] text-espresso/60 block">Production Run</span>
          </div>

          <div className="bg-ivory/80 border border-sand/80 p-3.5 rounded-xl">
            <span className="text-caramel block text-[10px] font-mono uppercase">Coverage Achieved</span>
            <span className="font-mono font-bold text-walnut text-base mt-0.5 block">
              {metrics.honest_coverage_pct}%
            </span>
            <span className="text-[10px] text-passGreen font-medium block">
              {metrics.total_inspected} / {metrics.total_produced} units
            </span>
          </div>
        </div>

        {/* The Slide 10 Layout: Metrics Grid & Verified QR Code */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
          
          {/* Left: Honest Inspection Evidence Ledger (8 cols) */}
          <div className="md:col-span-8 space-y-4">
            <h3 className="font-serif font-bold text-sm text-espresso uppercase tracking-wide">
              Inspection Evidence Record
            </h3>

            <div className="grid grid-cols-3 gap-3 text-xs">
              <div className="bg-ivory border border-sand p-3.5 rounded-xl text-center">
                <span className="text-caramel block text-[10px] font-mono">PASSED UNITS</span>
                <span className="text-2xl font-serif font-bold text-passGreen block mt-1">
                  {metrics.passed_units}
                </span>
                <span className="text-[10px] text-espresso/60">Conforming Spec</span>
              </div>

              <div className="bg-ivory border border-sand p-3.5 rounded-xl text-center">
                <span className="text-caramel block text-[10px] font-mono">DEFECTS FOUND</span>
                <span className="text-2xl font-serif font-bold text-rejectRed block mt-1">
                  {metrics.defects_found}
                </span>
                <span className="text-[10px] text-espresso/60">Holes, stains, breaks</span>
              </div>

              <div className="bg-ivory border border-sand p-3.5 rounded-xl text-center">
                <span className="text-caramel block text-[10px] font-mono">NOT INSPECTED</span>
                <span className="text-2xl font-serif font-bold text-caramel block mt-1">
                  {metrics.uninspected_units}
                </span>
                <span className="text-[10px] text-espresso/60">Never claimed as pass</span>
              </div>
            </div>

            {/* Defect breakdown pills matching slide 10 */}
            <div className="bg-ivory border border-sand p-4 rounded-xl space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-espresso">Defects Breakdown on Record:</span>
                <span className="font-mono text-caramel font-semibold">{metrics.defects_found} total</span>
              </div>
              <div className="flex flex-wrap gap-2 text-xs">
                {Object.entries(p.defect_breakdown || {}).map(([type, count]) => (
                  <span key={type} className="px-2.5 py-1 rounded-lg bg-sand/40 border border-sand font-mono font-medium text-espresso capitalize">
                    {type.replace(/_/g, ' ')}: {count}
                  </span>
                ))}
                {Object.keys(p.defect_breakdown || {}).length === 0 && (
                  <span className="text-espresso/60">No defects recorded.</span>
                )}
              </div>
            </div>

            {/* Evidence Note */}
            <div className="bg-sand/30 border border-sand rounded-xl p-3 text-[11px] text-espresso/80 leading-relaxed font-sans">
              <strong>Evidence Guarantee:</strong> {metrics.total_inspected} photographic unit captures and anomaly heatmaps archived on local edge station. Uninspected units are honestly stated.
            </div>
          </div>

          {/* Right: Live Verifiable QR Code Block (4 cols) */}
          <div className="md:col-span-4 flex flex-col items-center justify-center p-6 bg-ivory border-2 border-sand rounded-2xl shadow-soft text-center space-y-3">
            <span className="text-[10px] font-mono font-bold text-caramel uppercase tracking-widest">
              SCAN TO VERIFY
            </span>

            {/* QR Code Container */}
            <div className="w-40 h-40 rounded-xl bg-ivory border border-sand p-2 shadow-inner flex items-center justify-center">
              {p.signatures?.owner?.signed ? (
                <img
                  src={`/api/passport/qr/${selectedCode}`}
                  alt={`QR Verification for Batch ${selectedCode}`}
                  className="w-full h-full object-contain"
                />
              ) : (
                <span className="text-[11px] text-caramel">QR is issued after owner approval</span>
              )}
            </div>

            <p className="text-[10px] text-caramel font-medium">
              Point smartphone camera to inspect full evidence trail
            </p>

            <a
              href={`/api/passport/qr/${selectedCode}`}
              download={`QualityPassport_${selectedCode}.png`}
              className="text-[11px] font-semibold text-walnut hover:text-darkWalnut flex items-center space-x-1"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download QR</span>
            </a>
          </div>

        </div>

        {/* Signatures & Cryptographic Attestation Footer */}
        <div className="pt-6 border-t-2 border-sand grid grid-cols-1 sm:grid-cols-2 gap-6 text-xs">
          
          <div className="space-y-1">
            <span className="text-[10px] font-mono uppercase text-caramel font-semibold">1. Line Quality Supervisor</span>
            <div className="flex items-center space-x-2 pt-1">
              <CheckCircle2 className="w-4 h-4 text-passGreen" />
              <div>
                <span className="font-bold text-espresso block">{p.signatures?.supervisor?.name || 'Not recorded'}</span>
                <span className="text-[10px] text-espresso/60 block">{p.signatures?.supervisor?.shift || 'Not recorded'}</span>
              </div>
            </div>
          </div>

          <div className="space-y-1">
            <span className="text-[10px] font-mono uppercase text-caramel font-semibold">2. Authorized Owner Sign-Off</span>
            <div className="flex items-center space-x-2 pt-1">
              <CheckCircle2 className="w-4 h-4 text-passGreen" />
              <div>
                <span className="font-bold text-espresso block">{p.signatures?.owner?.name || 'Not recorded'}</span>
                <span className="text-[10px] text-espresso/60 block">{p.signatures?.owner?.approved_at ? `Approved ${new Date(p.signatures.owner.approved_at + 'Z').toLocaleString()}` : 'Awaiting owner sign-off'}</span>
              </div>
            </div>
          </div>

        </div>

        {/* Tamper Hash Pill */}
        <div className="pt-2 flex flex-col sm:flex-row items-center justify-between text-[10px] text-espresso/60 font-mono gap-2 border-t border-sand/40">
          <div className="flex items-center space-x-1.5 overflow-hidden text-ellipsis max-w-full">
            <Lock className="w-3 h-3 text-caramel flex-shrink-0" />
            <span className="text-caramel">HMAC-SHA256:</span>
            <span className="truncate">{p.signatures?.cryptographic_hash || 'Not sealed yet (awaiting owner approval)'}</span>
          </div>
          <span className="text-caramel font-sans italic">
            "Inspection evidence, not statutory certification."
          </span>
        </div>

      </div>
    </div>
  );
}
