/* auth.js — shared across every protected page */

function requireLogin(){
  if (!localStorage.getItem("nexus_token")) window.location.href = "index.html";
}

function getStudentInfo(){
  return {
    name: localStorage.getItem("nexus_name") || "Student",
    roll_no: localStorage.getItem("nexus_roll") || "—"
  };
}

function logout(){
  localStorage.removeItem("nexus_token");
  localStorage.removeItem("nexus_name");
  localStorage.removeItem("nexus_roll");
  window.location.href = "index.html";
}

function renderSidebar(activePage){
  const { name, roll_no } = getStudentInfo();
  const links = [
    { href: "dashboard.html", label: "Dashboard" },
    { href: "attendance.html", label: "Attendance" },
    { href: "assignments.html", label: "Assignments" },
    { href: "timetable.html", label: "Timetable" },
    { href: "calendar.html", label: "Calendar" },
    { href: "notes.html", label: "Notes & PDFs" },
    { href: "chatbot.html", label: "AI Assistant" }
  ];
  const navHtml = links.map(l =>
    `<a href="${l.href}" class="${activePage === l.href ? "active" : ""}">${l.label}</a>`
  ).join("");

  document.getElementById("sidebar").innerHTML = `
    <div class="sidebar-topbar">
      <div class="brand">NEXUS_CAMPUS</div>
      <button class="theme-toggle-btn" title="Toggle theme"></button>
    </div>
    <div class="live-clock"><span class="dot"></span><span id="live-clock-text">--:--:--</span></div>
    <div class="student-badge">
      <b>${name}</b>
      <span>Roll No: ${roll_no}</span>
    </div>
    <nav class="nav"><div class="nav-pill"></div>${navHtml}</nav>
    <button class="logout-btn" onclick="logout()">↩ Log out</button>
  `;

  // theme toggle
  if (window.NexusTheme) window.NexusTheme.wireButton(document.querySelector(".theme-toggle-btn"));

  // live ticking clock
  const clockEl = document.getElementById("live-clock-text");
  function tick(){
    clockEl.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  }
  tick();
  setInterval(tick, 1000);

  // liquid-glass sliding pill: morphs to whichever link is active/hovered
  const nav = document.querySelector(".nav");
  const pill = document.querySelector(".nav-pill");
  const activeLink = nav.querySelector("a.active");

  function movePillTo(el){
    if (!el || !pill) return;
    pill.style.top = el.offsetTop + "px";
    pill.style.height = el.offsetHeight + "px";
    pill.style.opacity = "1";
  }

  nav.querySelectorAll("a").forEach((a) => {
    a.addEventListener("mouseenter", () => movePillTo(a));
    a.addEventListener("mouseleave", () => movePillTo(activeLink));
  });

  // position once fonts/layout settle
  requestAnimationFrame(() => movePillTo(activeLink));
  window.addEventListener("load", () => movePillTo(activeLink));
}
