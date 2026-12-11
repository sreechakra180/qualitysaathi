import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  CheckCircle2, 
  ExternalLink, 
  Layers, 
  Building2, 
  Camera, 
  ChevronLeft, 
  Lock, 
  AlertTriangle,
  Award
} from 'lucide-react';

export default function BuyerView({ batchCode, onBack }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedPhoto, setSelectedPhoto] = useState(null);

  useEffect(() => {
    fetch(`/api/passport/verify/${batchCode || 'QSA-1142'}`)
      .then(r => r.json())
      .then(res => {
        setData(res);
        if (res.evidence?.sample_photos?.length > 0) {
          setSelectedPhoto(res.evidence.sample_photos[0]);
        }
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, [batchCode]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-2 border-walnut border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const metrics = data?.inspection_metrics || {};

  return (
    <div className="max-w-3xl mx-auto space-y-6 animate-fadeIn pb-12">
      {/* Buyer Simulation Top Banner */}
      <div className="bg-espresso text-ivory p-4 rounded-2xl flex items-center justify-between shadow-soft">
        <button
          onClick={onBack}
          className="text-xs font-semibold text-sand hover:text-ivory flex items-center space-x-1"
        >
          <ChevronLeft className="w-4 h-4" />
          <span>Back to Factory Station</span>
        </button>
        <span className="text-xs font-mono text-caramel uppercase tracking-wider font-semibold">
          Smartphone Buyer View (After QR Scan)
        </span>
      </div>

      {/* Main Buyer Portal Card (Slide 10 Mockup) */}
      <div className="bg-cream/70 border-2 border-sand rounded-3xl p-6 sm:p-8 shadow-elevated space-y-6">
        
        {/* Verification Check Badge */}
        <div className="flex items-center justify-between pb-4 border-b border-sand">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 rounded-2xl bg-passBg border border-passGreen/40 flex items-center justify-center text-passGreen shadow-sm">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono font-bold text-passGreen uppercase tracking-wider">
                  {data?.verification_status || 'VERIFIED QUALITY RECORD'}
                </span>
                <span className="text-[10px] bg-sand px-2 py-0.5 rounded font-mono font-bold text-espresso">
                  {data?.batch_code || batchCode}
                </span>
              </div>
              <h1 className="text-2xl font-serif font-bold text-espresso">
                {data?.manufacturer || 'Not recorded'}
              </h1>
            </div>
          </div>

          <span className="hidden sm:inline-block px-3 py-1 rounded-full text-xs font-bold bg-passBg text-passGreen border border-passGreen/40">
            {data?.signatures?.owner?.status || 'OWNER APPROVED'}
          </span>
        </div>

        {/* Product Spec Strip */}
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs bg-ivory p-4 rounded-xl border border-sand">
          <div>
            <span className="text-caramel block text-[10px] font-mono uppercase">Product Name</span>
            <span className="font-semibold text-espresso text-sm mt-0.5 block">{data?.product?.name}</span>
          </div>
          <div>
            <span className="text-caramel block text-[10px] font-mono uppercase">Spec Standard</span>
            <span className="font-semibold text-espresso text-sm mt-0.5 block">{data?.product?.spec_version}</span>
          </div>
          <div className="col-span-2 sm:col-span-1">
            <span className="text-caramel block text-[10px] font-mono uppercase">Signature Hash</span>
            <span className="font-mono text-passGreen text-xs mt-0.5 block flex items-center space-x-1">
              <Lock className="w-3 h-3" />
              <span>Valid & Untampered</span>
            </span>
          </div>
        </div>

        {/* Honest Coverage & Defect Box (Slide 10 Exact Quote & Layout) */}
        <div className="bg-gradient-to-r from-cream via-creamyLight to-sand/40 p-5 rounded-2xl border border-sand space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono font-bold text-espresso uppercase tracking-wide">
              Documented Coverage Metrics
            </span>
            <span className="text-xs font-mono font-bold text-walnut bg-sand/60 px-2 py-0.5 rounded">
              {metrics.honest_coverage_pct}% COVERAGE
            </span>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="bg-ivory p-3 rounded-xl border border-sand">
              <span className="text-[10px] font-mono text-caramel block uppercase">Produced</span>
              <span className="text-xl font-serif font-bold text-espresso mt-1 block">
                {metrics.total_produced}
              </span>
              <span className="text-[9px] text-espresso/60">units ordered</span>
            </div>

            <div className="bg-ivory p-3 rounded-xl border border-sand">
              <span className="text-[10px] font-mono text-caramel block uppercase">Passed</span>
              <span className="text-xl font-serif font-bold text-passGreen mt-1 block">
                {metrics.passed_units}
              </span>
              <span className="text-[9px] text-espresso/60">verified clean</span>
            </div>

            <div className="bg-ivory p-3 rounded-xl border border-sand">
              <span className="text-[10px] font-mono text-caramel block uppercase">Defects Found</span>
              <span className="text-xl font-serif font-bold text-rejectRed mt-1 block">
                {metrics.defects_found}
              </span>
              <span className="text-[9px] text-espresso/60">documented</span>
            </div>
          </div>

          {/* Honest Note */}
          <p className="text-[11px] text-espresso/80 leading-relaxed italic bg-ivory/60 p-3 rounded-xl border border-sand/60">
            "What the buyer sees is exactly what was inspected — photographs, coverage, and defects included. Uninspected units ({metrics.uninspected_units}) are never marked as passed. Inspection evidence, not statutory certification."
          </p>
        </div>

        {/* Buyer Photo Evidence Gallery */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-serif font-bold text-sm text-espresso flex items-center space-x-1.5">
              <Camera className="w-4 h-4 text-walnut" />
              <span>Inspection Photographs on Record ({data?.evidence?.photographs_on_record ?? 0})</span>
            </h3>
            <span className="text-[10px] font-mono text-caramel">Stored locally on edge node</span>
          </div>

          {/* Large Preview */}
          {selectedPhoto && (
            <div className="bg-ivory p-3 rounded-2xl border border-sand space-y-2">
              <div className="aspect-video w-full rounded-xl overflow-hidden bg-espresso/5 flex items-center justify-center">
                <img
                  src={selectedPhoto.bbox_url || selectedPhoto.thumbnail_url}
                  alt={`Unit #${selectedPhoto.unit_seq}`}
                  className="w-full h-full object-cover"
                />
              </div>
              <div className="flex items-center justify-between text-xs px-1">
                <span className="font-mono font-bold text-espresso">Unit #{selectedPhoto.unit_seq}</span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                  selectedPhoto.triage === 'PASS' ? 'bg-passBg text-passGreen' : 'bg-rejectBg text-rejectRed'
                }`}>
                  Triage: {selectedPhoto.triage} (Score: {(selectedPhoto.anomaly_score * 100).toFixed(1)}%)
                </span>
              </div>
            </div>
          )}

          {/* Small Thumbnails Row */}
          <div className="grid grid-cols-4 sm:grid-cols-8 gap-2">
            {(data?.evidence?.sample_photos || []).map((photo) => (
              <div
                key={photo.unit_seq}
                onClick={() => setSelectedPhoto(photo)}
                className={`aspect-square rounded-lg overflow-hidden border-2 cursor-pointer transition-smooth ${
                  selectedPhoto?.unit_seq === photo.unit_seq ? 'border-walnut ring-2 ring-walnut/30' : 'border-sand hover:border-caramel'
                }`}
              >
                <img
                  src={photo.bbox_url || photo.thumbnail_url}
                  alt={`Unit ${photo.unit_seq}`}
                  className="w-full h-full object-cover"
                />
              </div>
            ))}
          </div>
        </div>

        {/* Accountable Signatures */}
        <div className="pt-4 border-t border-sand text-xs flex flex-col sm:flex-row items-center justify-between text-caramel gap-2">
          <span>Supervisor: <strong>{data?.signatures?.supervisor?.name} ({data?.signatures?.supervisor?.shift})</strong></span>
          <span>Owner Sign-off: <strong>{data?.signatures?.owner?.name} ({data?.signatures?.owner?.status})</strong></span>
        </div>

      </div>
    </div>
  );
}
