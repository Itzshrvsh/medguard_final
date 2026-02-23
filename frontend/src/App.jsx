import React, { useState } from 'react';
import axios from 'axios';
import { Upload, FileText, Activity, AlertTriangle, CheckCircle, Download } from 'lucide-react';

const API_URL = "http://localhost:8000"; // Adjust if needed

function App() {
  const [patientData, setPatientData] = useState(null);
  const [medicationData, setMedicationData] = useState([]);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [logs, setLogs] = useState([]);

  const handleFileUpload = (event, type) => {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const json = JSON.parse(e.target.result);
        if (type === 'patient') {
          setPatientData(json);
        } else if (type === 'medication') {
          if (json.drugs && Array.isArray(json.drugs)) {
            setMedicationData(json.drugs);
          } else if (Array.isArray(json)) {
            setMedicationData(json);
          } else {
            setMedicationData([json]);
          }
        }
        setError(null);
      } catch (err) {
        setError("Invalid JSON file uploaded.");
      }
    };
    reader.readAsText(file);
  };

  const handleAnalyze = async () => {
    if (!patientData || medicationData.length === 0) {
      setError("Please upload both patient and medication data.");
      return;
    }

    setLoading(true);
    setError(null);
    setAnalysisResult(null);
    setLogs(["Initializing Clinical Intelligence System..."]);

    try {
      const response = await fetch(`${API_URL}/analyze/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          patient_data: patientData,
          medication_data: medicationData
        }),
      });

      if (!response.ok) throw new Error("Network response was not ok");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop(); // Keep last incomplete line

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.replace('data: ', '').trim();
            if (!jsonStr) continue;

            try {
              const payload = JSON.parse(jsonStr);
              if (payload.type === 'log') {
                setLogs(prev => [...prev, payload.message]);
              } else if (payload.type === 'result') {
                // Handle PDF base64
                if (payload.pdf) {
                  const binaryString = window.atob(payload.pdf);
                  const len = binaryString.length;
                  const bytes = new Uint8Array(len);
                  for (let i = 0; i < len; i++) {
                    bytes[i] = binaryString.charCodeAt(i);
                  }
                  const blob = new Blob([bytes], { type: 'application/pdf' });
                  const url = window.URL.createObjectURL(blob);
                  setAnalysisResult(url);
                }
                setLogs(prev => [...prev, "✓ Clinical Safety Report Generated"]);
              } else if (payload.type === 'error') {
                setError(payload.message);
              }
            } catch (e) {
              console.error("Parse error:", e, jsonStr);
            }
          }
        }
      }

    } catch (err) {
      console.error(err);
      setError("Analysis failed. Ensure backend services are running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen p-8 max-w-5xl mx-auto bg-slate-50">
      <header className="mb-10 text-center">
        <h1 className="text-4xl font-extrabold text-blue-800 flex items-center justify-center gap-2">
          <Activity className="w-10 h-10" /> MedGuard Pro
        </h1>
        <p className="text-slate-500 mt-2 font-medium">Production-Grade Medication Safety Intelligence</p>
      </header>

      <div className="grid md:grid-cols-2 gap-8">
        {/* Patient Data Upload */}
        <section className="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
          <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-slate-800">
            <Upload className="w-5 h-5 text-blue-600" /> Patient Profile
          </h2>
          <input
            type="file"
            accept=".json"
            onChange={(e) => handleFileUpload(e, 'patient')}
            className="block w-full text-sm text-slate-500
              file:mr-4 file:py-2 file:px-4
              file:rounded-full file:border-0
              file:text-sm file:font-semibold
              file:bg-blue-50 file:text-blue-700
              hover:file:bg-blue-100 mb-4 cursor-pointer"
          />

          {patientData && (
            <div className="mt-4 p-4 bg-slate-50 rounded-xl text-sm border border-slate-100">
              <h3 className="font-bold text-slate-700 mb-2">Patient Details:</h3>
              <pre className="whitespace-pre-wrap text-[10px] text-slate-600 font-mono">
                {JSON.stringify(patientData, null, 2)}
              </pre>
            </div>
          )}
        </section>

        {/* Medication Data Upload */}
        <section className="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
          <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-slate-800">
            <FileText className="w-5 h-5 text-emerald-600" /> Medications
          </h2>
          <input
            type="file"
            accept=".json"
            onChange={(e) => handleFileUpload(e, 'medication')}
            className="block w-full text-sm text-slate-500
              file:mr-4 file:py-2 file:px-4
              file:rounded-full file:border-0
              file:text-sm file:font-semibold
              file:bg-emerald-50 file:text-emerald-700
              hover:file:bg-emerald-100 mb-4 cursor-pointer"
          />

          {medicationData.length > 0 && (
            <div className="mt-4 p-4 bg-slate-50 rounded-xl text-sm border border-slate-100">
              <h3 className="font-bold text-slate-700 mb-2">Medication List ({medicationData.length}):</h3>
              <ul className="list-none space-y-2">
                {medicationData.map((med, idx) => (
                  <li key={idx} className="flex items-center gap-2 text-xs text-slate-600 bg-white p-2 rounded shadow-sm">
                    <CheckCircle className="w-3 h-3 text-emerald-500" />
                    <span className="font-semibold">{med.brand_name || med.drug_name || med.name}</span>
                    {med.dose ? <span className="text-slate-400">({med.dose})</span> : ''}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      </div>

      {/* Real-time Logs Section */}
      {(loading || logs.length > 0) && (
        <div className="mt-10 bg-slate-900 rounded-2xl p-6 shadow-xl border border-slate-800">
          <h2 className="text-sm font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
            <Activity className="w-4 h-4 text-blue-400 animate-pulse" /> Clinical Intelligence Logs
          </h2>
          <div className="space-y-2 font-mono text-sm h-48 overflow-y-auto scrollbar-hide">
            {logs.map((log, i) => (
              <div key={i} className="text-slate-300 flex items-start gap-2 border-l-2 border-slate-700 pl-3 py-1">
                <span className="text-slate-600 text-[10px] mt-0.5">[{new Date().toLocaleTimeString()}]</span>
                <span className={log.startsWith('❌') ? 'text-red-400' : log.startsWith('⚠') ? 'text-amber-400' : log.startsWith('✓') ? 'text-emerald-400' : ''}>
                  {log}
                </span>
              </div>
            ))}
            {loading && (
              <div className="text-blue-400 animate-pulse flex items-center gap-2 pl-3">
                <span className="w-2 h-2 bg-blue-400 rounded-full animate-ping"></span>
                Processing complex medical logic...
              </div>
            )}
          </div>
        </div>
      )}

      {/* Action Area */}
      <div className="mt-8 text-center">
        {error && (
          <div className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl border border-red-100 flex items-center justify-center gap-2 font-medium">
            <AlertTriangle className="w-5 h-5" /> {error}
          </div>
        )}

        <button
          onClick={handleAnalyze}
          disabled={loading || !patientData || medicationData.length === 0}
          className={`px-12 py-4 rounded-full text-white font-bold shadow-xl transition-all
            ${loading || !patientData || medicationData.length === 0
              ? 'bg-slate-300 cursor-not-allowed text-slate-500'
              : 'bg-blue-600 hover:bg-blue-700 hover:scale-105 active:scale-95 shadow-blue-200'}`}
        >
          {loading ? 'Running AI Safety Audit...' : 'Start Safety Analysis'}
        </button>
      </div>

      {/* Results */}
      {analysisResult && (
        <div className="mt-12 p-8 bg-white rounded-3xl border border-emerald-100 shadow-2xl text-center animate-in fade-in slide-in-from-bottom-5 duration-500">
          <div className="w-20 h-20 bg-emerald-50 rounded-full flex items-center justify-center mx-auto mb-6">
            <CheckCircle className="w-12 h-12 text-emerald-500" />
          </div>
          <h2 className="text-3xl font-black text-slate-800 mb-2">Analysis Complete</h2>
          <p className="text-slate-500 mb-8 max-w-md mx-auto">
            The multi-agent system has finalized its safety review and generated a production-grade report.
          </p>

          <div className="flex flex-col sm:flex-row gap-4 justify-center items-center mb-8">
            <a
              href={analysisResult}
              download="MedGuard_Safety_Report.pdf"
              className="inline-flex items-center gap-2 px-8 py-4 bg-emerald-500 text-white rounded-2xl font-bold hover:bg-emerald-600 transition-all shadow-lg shadow-emerald-100"
            >
              <Download className="w-5 h-5" /> Download PDF Report
            </a>
            <button
              onClick={() => window.open(analysisResult, '_blank')}
              className="inline-flex items-center gap-2 px-8 py-4 bg-slate-100 text-slate-700 rounded-2xl font-bold hover:bg-slate-200 transition-all"
            >
              View Fullscreen
            </button>
          </div>

          <div className="rounded-2xl overflow-hidden border border-slate-100 bg-slate-50 shadow-inner p-2">
            <iframe
              src={analysisResult}
              className="w-full h-[700px] border-none rounded-xl bg-white"
              title="Report Preview"
            />
          </div>
        </div>
      )}
    </div>
  );
}


export default App;
