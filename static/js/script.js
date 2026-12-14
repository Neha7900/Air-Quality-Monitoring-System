const $ = (id) => document.getElementById(id);
function setText(id, value) { const el = $(id); if (el) el.textContent = value ?? "--"; }
function updateDashboard(d) {
  setText("coPpm", d.co_ppm == null ? "--" : Number(d.co_ppm).toFixed(2));
  setText("coRaw", d.co_raw);
  setText("coVoltage", d.co_voltage == null ? "--" : Number(d.co_voltage).toFixed(3));
  setText("mqPpm", d.mq135_ppm == null ? "--" : Number(d.mq135_ppm).toFixed(2));
  setText("mqRaw", d.mq135_raw);
  setText("mqVoltage", d.mq135_voltage == null ? "--" : Number(d.mq135_voltage).toFixed(3));
  setText("iaqiValue", d.iaqi);
  setText("scoreLarge", d.iaqi);
  setText("alertTitle", d.category);
  setText("alertText", d.alert);
  setText("lastUpdated", d.timestamp || "Waiting for data");
  setText("connectionText", d.connected ? "Arduino connected" : "Arduino disconnected");
  const pill = $("connectionPill");
  if (pill) pill.classList.toggle("offline", !d.connected);
  const score = Number(d.iaqi || 0);
  const circle = $("scoreCircle");
  if (circle) circle.dataset.level = score <= 50 ? "good" : score <= 100 ? "moderate" : score <= 150 ? "poor" : score <= 200 ? "verypoor" : "severe";
  const chip = $("categoryChip");
  if (chip) chip.dataset.level = circle?.dataset.level || "good";
  const banner = $("alertBanner");
  if (banner) banner.dataset.level = circle?.dataset.level || "good";
  if ($("coMeter")) $("coMeter").style.width = Math.min(100, (Number(d.co_raw || 0) / 1023) * 100) + "%";
  if ($("mqMeter")) $("mqMeter").style.width = Math.min(100, (Number(d.mq135_raw || 0) / 1023) * 100) + "%";
}
async function refreshDashboard() {
  try {
    const response = await fetch("/api/latest", { cache: "no-store" });
    if (!response.ok) throw new Error("Unable to fetch live readings");
    updateDashboard(await response.json());
  } catch (error) {
    setText("connectionText", "Dashboard API unavailable");
    console.error(error);
  }
}
refreshDashboard();
setInterval(refreshDashboard, 2000);
