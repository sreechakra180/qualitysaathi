import React, { useState, useEffect } from 'react';
import { 
  CheckCircle2, 
  AlertTriangle, 
  XCircle, 
  ShieldCheck, 
  TrendingUp, 
  ArrowRight, 
  Layers, 
  Sparkles, 
  ExternalLink,
  Clock,
  Award,
  Zap,
  Building2,
  Video
} from 'lucide-react';

export default function Dashboard({ onNavigate }) {
  const [analytics, setAnalytics] = useState(null);
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/analytics/overview').then(r => r.json()),
      fetch('/api/batches/').then(r => r.json())
    ]).then(([analyticsData, batchesData]) => {
      setAnalytics(analyticsData);
      setBatches(batchesData);
      setLoading(false);
    }).catch(err => {
      console.error(err);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[450px]">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-8 h-8 border-2 border-walnut border-t-transparent rounded-full animate-spin"></div>
          <p className="text-xs font-mono text-caramel">Loading factory quality telemetry...</p>
        </div>
      </div>
    );
  }

  const kpis = analytics?.kpis || {
    total_batches: 0,
    total_produced: 0,
    total_inspected: 0,
    total_passed: 0,
    total_defects: 0,
    overall_coverage_pct: 0,
    overall_defect_rate_pct: 0,
    passports_issued: 0,
    pending_verification: 0
  };

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Hero Welcome Card: Tech4Bharat Problem 4.2 Alignment */}
      <div className="bg-gradient-to-r from-cream via-creamyLight to-sand/40 border border-sand rounded-2xl p-6 sm:p-8 shadow-soft relative overflow-hidden">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-sand/70 text-espresso text-[11px] font-mono font-semibold mb-3">
            <Building2 className="w-3.5 h-3.5 text-walnut" />
            <span>Edge Inspection Station · Demo data</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-serif font-bold text-espresso leading-snug">
            Offline-First AI Inspection & Digital Quality Passports
          </h1>
          <p className="mt-2 text-sm text-espresso/80 leading-relaxed">
            Eliminating the 10–15% defect escape rate of manual eye checking while generating verifiable, tamper-evident quality records so small Indian manufacturers can win contracts with tier-1 export supply chains.
          </p>

          <div className="mt-5 flex flex-wrap gap-3">
            <button
              onClick={() => onNavigate('inspection', 'QSA-1142')}
              className="px-4 py-2.5 rounded-xl bg-walnut text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center space-x-2 transition-smooth shadow-sm"
            >
              <Zap className="w-4 h-4 text-sand" />
              <span>Open Inspection Station</span>
            </button>
            <button
              onClick={() => onNavigate('video', 'QSA-1142')}
              className="px-4 py-2.5 rounded-xl bg-espresso text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center space-x-2 transition-smooth shadow-sm"
            >
              <Video className="w-4 h-4 text-sand" />
              <span>Conveyor Video Stream</span>
            </button>
            <button
              onClick={() => onNavigate('passport', 'QSA-1142')}
              className="px-4 py-2.5 rounded-xl bg-cream border border-caramel/40 text-espresso hover:bg-sand/40 text-xs font-semibold flex items-center space-x-2 transition-smooth"
            >
              <Award className="w-4 h-4 text-walnut" />
              <span>View Batch QSA-1142 Passport</span>
            </button>
            <button
              onClick={() => onNavigate('buyer', 'QSA-1142')}
              className="px-4 py-2.5 rounded-xl bg-transparent border border-sand text-espresso/80 hover:bg-ivory text-xs font-semibold flex items-center space-x-2 transition-smooth"
            >
              <span>Test Buyer Scan Simulation</span>
              <ArrowRight className="w-3.5 h-3.5 text-caramel" />
            </button>
          </div>
        </div>

        {/* Subtle background decorative watermark */}
        <div className="absolute right-[-20px] bottom-[-20px] text-sand/40 select-none pointer-events-none hidden lg:block font-serif text-[180px] font-bold leading-none">
          QS
        </div>
      </div>

      {/* Primary KPI Metrics Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-cream/60 border border-sand rounded-xl p-4 card-hover">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-mono text-caramel uppercase tracking-wider font-semibold">Honest Coverage</span>
            <Layers className="w-4 h-4 text-walnut" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl sm:text-3xl font-serif font-bold text-espresso">{kpis.overall_coverage_pct}%</span>
          </div>
          <p className="mt-1 text-[11px] text-espresso/60">
            {kpis.total_inspected} of {kpis.total_produced} units verified
          </p>
        </div>

        <div className="bg-cream/60 border border-sand rounded-xl p-4 card-hover">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-mono text-caramel uppercase tracking-wider font-semibold">Defects Caught</span>
            <AlertTriangle className="w-4 h-4 text-warnAmber" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl sm:text-3xl font-serif font-bold text-espresso">{kpis.total_defects}</span>
            <span className="text-xs text-caramel font-medium">({kpis.overall_defect_rate_pct}%)</span>
          </div>
          <p className="mt-1 text-[11px] text-espresso/60">
            Holes, stains, broken threads
          </p>
        </div>

        <div className="bg-cream/60 border border-sand rounded-xl p-4 card-hover">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-mono text-caramel uppercase tracking-wider font-semibold">Passports Issued</span>
            <ShieldCheck className="w-4 h-4 text-passGreen" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl sm:text-3xl font-serif font-bold text-espresso">{kpis.passports_issued}</span>
            <span className="text-xs text-passGreen font-medium">Owner Signed</span>
          </div>
          <p className="mt-1 text-[11px] text-espresso/60">
            Cryptographically sealed
          </p>
        </div>

        <div className="bg-cream/60 border border-sand rounded-xl p-4 card-hover">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-mono text-caramel uppercase tracking-wider font-semibold">Awaiting Supervisor Verification</span>
            <Sparkles className="w-4 h-4 text-walnut" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl sm:text-3xl font-serif font-bold text-espresso">{kpis.pending_verification ?? 0}</span>
            <span className="text-xs text-caramel font-medium">flagged captures</span>
          </div>
          <p className="mt-1 text-[11px] text-espresso/60">
            Supervisor decides before sign-off
          </p>
        </div>
      </div>

      {/* Two Column Layout: Defect Pareto Intelligence + Active Batches */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Defect Taxonomy & Pareto Distribution */}
        <div className="bg-cream/50 border border-sand rounded-2xl p-6 shadow-soft">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-serif font-bold text-base text-espresso">Defect Taxonomy Pareto</h2>
              <p className="text-xs text-caramel">Recurring flaw breakdown across lines</p>
            </div>
            <span className="text-[11px] font-mono text-walnut bg-sand/60 px-2 py-0.5 rounded">Anomaly Heatmaps</span>
          </div>

          <div className="space-y-3">
            {(analytics?.defect_pareto || [
              { defect_type: 'hole', count: 7 },
              { defect_type: 'stain', count: 5 },
              { defect_type: 'broken_thread', count: 4 },
              { defect_type: 'weave_anomaly', count: 3 }
            ]).map((d) => {
              const maxCount = 8;
              const pct = Math.round((d.count / maxCount) * 100);
              return (
                <div key={d.defect_type} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="font-medium text-espresso capitalize">{d.defect_type.replace('_', ' ')}</span>
                    <span className="font-mono text-caramel font-semibold">{d.count} caught</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-sand/50 overflow-hidden">
                    <div 
                      className="h-full rounded-full bg-walnut transition-all duration-700" 
                      style={{ width: `${pct}%` }}
                    ></div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-6 pt-4 border-t border-sand/60 bg-ivory/60 rounded-xl p-3 text-xs text-espresso/80">
            <p className="font-semibold text-walnut flex items-center space-x-1.5">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Quality Analysis Agent Insight:</span>
            </p>
            <p className="mt-1 text-[11px] leading-relaxed">
              {kpis.total_defects > 0 && analytics?.defect_pareto?.length
                ? `Most frequent confirmed defect in stored records: ${analytics.defect_pareto[0].defect_type.replace(/_/g, ' ')} (${analytics.defect_pareto[0].count}). Insights come only from stored inspections.`
                : 'No confirmed defects in stored records yet.'}
            </p>
          </div>
        </div>

        {/* Right 2 Columns: Production Batches Ledger */}
        <div className="lg:col-span-2 bg-cream/50 border border-sand rounded-2xl p-6 shadow-soft">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-serif font-bold text-base text-espresso">Factory Batches & Traceability</h2>
              <p className="text-xs text-caramel">Honest coverage reporting per Problem 4.2</p>
            </div>
            <button
              onClick={() => onNavigate('batches')}
              className="text-xs font-semibold text-walnut hover:text-darkWalnut flex items-center space-x-1"
            >
              <span>View All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-3">
            {batches.map((batch) => (
              <div 
                key={batch.id} 
                className="bg-ivory border border-sand/80 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 card-hover"
              >
                <div className="space-y-1">
                  <div className="flex items-center space-x-2">
                    <span className="font-mono font-bold text-sm text-espresso">{batch.batch_code}</span>
                    <span className="text-xs px-2 py-0.5 rounded-full font-semibold bg-sand/60 text-darkWalnut">
                      {batch.product_name}
                    </span>
                    {batch.owner_approved ? (
                      <span className="text-[11px] px-2 py-0.5 rounded-full font-medium bg-passBg text-passGreen flex items-center space-x-1">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Owner Approved</span>
                      </span>
                    ) : (
                      <span className="text-[11px] px-2 py-0.5 rounded-full font-medium bg-warnBg text-warnAmber flex items-center space-x-1">
                        <Clock className="w-3 h-3" />
                        <span>In Progress</span>
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-espresso/60">
                    Supervisor: <span className="text-espresso font-medium">{batch.supervisor_name} ({batch.supervisor_shift})</span>
                  </p>
                </div>

                <div className="flex items-center space-x-6 text-xs">
                  <div>
                    <span className="text-caramel block text-[10px] uppercase font-mono">Coverage</span>
                    <span className="font-bold text-espresso font-mono">{batch.coverage_pct}%</span>
                    <span className="text-espresso/50 text-[10px] block">({batch.inspected_units}/{batch.total_units})</span>
                  </div>

                  <div>
                    <span className="text-caramel block text-[10px] uppercase font-mono">Defects</span>
                    <span className={`font-bold font-mono ${batch.defect_units > 0 ? 'text-rejectRed' : 'text-passGreen'}`}>
                      {batch.defect_units}
                    </span>
                    <span className="text-espresso/50 text-[10px] block">{batch.passed_units} OK</span>
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => onNavigate('inspection', batch.batch_code)}
                      className="px-2.5 py-1.5 rounded-lg bg-sand/50 text-espresso hover:bg-sand text-xs font-medium transition-smooth"
                    >
                      Inspect
                    </button>
                    {batch.owner_approved && (
                      <button
                        onClick={() => onNavigate('passport', batch.batch_code)}
                        className="px-2.5 py-1.5 rounded-lg bg-walnut text-ivory hover:bg-darkWalnut text-xs font-medium transition-smooth flex items-center space-x-1"
                      >
                        <span>Passport</span>
                        <ExternalLink className="w-3 h-3 text-sand" />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
