/* ============================================================
   api.js — talks to the backend, falls back to mock data.

   Your backend just needs to implement:
     POST /api/login        { username, password } -> { token, name, roll_no }
     GET  /api/attendance   -> { percentage, records: [{date, status}] }
     GET  /api/assignments  -> [{ id, title, subject, due_date, status }]
     POST /api/assignments/:id/submit  { text } -> { status: "submitted" }
     GET  /api/timetable    -> { days, periods, grid }
     POST /api/chatbot      { message } -> { reply }

   Until then (or if the backend is unreachable), every function
   below automatically falls back to realistic mock data, so the
   whole app works standalone right now.
   ============================================================ */

const API_BASE_URL = ""; // same-origin — works with server.py out of the box.
                          // Point this at your friend's real backend URL later,
                          // e.g. "https://your-backend.example.com"
const USE_MOCK_IF_UNREACHABLE = true;

function getToken(){ return localStorage.getItem("nexus_token"); }

async function apiRequest(path, options = {}){
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

/* ---------------- MOCK DATA (fallback only) ---------------- */
const MOCK = {
  login(username){
    return { token: "mock-token-123", name: username || "Test Student", roll_no: "21CS045" };
  },
  attendance(){
    const records = [];
    const today = new Date();
    for (let i = 29; i >= 0; i--) {
      const d = new Date(today);
      d.setDate(d.getDate() - i);
      records.push({ date: d.toISOString().slice(0, 10), status: Math.random() > 0.15 ? "present" : "absent" });
    }
    const present = records.filter(r => r.status === "present").length;
    return { percentage: Math.round((present / records.length) * 100), records };
  },
  assignments(){
    return [
      { id: 1, title: "Data Structures — Assignment 3", subject: "CS201", due_date: "2026-08-12", status: "pending" },
      { id: 2, title: "DBMS Normalization Worksheet",   subject: "CS304", due_date: "2026-08-09", status: "overdue" },
      { id: 3, title: "OS Scheduling Report",           subject: "CS310", due_date: "2026-08-16", status: "pending" },
      { id: 4, title: "Web Dev Lab 4 — Forms",          subject: "CS221", due_date: "2026-07-30", status: "submitted" }
    ];
  },
  timetable(){
    return {
      days: ["Mon", "Tue", "Wed", "Thu", "Fri"],
      periods: ["9:00", "10:00", "11:00", "12:00", "2:00", "3:00"],
      grid: [
        ["DSA", "DBMS", "OS", "Lunch", "Web Dev", "Elective"],
        ["DBMS", "DSA", "Web Dev", "Lunch", "OS", "Lab"],
        ["OS", "Elective", "DSA", "Lunch", "DBMS", "Lab"],
        ["Web Dev", "OS", "DBMS", "Lunch", "DSA", "Elective"],
        ["Lab", "Lab", "Elective", "Lunch", "DSA", "DBMS"]
      ]
    };
  },
  chatbot(){
    const canned = [
      "Based on your notes, that topic covers three main points. Want a fuller summary?",
      "You're at a solid attendance percentage this month — keep it up.",
      "That assignment is due soon — I'd recommend starting the outline today.",
      "I can summarize any subject's notes once the backend is connected to Gemini."
    ];
    return { reply: canned[Math.floor(Math.random() * canned.length)] };
  }
};

/* ---------------- Public API functions ---------------- */
async function loginRequest(username, password){
  try {
    return await apiRequest("/api/login", { method: "POST", body: JSON.stringify({ username, password }) });
  } catch (e) {
    if (!USE_MOCK_IF_UNREACHABLE) throw e;
    console.warn("Backend unreachable, using mock login:", e.message);
    return MOCK.login(username);
  }
}

async function getAttendance(){
  try { return await apiRequest("/api/attendance"); }
  catch (e) {
    if (!USE_MOCK_IF_UNREACHABLE) throw e;
    console.warn("Backend unreachable, using mock attendance:", e.message);
    return MOCK.attendance();
  }
}

async function getAssignments(){
  try { return await apiRequest("/api/assignments"); }
  catch (e) {
    if (!USE_MOCK_IF_UNREACHABLE) throw e;
    console.warn("Backend unreachable, using mock assignments:", e.message);
    return MOCK.assignments();
  }
}

async function submitAssignment(id, text){
  try { return await apiRequest(`/api/assignments/${id}/submit`, { method: "POST", body: JSON.stringify({ text }) }); }
  catch (e) {
    if (!USE_MOCK_IF_UNREACHABLE) throw e;
    console.warn("Backend unreachable, mock-submitting:", e.message);
    return { status: "submitted" };
  }
}

async function getTimetable(){
  try { return await apiRequest("/api/timetable"); }
  catch (e) {
    if (!USE_MOCK_IF_UNREACHABLE) throw e;
    console.warn("Backend unreachable, using mock timetable:", e.message);
    return MOCK.timetable();
  }
}

async function sendChatMessage(message){
  try { return await apiRequest("/api/chatbot", { method: "POST", body: JSON.stringify({ message }) }); }
  catch (e) {
    if (!USE_MOCK_IF_UNREACHABLE) throw e;
    console.warn("Backend unreachable, using mock chatbot reply:", e.message);
    return MOCK.chatbot();
  }
}
