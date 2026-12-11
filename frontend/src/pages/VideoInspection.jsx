import React, { useState, useEffect, useRef } from 'react';
import { 
  Video, 
  Play, 
  Pause, 
  RotateCcw, 
  Upload, 
  Sparkles, 
  AlertTriangle, 
  CheckCircle2, 
  XCircle, 
  Layers, 
  Clock, 
  Download, 
  Eye, 
  ShieldCheck, 
  Film,
  Zap,
  Sliders
} from 'lucide-react';

export default function VideoInspection({ batchCode }) {
  const [samples, setSamples] = useState([]);
  const [selectedSample, setSelectedSample] = useState('qualitysaathi_launch_video.mp4');
  const [sampleFps, setSampleFps] = useState(2.0);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [activeVideoTab, setActiveVideoTab] = useState('raw'); // 'raw' or 'annotated'
  const [selectedEvent, setSelectedEvent] = useState(null);

  const rawVideoRef = useRef(null);
  const annotatedVideoRef = useRef(null);
  const fileInputRef = useRef(null);

  // Load sample catalog
  useEffect(() => {
    fetch('/api/inspection/video/samples')
      .then(r => r.json())
      .then(data => {
        setSamples(data);
        if (data.length > 0 && !selectedSample) {
          setSelectedSample(data[0].id);
        }
      })
      .catch(console.error);
  }, []);

  // Run analysis on selected pre-loaded video
  const handleAnalyzeSample = async () => {
    setIsAnalyzing(true);
    setAnalysisResult(null);
    setSelectedEvent(null);

    try {
      const res = await fetch('/api/inspection/video/analyze-sample', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sample_filename: selectedSample,
          batch_code: batchCode || 'QSA-1142',
          sample_fps: Number(sampleFps)
        })
      });
      const data = await res.json();
      setAnalysisResult(data);
      setActiveVideoTab('annotated');
      if (data.critical_defect_moments?.length > 0) {
        setSelectedEvent(data.critical_defect_moments[0]);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsAnalyzing(false);
    }
  };

  // Upload custom video
  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsAnalyzing(true);
    setAnalysisResult(null);
    setSelectedEvent(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('batch_code', batchCode || 'QSA-1142');
    formData.append('sample_fps', sampleFps);

    try {
      const res = await fetch('/api/inspection/video/upload-and-analyze', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      setAnalysisResult(data);
      setActiveVideoTab('annotated');
      if (data.critical_defect_moments?.length > 0) {
        setSelectedEvent(data.critical_defect_moments[0]);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsAnalyzing(false);
    }
  };

  // Jump video player to specific second
  const jumpToSecond = (sec) => {
    const player = activeVideoTab === 'annotated' ? annotatedVideoRef.current : rawVideoRef.current;
    if (player) {
      player.currentTime = sec;
      player.play().catch(() => {});
    }
  };

  const selectedSampleObj = samples.find(s => s.id === selectedSample) || {
    title: '🏆 Official Launch Pitch Video (/brag · Full Narration & Soundtrack)',
    description: 'Broadcast-grade 42-second launch showcase: Spoken voiceover narration, Problem 4.2 bottleneck, edge AI architecture, live continuous conveyor scanning, and QR Digital Quality Passport with soundtrack and SFX.',
    video_url: '/uploads/videos/qualitysaathi_launch_video.mp4'
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-cream/70 border border-sand p-5 rounded-2xl shadow-soft">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-walnut/10 border border-caramel/30 flex items-center justify-center text-walnut">
            <Video className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="font-serif font-bold text-lg text-espresso">Continuous Conveyor & Loom Stream Inspection</h1>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sand text-darkWalnut font-bold uppercase">
                Video AI
              </span>
            </div>
            <p className="text-xs text-caramel">
              Frame-by-frame anomaly tracking across continuous rolling fabric & live loom video feeds
            </p>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center space-x-3">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept="video/*"
            className="hidden"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={isAnalyzing}
            className="px-3.5 py-2 rounded-xl bg-ivory border border-sand hover:bg-sand/30 text-xs font-semibold text-espresso flex items-center space-x-1.5 transition-smooth disabled:opacity-50"
          >
            <Upload className="w-3.5 h-3.5 text-walnut" />
            <span>Upload Custom Video</span>
          </button>

          <button
            onClick={handleAnalyzeSample}
            disabled={isAnalyzing}
            className="px-4 py-2 rounded-xl bg-walnut text-ivory hover:bg-darkWalnut text-xs font-bold flex items-center space-x-2 transition-smooth shadow-sm disabled:opacity-50"
          >
            <Zap className="w-4 h-4 text-sand" />
            <span>{isAnalyzing ? 'Inspecting Frames...' : 'Run Video Inspection'}</span>
          </button>
        </div>
      </div>

      {/* Video Source Selector Cards */}
      <div className="space-y-2">
        <span className="text-[10px] font-mono text-caramel uppercase tracking-wider font-semibold block">
          Select Industrial Feed or Authenticated Loom Recording:
        </span>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {samples.map((s) => {
            const isSelected = selectedSample === s.id;
            return (
              <div
                key={s.id}
                onClick={() => {
                  setSelectedSample(s.id);
                  setAnalysisResult(null);
                  setSelectedEvent(null);
                }}
                className={`p-4 rounded-xl border-2 cursor-pointer transition-smooth space-y-2 ${
                  isSelected
                    ? 'bg-cream border-walnut shadow-md ring-1 ring-walnut/20'
                    : 'bg-ivory border-sand hover:border-caramel'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold uppercase text-walnut bg-sand/60 px-2 py-0.5 rounded">
                    {s.tested_status}
                  </span>
                  <span className="text-[10px] font-mono text-caramel">
                    {s.duration_estimate} · {s.file_size_mb} MB
                  </span>
                </div>

                <h3 className="font-serif font-bold text-sm text-espresso leading-snug">
                  {s.title}
                </h3>
                <p className="text-[11px] text-espresso/70 leading-relaxed line-clamp-2">
                  {s.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Sampling Rate Control Strip */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-cream/40 border border-sand p-3.5 rounded-xl text-xs">
        <div className="flex items-center space-x-2 text-espresso">
          <Sliders className="w-4 h-4 text-walnut" />
          <span className="font-medium">Inspection Sampling Frequency:</span>
          <span className="font-mono font-bold text-walnut">{sampleFps} frames/sec</span>
        </div>

        <div className="flex items-center space-x-2">
          {[1.0, 2.0, 3.0, 5.0].map((rate) => (
            <button
              key={rate}
              onClick={() => setSampleFps(rate)}
              className={`px-3 py-1 rounded-lg text-xs font-mono font-bold transition-smooth ${
                sampleFps === rate
                  ? 'bg-walnut text-ivory shadow-sm'
                  : 'bg-ivory border border-sand text-espresso/80 hover:bg-cream'
              }`}
            >
              {rate} FPS
            </button>
          ))}
        </div>
      </div>

      {/* Main Studio: Video Player Viewport + Defect Event Timeline */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Dual Video Viewport (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-cream/60 border border-sand rounded-2xl p-4 sm:p-5 shadow-soft space-y-4">
            
            {/* Viewport Header Controls: Toggle Raw vs Annotated */}
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono font-bold text-espresso uppercase">
                  Feed: {selectedSampleObj.title.slice(0, 32)}...
                </span>
                {selectedSample.includes('launch_video') && (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-walnut/10 text-walnut border border-walnut/20 flex items-center space-x-1">
                    <span>🔊</span>
                    <span>Spoken Voiceover & Music</span>
                  </span>
                )}
                {analysisResult && (
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                    analysisResult.inspection_summary.overall_status === 'PASS'
                      ? 'bg-passBg text-passGreen'
                      : 'bg-rejectBg text-rejectRed'
                  }`}>
                    {analysisResult.inspection_summary.overall_status} (
                    {analysisResult.inspection_summary.defect_percentage}% Defect Rate)
                  </span>
                )}
              </div>

              {/* View Overlay Mode Switcher */}
              <div className="flex items-center space-x-1 bg-ivory p-0.5 rounded-lg border border-sand text-xs">
                <button
                  onClick={() => setActiveVideoTab('raw')}
                  className={`px-2.5 py-1 rounded font-medium text-[11px] transition-smooth ${
                    activeVideoTab === 'raw' ? 'bg-walnut text-ivory font-semibold' : 'text-espresso/70 hover:bg-cream'
                  }`}
                >
                  Raw Feed
                </button>
                <button
                  onClick={() => setActiveVideoTab('annotated')}
                  disabled={!analysisResult?.annotated_video_url}
                  className={`px-2.5 py-1 rounded font-medium text-[11px] transition-smooth disabled:opacity-40 ${
                    activeVideoTab === 'annotated' ? 'bg-walnut text-ivory font-semibold' : 'text-espresso/70 hover:bg-cream'
                  }`}
                >
                  AI Annotated HUD
                </button>
              </div>
            </div>

            {/* Video Canvas Container */}
            <div className="relative aspect-video w-full rounded-xl bg-espresso/5 border-2 border-sand overflow-hidden flex items-center justify-center">
              {isAnalyzing ? (
                <div className="flex flex-col items-center space-y-3 z-20">
                  <div className="w-10 h-10 border-3 border-walnut border-t-transparent rounded-full animate-spin"></div>
                  <p className="text-xs font-mono text-darkWalnut font-semibold">
                    Running OpenCV Quality Gate & Anomaly Scoring on Frames...
                  </p>
                </div>
              ) : activeVideoTab === 'annotated' && analysisResult?.annotated_video_url ? (
                <video
                  key={analysisResult.annotated_video_url}
                  ref={annotatedVideoRef}
                  src={analysisResult.annotated_video_url}
                  controls
                  autoPlay
                  loop
                  playsInline
                  preload="auto"
                  className="w-full h-full object-contain rounded-lg"
                />
              ) : (
                <video
                  key={analysisResult?.raw_video_url || selectedSampleObj.video_url}
                  ref={rawVideoRef}
                  src={analysisResult?.raw_video_url || selectedSampleObj.video_url}
                  controls
                  playsInline
                  preload="auto"
                  className="w-full h-full object-contain rounded-lg"
                />
              )}
            </div>

            {/* Video Details & Instructions Strip */}
            <div className="flex items-center justify-between text-xs text-caramel pt-1 font-mono">
              <span>Resolution: {analysisResult?.video_metadata?.resolution || '640x480'}</span>
              <span>
                {analysisResult 
                  ? `${analysisResult.video_metadata.sampled_frames_analyzed} frames analyzed` 
                  : 'Click "Run Video Inspection" to analyze feed'}
              </span>
            </div>

          </div>
        </div>

        {/* Right Column: Defect Timeline & Event Inspector (5 cols) */}
        <div className="lg:col-span-5 space-y-4">
          
          {/* Analysis Summary Scorecard */}
          {analysisResult && (
            <div className="bg-cream/60 border border-sand rounded-2xl p-4 shadow-soft space-y-3">
              <span className="text-[10px] font-mono text-caramel uppercase font-semibold block">
                Continuous Stream Analytics
              </span>

              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="bg-ivory p-2.5 rounded-xl border border-sand">
                  <span className="text-[9px] font-mono text-caramel block uppercase">Pass Rate</span>
                  <span className="text-lg font-serif font-bold text-passGreen block mt-0.5">
                    {analysisResult.inspection_summary.pass_percentage}%
                  </span>
                  <span className="text-[9px] text-espresso/60">
                    {analysisResult.inspection_summary.triage_counts.PASS} frames
                  </span>
                </div>

                <div className="bg-ivory p-2.5 rounded-xl border border-sand">
                  <span className="text-[9px] font-mono text-caramel block uppercase">Review Rate</span>
                  <span className="text-lg font-serif font-bold text-warnAmber block mt-0.5">
                    {analysisResult.inspection_summary.review_percentage}%
                  </span>
                  <span className="text-[9px] text-espresso/60">
                    {analysisResult.inspection_summary.triage_counts.REVIEW} frames
                  </span>
                </div>

                <div className="bg-ivory p-2.5 rounded-xl border border-sand">
                  <span className="text-[9px] font-mono text-caramel block uppercase">Defect Escapes</span>
                  <span className="text-lg font-serif font-bold text-rejectRed block mt-0.5">
                    {analysisResult.inspection_summary.defect_percentage}%
                  </span>
                  <span className="text-[9px] text-espresso/60">
                    {analysisResult.inspection_summary.triage_counts.REJECT} frames
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Timeline of Flaw Events with Jump-to-Timestamp */}
          <div className="bg-cream/60 border border-sand rounded-2xl p-4 shadow-soft space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Clock className="w-4 h-4 text-walnut" />
                <h3 className="font-serif font-bold text-xs text-espresso">
                  Flaw Events Timeline ({analysisResult?.critical_defect_moments?.length || 0})
                </h3>
              </div>
              <span className="text-[10px] font-mono text-caramel">Click to scrub</span>
            </div>

            {analysisResult?.critical_defect_moments?.length > 0 ? (
              <div className="space-y-2 max-h-[360px] overflow-y-auto pr-1">
                {analysisResult.critical_defect_moments.map((event, idx) => {
                  const isSelected = selectedEvent?.event_id === event.event_id;
                  const label = event.defect_regions?.[0]?.label || 'Anomaly';
                  return (
                    <div
                      key={event.event_id || idx}
                      onClick={() => {
                        setSelectedEvent(event);
                        jumpToSecond(event.timestamp_sec);
                      }}
                      className={`p-2.5 rounded-xl border cursor-pointer transition-smooth flex items-center justify-between gap-2 ${
                        isSelected 
                          ? 'bg-ivory border-walnut shadow-sm ring-1 ring-walnut/20' 
                          : 'bg-ivory/80 border-sand hover:bg-ivory'
                      }`}
                    >
                      <div className="flex items-center space-x-2.5">
                        <span className="px-2 py-1 rounded bg-sand/70 font-mono font-bold text-[11px] text-espresso">
                          {event.timestamp_formatted}
                        </span>
                        <div>
                          <span className="capitalize font-semibold text-xs text-espresso block">
                            {label.replace('_', ' ')}
                          </span>
                          <span className="text-[10px] text-caramel font-mono block">
                            Anomaly: {Math.round(event.anomaly_score * 100)}% · Frame #{event.frame_index}
                          </span>
                        </div>
                      </div>

                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        event.triage_status === 'REVIEW' ? 'bg-warnBg text-warnAmber' : 'bg-rejectBg text-rejectRed'
                      }`}>
                        {event.triage_status}
                      </span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="p-6 text-center text-caramel text-xs space-y-2">
                <Film className="w-8 h-8 mx-auto stroke-[1.5]" />
                <p>No video inspection run yet.</p>
                <p className="text-[11px] text-espresso/60">
                  Select a video feed above and click <strong>"Run Video Inspection"</strong>.
                </p>
              </div>
            )}
          </div>

          {/* Selected Event Snapshot Inspector */}
          {selectedEvent && (
            <div className="bg-ivory border border-sand rounded-2xl p-4 shadow-soft space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-serif font-bold text-espresso">
                  Frame Capture @ {selectedEvent.timestamp_formatted}
                </span>
                <span className="font-mono text-caramel text-[11px]">
                  Frame #{selectedEvent.frame_index}
                </span>
              </div>

              {selectedEvent.bbox_url && (
                <div className="aspect-video w-full rounded-xl overflow-hidden bg-espresso/5 border border-sand">
                  <img
                    src={selectedEvent.bbox_url}
                    alt={`Frame ${selectedEvent.frame_index}`}
                    className="w-full h-full object-cover"
                  />
                </div>
              )}

              <div className="flex items-center justify-between text-[11px] text-espresso/80 pt-1">
                <span>Gate Sharpness: <strong>{selectedEvent.blur_score}</strong></span>
                <span>Defects: <strong>{selectedEvent.defects_detected}</strong></span>
                <button
                  onClick={() => jumpToSecond(selectedEvent.timestamp_sec)}
                  className="font-bold text-walnut hover:underline flex items-center space-x-1"
                >
                  <Play className="w-3 h-3 fill-current" />
                  <span>Play at {selectedEvent.timestamp_formatted}</span>
                </button>
              </div>
            </div>
          )}

        </div>

      </div>
    </div>
  );
}
