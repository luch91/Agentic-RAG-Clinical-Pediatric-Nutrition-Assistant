import React, { useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:5000";

const STEP_LABELS = [
  "Intake & Consent",
  "Baseline DRI",
  "Therapy Adjustments",
  "Biochemical Context",
  "Drug-Nutrient",
  "Food Sources",
  "Meal Plan"
];

const STATUS_TO_STEP = {
  therapy_steps_1_to_5_complete: 5,
  therapy_complete: 7
};

function formatTime(ts) {
  try {
    return new Date(ts).toLocaleTimeString();
  } catch {
    return "";
  }
}

function formatValue(value) {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "object") return JSON.stringify(value, null, 2);
  return String(value);
}

function SectionRenderer({ section }) {
  if (!section) return null;
  if (section.type === "key_value") {
    const entries = Object.entries(section.data || {});
    return (
      <div className="kv">
        {entries.map(([k, v]) => (
          <div className="kv-row" key={k}>
            <div className="kv-key">{k}</div>
            <div className="kv-val">{String(v ?? "")}</div>
          </div>
        ))}
      </div>
    );
  }
  if (section.type === "table") {
    return (
      <div className="table" style={{ "--cols": section.columns.length }}>
        <div className="table-head" style={{ "--cols": section.columns.length }}>
          {section.columns.map((c) => (
            <div className="th" key={c}>{c}</div>
          ))}
        </div>
        {section.rows.map((row, idx) => (
          <div className="table-row" style={{ "--cols": section.columns.length }} key={idx}>
            {section.columns.map((c) => (
              <div className="td" key={c}>{String(row?.[c] ?? "")}</div>
            ))}
          </div>
        ))}
      </div>
    );
  }
  if (section.type === "list") {
    return (
      <ul className="list">
        {(section.items || []).map((item, idx) => (
          <li key={idx}>{String(item)}</li>
        ))}
      </ul>
    );
  }
  if (section.type === "mapping") {
    return (
      <div className="mapping">
        {Object.entries(section.data || {}).map(([k, v]) => (
          <div className="mapping-row" key={k}>
            <div className="mapping-key">{k}</div>
            <div className="mapping-val">
              {Array.isArray(v) ? v.map((x, i) => (
                <div className="pill" key={i}>{typeof x === "string" ? x : JSON.stringify(x)}</div>
              )) : String(v)}
            </div>
          </div>
        ))}
      </div>
    );
  }
  return (
    <pre className="mono">{JSON.stringify(section.data ?? section, null, 2)}</pre>
  );
}

function EvidencePanel({ citations, coverage }) {
  if (!citations) return <div className="empty">No evidence attached yet.</div>;
  return (
    <div className="evidence">
      {coverage && (
        <div className="coverage">
          <div className="coverage-title">Coverage</div>
          <div className="coverage-grid">
            {Object.entries(coverage).map(([k, v]) => (
              <div className="coverage-item" key={k}>
                <span className="dot" data-ok={Boolean(v)}></span>
                <span>{k}</span>
              </div>
            ))}
          </div>
        </div>
      )}
      {Object.entries(citations).map(([group, items]) => (
        <div className="evidence-group" key={group}>
          <div className="evidence-title">{group}</div>
          <ul className="list">
            {(items || []).map((x, i) => (
              <li key={i}>{typeof x === "string" ? x : JSON.stringify(x)}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function Stepper({ status }) {
  const step = STATUS_TO_STEP[status] || 1;
  return (
    <div className="stepper">
      {STEP_LABELS.map((label, idx) => (
        <div className="step" key={label} data-active={idx + 1 <= step}>
          <div className="step-index">{idx + 1}</div>
          <div className="step-label">{label}</div>
        </div>
      ))}
    </div>
  );
}

function ChatMessage({ msg, index, onTabChange, activeTab }) {
  const isAssistant = msg.role === "assistant";
  const report = msg.payload?.report;
  const downgradedReport = msg.payload?.recommendation_payload?.payload?.report;
  const reportToRender = report || downgradedReport;
  const shouldShowTabs = Boolean(reportToRender);
  return (
    <div className={`msg ${isAssistant ? "assistant" : "user"}`}>
      <div className="msg-header">
        <div className="badge">{isAssistant ? "Assistant" : "You"}</div>
        <div className="time">{formatTime(msg.timestamp)}</div>
      </div>
      <div className="msg-body">{msg.text}</div>
      {isAssistant && shouldShowTabs && (
        <div className="tabs">
          <div className="tablist">
            {["Narrative", "Details", "Evidence"].map((label, i) => (
              <button
                key={label}
                className={activeTab === i ? "tab active" : "tab"}
                onClick={() => onTabChange(index, i)}
              >
                {label}
              </button>
            ))}
          </div>
          <div className="tabpane">
            {activeTab === 0 && (
              <div className="narrative">
                <div className="lead">{msg.payload?.summary_text || "Therapy response prepared."}</div>
                {msg.payload?.message && <div className="note">{msg.payload.message}</div>}
              </div>
            )}
            {activeTab === 1 && (
              <div className="report">
                {reportToRender.sections?.map((section) => (
                  <div className="section" key={section.id}>
                    <div className="section-title">{section.title}</div>
                    <SectionRenderer section={section} />
                  </div>
                ))}
              </div>
            )}
            {activeTab === 2 && (
              <EvidencePanel
                citations={reportToRender?.citations || msg.payload?.citations}
                coverage={reportToRender?.evidence_coverage}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [sessionId, setSessionId] = useState("");
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [lastProfile, setLastProfile] = useState(null);
  const [lastStatus, setLastStatus] = useState("new");
  const [tabs, setTabs] = useState({});

  const activeProfile = useMemo(() => {
    if (messages.length === 0) return lastProfile;
    const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant");
    const summary = lastAssistant?.payload?.report?.patient_summary || lastProfile;
    if (!summary) return summary;
    return {
      ...summary,
      diagnosis: summary.therapy_area || summary.diagnosis
    };
  }, [messages, lastProfile]);

  const activeReport = useMemo(() => {
    const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant");
    return lastAssistant?.payload?.report || null;
  }, [messages]);

  const handleTabChange = (index, tab) => {
    setTabs((prev) => ({ ...prev, [index]: tab }));
  };

  const sendMessage = async () => {
    if (!input.trim()) return;
    const userMessage = {
      role: "user",
      text: input.trim(),
      timestamp: new Date().toISOString()
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId || undefined, query: userMessage.text })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.error || "Request failed");

      const payload = data.response?.payload || data.response || {};
      const followup = data.response?.followup?.question;
      const messageText =
        data.response?.message ||
        payload.message ||
        payload.summary_text ||
        followup ||
        "Response ready.";
      const assistantMessage = {
        role: "assistant",
        text: messageText,
        payload,
        timestamp: new Date().toISOString()
      };

      setSessionId(data.session_id || sessionId);
      setLastProfile(data.profile || lastProfile);
      setLastStatus(payload.status || data.response?.status || lastStatus);
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      const assistantMessage = {
        role: "assistant",
        text: `Error: ${err.message}`,
        timestamp: new Date().toISOString()
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <div className="bg-glow"></div>
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">NI</div>
          <div>
            <div className="brand-title">Nutri-Intel</div>
            <div className="brand-sub">AI‑powered pediatric clinical nutrition, grounded in evidence</div>
          </div>
        </div>
        <div className="session">
          <div className="session-label">Session</div>
          <div className="session-id">{sessionId || "new"}</div>
        </div>
      </header>

      <main className="layout">
        <section className="main">
          <div className="panel chat">
            <div className="panel-title">Conversation</div>
            <div className="messages">
              {messages.length === 0 && (
                <div className="empty">
                  Ask a clinical nutrition question to begin. The assistant will guide intake and show evidence.
                </div>
              )}
              {messages.map((msg, idx) => (
                <ChatMessage
                  key={idx}
                  msg={msg}
                  index={idx}
                  activeTab={tabs[idx] ?? 0}
                  onTabChange={handleTabChange}
                />
              ))}
            </div>
            <div className="composer">
              <input
                placeholder="Ask about therapy, nutrients, or meal planning..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              />
              <button onClick={sendMessage} disabled={loading}>
                {loading ? "Sending..." : "Send"}
              </button>
            </div>
          </div>
        </section>

        <aside className="side">
          <div className="panel profile">
            <div className="panel-title">Profile Summary</div>
            {activeProfile ? (
              <div className="kv">
                {Object.entries(activeProfile).map(([k, v]) => (
                  <div className="kv-row" key={k}>
                    <div className="kv-key">{k}</div>
                    <div className="kv-val mono">{formatValue(v)}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty">No profile data yet.</div>
            )}
          </div>

          <div className="panel">
            <div className="panel-title">Therapy Flow</div>
            <Stepper status={lastStatus} />
          </div>

          <div className="panel">
            <div className="panel-title">Evidence Coverage</div>
            <div className="coverage-grid">
              {[
                "dri",
                "therapy_primary",
                "drug_nutrient",
                "fct",
                "biochemical"
              ].map((label) => {
                const ok = Boolean(activeReport?.evidence_coverage?.[label]);
                return (
                  <div className="coverage-item" key={label}>
                    <span className="dot" data-ok={ok}></span>
                    <span>{label}</span>
                  </div>
                );
              })}
              <div className="coverage-note">Updates after the first evidence-backed response.</div>
            </div>
          </div>

          <div className="panel">
            <div className="panel-title">Sources</div>
            {activeReport?.citations ? (
              <div className="sources">
                {Object.entries(activeReport.citations).map(([group, items]) => (
                  <div className="sources-group" key={group}>
                    <div className="sources-title">{group}</div>
                    <ul className="list">
                      {(items || []).map((item, idx) => (
                        <li key={idx}>{typeof item === "string" ? item : JSON.stringify(item)}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty">No citations available yet.</div>
            )}
          </div>
        </aside>
      </main>
    </div>
  );
}
