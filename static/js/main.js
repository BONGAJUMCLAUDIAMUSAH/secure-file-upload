// Dark Mode Toggle
function initDarkMode() {
  const darkMode = localStorage.getItem('darkMode') === 'enabled';
  if (darkMode) {
    document.body.classList.add('dark');
    document.getElementById('darkToggle').textContent = '☀️';
  }
}

function toggleDarkMode() {
  document.body.classList.toggle('dark');
  const isDark = document.body.classList.contains('dark');
  localStorage.setItem('darkMode', isDark ? 'enabled' : 'disabled');
  document.getElementById('darkToggle').textContent = isDark ? '☀️' : '🌙';
}

// Dashboard Charts (Chart.js)
function initDashboardCharts(statsData) {
  const ctx = document.getElementById('statusChart').getContext('2d');
  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Safe', 'Warning', 'Blocked'],
      datasets: [{
        data: [statsData.safe, statsData.warning, statsData.blocked],
        backgroundColor: ['#198754', '#ffc107', '#dc3545']
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { position: 'bottom' } }
    }
  });
}

// File size formatter
function formatFileSize(bytes) {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Export to CSV confirmation
function confirmExport() {
  return confirm('Export scan history to CSV?');
}

// Delete confirmation
function confirmDelete(id, filename) {
  return confirm(`Delete scan record for "${filename}"?`);
}

document.addEventListener('DOMContentLoaded', initDarkMode);
