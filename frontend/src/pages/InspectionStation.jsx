import React, { useState, useEffect, useRef } from 'react';
import { 
  Camera, 
  Upload, 
  Sparkles, 
  CheckCircle2, 
  AlertTriangle, 
  XCircle, 
  Layers, 
  Eye, 
  Volume2, 
  RotateCcw,
  Check,
  X,
  FileCheck,
  Languages,
  ShieldCheck,
  Zap,
  Info
} from 'lucide-react';

export default function InspectionStation({ batchCode, onBatchChange, onViewReport }) {
  const [activeBatch, setActiveBatch] = useState(batchCode || 'QSA-1142');
  const [batches, setBatches] = useState([]);
  const [language, setLanguage] = useState('en');
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentInspection, setCurrentInspection] = useState(null);
  const [activeViewMode, setActiveViewMode] = useState('bbox'); // 'orig', 'heatmap', 'bbox'
  const [recentInspections, setRecentInspections] = useState([]);
  const [supervisorNotes, setSupervisorNotes] = useState('');
  const [agentExplanation, setAgentExplanation] = useState(null);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);

  const fileInputRef = useRef(null);

  // Load batches list and recent inspections for the active batch
  const autoPickedOpenBatch = useRef(false);
  useEffect(() => {
    let cancelled = false;
    setCurrentInspection(null);
    setAgentExplanation(null);
    setRecentInspections([]);

    (async () => {
      try {
        const list = await fetch('/api/batches/').then(r => r.json());
        if (cancelled) return;
        setBatches(list);
        // First visit only: approved batches are sealed, so start on an open one
        if (!autoPickedOpenBatch.current) {
          autoPickedOpenBatch.current = true;
          const current = list.find(b => b.batch_code === activeBatch);
          const open = list.find(b => !b.owner_approved);
          if (current?.owner_approved && open) {
            setActiveBatch(open.batch_code);
            if (onBatchChange) onBatchChange(open.batch_code);
            return;
          }
        }
        const recent = await fetch(`/api/inspection/batch/${activeBatch}?limit=8`).then(r => r.json());
        if (cancelled) return;
        setRecentInspections(recent);
        setCurrentInspection(recent[0] || null);
      } catch (e) {
        console.error(e);
      }
    })();

    return () => { cancelled = true; };
  }, [activeBatch]);

  const fetchRecentInspections = (code) => {
    fetch(`/api/inspection/batch/${code}?limit=8`)
      .then(r => r.json())
      .then(setRecentInspections)
      .catch(console.error);
  };

  // Preset quick capture generator
  const handleSimulatePreset = async (preset) => {
    setIsProcessing(true);
    setAgentExplanation(null);
    try {
      const res = await fetch(`/api/inspection/simulate-capture?batch_id=${activeBatch}&preset=${preset}`, {
        method: 'POST'
      });
      const data = await res.json();
      if (!res.ok) {
        alert(data.detail || 'Capture rejected');
        return;
      }
      setCurrentInspection(data);
      fetchRecentInspections(activeBatch);

      // Trigger Inspection Assistant explanation
      explainWithAssistant(data.triage_status, data.defect_regions, language);
    } catch (e) {
      console.error(e);
    } finally {
      setIsProcessing(false);
    }
  };

  // Upload custom photo from device/camera
  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsProcessing(true);
    setAgentExplanation(null);
    const formData = new FormData();
    formData.append('batch_id', activeBatch);
    formData.append('file', file);

    try {
      const res = await fetch('/api/inspection/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (!res.ok) {
        alert(data.detail || 'Capture rejected');
        return;
      }
      setCurrentInspection(data);
      fetchRecentInspections(activeBatch);

      explainWithAssistant(data.triage_status, data.defect_regions, language);
    } catch (err) {
      console.error(err);
    } finally {
      setIsProcessing(false);
    }
  };

  // Ask Inspection Assistant for guidance
  const explainWithAssistant = (triage, regions, lang) => {
    fetch('/api/agents/inspection-assistant/explain', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        triage: triage || 'PASS',
        defect_regions: regions || [],
        language: lang,
        batch_id: activeBatch
      })
    })
      .then(r => r.json())
      .then(data => setAgentExplanation(data))
      .catch(console.error);
  };

  // Supervisor human-in-the-loop override (Stage 5)
  const handleHumanVerify = async (verdict) => {
    if (!currentInspection?.inspection_id && !currentInspection?.id) return;
    const id = currentInspection.inspection_id || currentInspection.id;

    try {
      const res = await fetch(`/api/inspection/${id}/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          verdict,
          supervisor_name: batches.find(b => b.batch_code === activeBatch)?.supervisor_name || 'Supervisor',
          notes: supervisorNotes || `Supervisor marked as ${verdict}`
        })
      });
      const data = await res.json();
      if (!res.ok) {
        alert(data.detail || 'Verification rejected');
        return;
      }
      setCurrentInspection(prev => ({
        ...prev,
        triage_status: verdict,
        human_verified: true,
        human_verdict: verdict
      }));
      setSupervisorNotes('');
      fetchRecentInspections(activeBatch);
    } catch (e) {
      console.error(e);
    }
  };

  // Shop-floor neural audio voice assistant (multilingual)
  const speakAssistant = async () => {
    const textToSpeak = agentExplanation?.message || 
      (language === 'kn' ? 'ಯಾವುದೇ ದೋಷಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಈ ಘಟಕ ಉತ್ತಮವಾಗಿದೆ.' :
       language === 'hi' ? 'कोई दोष नहीं मिला। यह इकाई अच्छी दिखती है।' :
       language === 'ta' ? 'சிக்கல்கள் எதுவும் கண்டறியப்படவில்லை. இந்த அலகு சரியாக உள்ளது.' :
       language === 'te' ? 'ఎటువంటి లోపాలు కనుగొనబడలేదు. ఈ యూనిట్ బాగుంది.' :
       'No anomaly found in this image. The supervisor makes the final decision.');

    setIsPlayingAudio(true);
    try {
      const res = await fetch('/api/agents/speak', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: textToSpeak, language: language || 'en' })
      });
      if (res.ok) {
        const data = await res.json();
        const audio = new Audio(data.audio_url);
        audio.onended = () => setIsPlayingAudio(false);
        audio.onerror = () => setIsPlayingAudio(false);
        await audio.play();
        return;
      }
    } catch (err) {
      console.warn('Backend neural audio unavailable, falling back to Web Speech API', err);
    }

    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(textToSpeak);
      utterance.rate = 0.95;
      utterance.onend = () => setIsPlayingAudio(false);
      window.speechSynthesis.speak(utterance);
    } else {
      setIsPlayingAudio(false);
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Top Controls: Batch Selector & Shop-floor Language Toggle */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-cream/70 border border-sand p-4 rounded-2xl shadow-soft">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-walnut/10 border border-caramel/30 flex items-center justify-center text-walnut">
            <Camera className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-serif font-bold text-lg text-espresso">Shop-Floor AI Inspection Station</h1>
            <p className="text-xs text-caramel">Stage 2 to 5: Image Gate · Anomaly Model · Human Verification</p>
          </div>
        </div>

        <div className="flex items-center space-x-3 flex-wrap">
          {/* Active Batch Dropdown */}
          <div className="flex items-center space-x-1.5 bg-ivory px-3 py-1.5 rounded-xl border border-sand">
            <span className="text-[11px] font-mono text-caramel uppercase">Batch:</span>
            <select
              value={activeBatch}
              onChange={(e) => {
                setActiveBatch(e.target.value);
                if (onBatchChange) onBatchChange(e.target.value);
              }}
              className="bg-transparent text-xs font-mono font-bold text-espresso outline-none cursor-pointer"
            >
              {batches.map(b => (
                <option key={b.batch_code} value={b.batch_code}>
                  {b.batch_code} ({b.coverage_pct}% cov)
                </option>
              ))}
            </select>
          </div>

          {/* Multilingual Voice/Prompt Selector */}
          <div className="flex items-center space-x-1 bg-ivory p-1 rounded-xl border border-sand">
            <Languages className="w-3.5 h-3.5 text-caramel ml-1" />
            {[
              { code: 'en', label: 'EN' },
              { code: 'kn', label: 'ಕನ್ನಡ' },
              { code: 'hi', label: 'हिंदी' },
              { code: 'ta', label: 'தமிழ்' },
              { code: 'te', label: 'తెలుగు' }
            ].map(l => (
              <button
                key={l.code}
                onClick={() => {
                  setLanguage(l.code);
                  if (currentInspection) {
                    explainWithAssistant(currentInspection.triage_status, currentInspection.defect_regions, l.code);
                  }
                }}
                className={`px-2 py-1 rounded text-[11px] font-semibold transition-smooth ${
                  language === l.code ? 'bg-walnut text-ivory' : 'text-espresso/70 hover:bg-cream'
                }`}
              >
                {l.label}
              </button>
            ))}
          </div>

          <button
            onClick={onViewReport}
            className="px-3 py-1.5 rounded-xl bg-ivory border border-sand hover:bg-sand/30 text-xs font-semibold text-espresso flex items-center space-x-1.5"
          >
            <FileCheck className="w-3.5 h-3.5 text-walnut" />
            <span>Batch Report</span>
          </button>
        </div>
      </div>

      {/* Main Inspection Grid: Left Camera/Preview Viewport, Right Triage & Assistant */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Visual Capture & Thermal Anomaly Viewport (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-cream/60 border border-sand rounded-2xl p-4 sm:p-5 shadow-soft space-y-4">
            
            {/* Viewport Header Controls: Toggle Original vs Heatmap vs BBoxes */}
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono font-bold text-espresso">
                  UNIT #{currentInspection?.unit_sequence || 1}
                </span>
                {currentInspection?.quality_gate?.passed === false ? (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rejectBg text-rejectRed border border-rejectRed/30">
                    GATE BLOCKED: POOR QUALITY
                  </span>
                ) : (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-passBg text-passGreen border border-passGreen/30">
                    GATE PASSED: SHARP & BALANCED
                  </span>
                )}
              </div>

              {/* View Overlay Mode Switcher */}
              <div className="flex items-center space-x-1 bg-ivory p-0.5 rounded-lg border border-sand text-xs">
                <button
                  onClick={() => setActiveViewMode('orig')}
                  className={`px-2.5 py-1 rounded font-medium text-[11px] transition-smooth ${
                    activeViewMode === 'orig' ? 'bg-walnut text-ivory font-semibold' : 'text-espresso/70 hover:bg-cream'
                  }`}
                >
                  Original
                </button>
                <button
                  onClick={() => setActiveViewMode('heatmap')}
                  className={`px-2.5 py-1 rounded font-medium text-[11px] transition-smooth ${
                    activeViewMode === 'heatmap' ? 'bg-walnut text-ivory font-semibold' : 'text-espresso/70 hover:bg-cream'
                  }`}
                >
                  Anomaly Heatmap
                </button>
                <button
                  onClick={() => setActiveViewMode('bbox')}
                  className={`px-2.5 py-1 rounded font-medium text-[11px] transition-smooth ${
                    activeViewMode === 'bbox' ? 'bg-walnut text-ivory font-semibold' : 'text-espresso/70 hover:bg-cream'
                  }`}
                >
                  Localized BBoxes
                </button>
              </div>
            </div>

            {/* Display Canvas Frame */}
            <div className="relative aspect-square w-full rounded-xl bg-espresso/5 border-2 border-dashed border-sand/80 overflow-hidden flex items-center justify-center">
              {isProcessing ? (
                <div className="flex flex-col items-center space-y-3 z-20">
                  <div className="w-10 h-10 border-3 border-walnut border-t-transparent rounded-full animate-spin"></div>
                  <p className="text-xs font-mono text-darkWalnut font-semibold">Running OpenCV CLAHE + anomaly model...</p>
                </div>
              ) : currentInspection ? (
                <div className="w-full h-full relative">
                  <img
                    src={
                      activeViewMode === 'heatmap' && currentInspection.heatmap_url
                        ? currentInspection.heatmap_url
                        : activeViewMode === 'bbox' && currentInspection.bbox_url
                        ? currentInspection.bbox_url
                        : currentInspection.image_url || '/uploads/sample.jpg'
                    }
                    alt="Fabric Inspection Frame"
                    className="w-full h-full object-cover rounded-lg"
                  />

                  {/* Corner Watermark Badge */}
                  <div className="absolute bottom-3 left-3 bg-espresso/80 backdrop-blur-sm text-ivory px-2.5 py-1 rounded text-[10px] font-mono flex items-center space-x-1.5">
                    <ShieldCheck className="w-3 h-3 text-caramel" />
                    <span>Edge Inference · Runs on this station</span>
                  </div>

                  {/* Anomaly Score Chip */}
                  {currentInspection.anomaly_score !== undefined && (
                    <div className="absolute top-3 right-3 bg-espresso/85 backdrop-blur-sm text-ivory px-3 py-1 rounded-full text-xs font-mono flex items-center space-x-1.5 shadow-md">
                      <span className="text-caramel">Anomaly:</span>
                      <span className="font-bold">
                        {(currentInspection.anomaly_score * 100).toFixed(1)}%
                      </span>
                    </div>
                  )}
                </div>
              ) : (
                <div className="flex flex-col items-center space-y-2 text-caramel p-6 text-center">
                  <Camera className="w-12 h-12 stroke-[1.5]" />
                  <p className="text-xs font-medium">No frame captured yet</p>
                  <p className="text-[11px] text-espresso/60">Use camera capture or select a test preset below</p>
                </div>
              )}
            </div>

            {/* Shop-Floor Capture Actions: Webcam, File Upload & Presets */}
            <div className="space-y-3 pt-2">
              <div className="flex flex-wrap gap-2">
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileUpload}
                  accept="image/*"
                  className="hidden"
                />
                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isProcessing}
                  className="flex-1 min-w-[140px] px-3.5 py-2.5 rounded-xl bg-espresso text-ivory hover:bg-darkWalnut text-xs font-semibold flex items-center justify-center space-x-2 transition-smooth disabled:opacity-50"
                >
                  <Upload className="w-4 h-4 text-sand" />
                  <span>Upload Fabric Photo</span>
                </button>
              </div>

              {/* Instant 1-Click Evaluation Presets (Slide 6 & 7 test cases) */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono text-caramel uppercase tracking-wider block font-semibold">
                  Instant Shop-Floor Test Presets (Zero-Friction Testing):
                </span>
                <div className="grid grid-cols-3 sm:grid-cols-6 gap-1.5 text-xs">
                  <button
                    onClick={() => handleSimulatePreset('clean')}
                    disabled={isProcessing}
                    className="p-2 rounded-lg bg-passBg hover:bg-emerald-100 border border-passGreen/30 text-passGreen text-center text-[11px] font-semibold transition-smooth"
                  >
                    ✓ Clean Fabric
                  </button>
                  <button
                    onClick={() => handleSimulatePreset('hole')}
                    disabled={isProcessing}
                    className="p-2 rounded-lg bg-rejectBg hover:bg-red-100 border border-rejectRed/30 text-rejectRed text-center text-[11px] font-semibold transition-smooth"
                  >
                    ✕ Fabric Hole
                  </button>
                  <button
                    onClick={() => handleSimulatePreset('stain')}
                    disabled={isProcessing}
                    className="p-2 rounded-lg bg-warnBg hover:bg-amber-100 border border-warnAmber/30 text-warnAmber text-center text-[11px] font-semibold transition-smooth"
                  >
                    ⚠ Oil Stain
                  </button>
                  <button
                    onClick={() => handleSimulatePreset('broken_thread')}
                    disabled={isProcessing}
                    className="p-2 rounded-lg bg-warnBg hover:bg-amber-100 border border-warnAmber/30 text-warnAmber text-center text-[11px] font-semibold transition-smooth"
                  >
                    ⚠ Broken Yarn
                  </button>
                  <button
                    onClick={() => handleSimulatePreset('blurry')}
                    disabled={isProcessing}
                    className="p-2 rounded-lg bg-sand/40 hover:bg-sand/70 border border-caramel/40 text-espresso text-center text-[11px] font-semibold transition-smooth"
                    title="Simulate blurred camera to test Image Quality Gate"
                  >
                    ⟳ Blur Gate
                  </button>
                  <button
                    onClick={() => handleSimulatePreset('dark')}
                    disabled={isProcessing}
                    className="p-2 rounded-lg bg-sand/40 hover:bg-sand/70 border border-caramel/40 text-espresso text-center text-[11px] font-semibold transition-smooth"
                    title="Simulate underexposed lighting"
                  >
                    ⟳ Dark Gate
                  </button>
                </div>
              </div>
            </div>

            {/* Recent Unit Filmstrip */}
            {recentInspections.length > 0 && (
              <div className="pt-3 border-t border-sand/60">
                <span className="text-[10px] font-mono text-caramel uppercase tracking-wider block mb-2 font-semibold">
                  Recent Filmstrip ({recentInspections.length} units):
                </span>
                <div className="flex space-x-2 overflow-x-auto pb-1">
                  {recentInspections.map((item) => (
                    <div
                      key={item.id}
                      onClick={() => setCurrentInspection(item)}
                      className={`relative flex-shrink-0 w-16 h-16 rounded-lg overflow-hidden border-2 cursor-pointer transition-smooth ${
                        currentInspection?.id === item.id ? 'border-walnut ring-2 ring-walnut/30' : 'border-sand hover:border-caramel'
                      }`}
                    >
                      <img
                        src={item.bbox_url || item.image_url}
                        alt={`Unit ${item.unit_sequence}`}
                        className="w-full h-full object-cover"
                      />
                      <span className={`absolute bottom-0 inset-x-0 text-center text-[9px] font-bold text-ivory ${
                        item.triage_status === 'PASS' ? 'bg-passGreen/90' : (
                          item.triage_status === 'REVIEW' ? 'bg-warnAmber/90' : 'bg-rejectRed/90'
                        )
                      }`}>
                        #{item.unit_sequence}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

          </div>
        </div>

        {/* Right Column: Triage Decision, Assistant & Human Sign-off (5 cols) */}
        <div className="lg:col-span-5 space-y-4">
          
          {/* Triage Decision Panel (Matching Slide 6: GREEN / YELLOW / RED) */}
          <div className="bg-cream/60 border border-sand rounded-2xl p-5 shadow-soft space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-caramel uppercase font-semibold">AI Triage Classification</span>
              <span className="text-[11px] font-mono text-espresso/60">Slide 6 Specification</span>
            </div>

            {/* Big Triage Pill */}
            {(() => {
              const status = currentInspection?.triage_status || 'PASS';
              if (status === 'PASS') {
                return (
                  <div className="p-4 rounded-xl bg-passBg border border-passGreen/40 flex items-center space-x-3">
                    <CheckCircle2 className="w-8 h-8 text-passGreen flex-shrink-0" />
                    <div>
                      <h2 className="font-serif font-bold text-base text-passGreen">PASS CANDIDATE</h2>
                      <p className="text-xs text-passGreen/80">No configured defects found. Within nominal weave distribution.</p>
                    </div>
                  </div>
                );
              } else if (status === 'REVIEW') {
                return (
                  <div className="p-4 rounded-xl bg-warnBg border border-warnAmber/40 flex items-center space-x-3">
                    <AlertTriangle className="w-8 h-8 text-warnAmber flex-shrink-0" />
                    <div>
                      <h2 className="font-serif font-bold text-base text-warnAmber">REVIEW REQUIRED</h2>
                      <p className="text-xs text-warnAmber/90">Uncertain or unfamiliar pattern. Requires supervisor confirmation.</p>
                    </div>
                  </div>
                );
              } else {
                return (
                  <div className="p-4 rounded-xl bg-rejectBg border border-rejectRed/40 flex items-center space-x-3">
                    <XCircle className="w-8 h-8 text-rejectRed flex-shrink-0" />
                    <div>
                      <h2 className="font-serif font-bold text-base text-rejectRed">REJECT CANDIDATE</h2>
                      <p className="text-xs text-rejectRed/80">Configured defect identified. Flagged for quarantine/rework.</p>
                    </div>
                  </div>
                );
              }
            })()}

            {/* Quality Gate Telemetry */}
            <div className="grid grid-cols-2 gap-2 text-xs font-mono">
              <div className="bg-ivory p-2.5 rounded-lg border border-sand/80">
                <span className="text-caramel block text-[10px]">Laplacian Blur Score</span>
                <span className="font-bold text-espresso text-sm">
                  {currentInspection?.quality_gate?.blur_score ?? '—'}
                </span>
                <span className="text-[10px] text-passGreen block">✓ &gt; 70.0 (Pass)</span>
              </div>
              <div className="bg-ivory p-2.5 rounded-lg border border-sand/80">
                <span className="text-caramel block text-[10px]">Illumination Index</span>
                <span className="font-bold text-espresso text-sm">
                  {currentInspection?.quality_gate?.brightness_score ?? '—'}
                </span>
                <span className="text-[10px] text-passGreen block">✓ Uniform lighting</span>
              </div>
            </div>

            {/* Defect Details List */}
            {currentInspection?.defect_regions && currentInspection.defect_regions.length > 0 && (
              <div className="space-y-2 pt-2 border-t border-sand/60">
                <span className="text-xs font-semibold text-espresso block">
                  Identified Flaws ({currentInspection.defect_regions.length}):
                </span>
                <div className="space-y-1.5">
                  {currentInspection.defect_regions.map((d, i) => (
                    <div key={i} className="flex items-center justify-between text-xs bg-ivory p-2 rounded-lg border border-sand">
                      <div className="flex items-center space-x-2">
                        <span className="w-2 h-2 rounded-full bg-rejectRed"></span>
                        <span className="font-medium text-espresso capitalize">{d.label?.replace('_', ' ')}</span>
                      </div>
                      <div className="font-mono text-caramel text-[11px]">
                        x:{d.x} y:{d.y} ({Math.round((d.confidence || 0.85) * 100)}% conf)
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Multilingual Inspection Assistant Box (Slide 8 Agent 1) */}
          <div className="bg-gradient-to-br from-cream via-creamyLight to-sand/30 border border-sand rounded-2xl p-4 shadow-soft space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Sparkles className="w-4 h-4 text-walnut" />
                <h3 className="font-serif font-bold text-xs text-espresso">Inspection Assistant (Agent 1)</h3>
              </div>
              <button
                onClick={speakAssistant}
                className={`p-1.5 rounded-md transition-smooth flex items-center space-x-1.5 ${
                  isPlayingAudio 
                    ? 'bg-walnut text-ivory animate-pulse shadow-sm' 
                    : 'text-walnut hover:bg-sand/40'
                }`}
                title="Read aloud on shop floor (Kannada, Hindi, Tamil, Telugu, English)"
              >
                <Volume2 className="w-4 h-4" />
                {isPlayingAudio && <span className="text-[10px] font-mono font-bold uppercase">Speaking...</span>}
              </button>
            </div>

            <p className="text-xs text-espresso/90 font-sans leading-relaxed bg-ivory/80 p-3 rounded-xl border border-sand/70">
              {agentExplanation?.message || 
                (language === 'kn' ? '✅ ಯಾವುದೇ ದೋಷಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಈ ಘಟಕ ಉತ್ತಮವಾಗಿದೆ.' :
                 language === 'hi' ? '✅ कोई दोष नहीं मिला। यह इकाई अच्छी दिखती है।' :
                 '✅ No anomaly found in this image. The supervisor makes the final decision.')}
            </p>

            <p className="text-[10px] font-mono text-caramel italic">
              "The system proposes — the supervisor decides." (Bounded by design)
            </p>
          </div>

          {/* Stage 5: Human Supervisor Verification Gate */}
          <div className="bg-cream/60 border border-sand rounded-2xl p-4 shadow-soft space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-bold text-espresso">Stage 5: Supervisor Sign-Off</span>
              <span className="text-[11px] font-mono text-walnut font-medium">Supervisor: {batches.find(b => b.batch_code === activeBatch)?.supervisor_name || 'not recorded'}</span>
            </div>

            <input
              type="text"
              value={supervisorNotes}
              onChange={(e) => setSupervisorNotes(e.target.value)}
              placeholder="Supervisor observation notes (optional)..."
              className="w-full text-xs px-3 py-2 rounded-xl bg-ivory border border-sand outline-none focus:border-walnut"
            />

            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                onClick={() => handleHumanVerify('PASS')}
                className="py-2.5 rounded-xl bg-passGreen text-ivory hover:bg-emerald-800 font-semibold flex items-center justify-center space-x-1.5 transition-smooth shadow-sm"
              >
                <Check className="w-4 h-4" />
                <span>Confirm PASS</span>
              </button>
              <button
                onClick={() => handleHumanVerify('REJECT')}
                className="py-2.5 rounded-xl bg-rejectRed text-ivory hover:bg-red-800 font-semibold flex items-center justify-center space-x-1.5 transition-smooth shadow-sm"
              >
                <X className="w-4 h-4" />
                <span>Mark REJECT</span>
              </button>
            </div>
          </div>

        </div>

      </div>
    </div>
  );
}
