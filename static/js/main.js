// Interactive JavaScript Handlers for Internship Management System

document.addEventListener('DOMContentLoaded', () => {

  // Auto dismiss toast notifications after 4 seconds
  const toasts = document.querySelectorAll('.toast');
  toasts.forEach(toast => {
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      setTimeout(() => toast.remove(), 300);
    }, 4000);
  });

  // Mobile Navbar Toggle
  const mobileNavToggle = document.getElementById('mobileNavToggle');
  const navMenu = document.getElementById('navMenu');
  if (mobileNavToggle && navMenu) {
    mobileNavToggle.addEventListener('click', () => {
      navMenu.classList.toggle('active');
    });
  }

  // Sidebar Tab Switching System
  const tabButtons = document.querySelectorAll('[data-tab-target]');
  tabButtons.forEach(button => {
    button.addEventListener('click', () => {
      const targetId = button.getAttribute('data-tab-target');

      // Deactivate active buttons and contents
      document.querySelectorAll('[data-tab-target]').forEach(btn => btn.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));

      // Activate clicked button and target tab
      button.classList.add('active');
      const targetTab = document.getElementById(targetId);
      if (targetTab) {
        targetTab.classList.add('active');
      }
    });
  });

});

// Global Modal Handlers
function openApplyModal(jobId, jobTitle, companyName) {
  const modal = document.getElementById('applyModal');
  if (!modal) return;

  document.getElementById('modalJobId').value = jobId;
  document.getElementById('modalJobTitle').innerText = jobTitle;
  document.getElementById('modalCompanyName').innerText = companyName;

  modal.classList.add('active');
}

function openJobDetailModal(jobId) {
  const modal = document.getElementById('jobDetailModal');
  if (!modal) return;

  fetch(`/internship/${jobId}/json`)
    .then(res => res.json())
    .then(job => {
      document.getElementById('detailTitle').innerText = job.title;
      document.getElementById('detailCompany').innerText = job.company_name;
      document.getElementById('detailLocation').innerText = job.location;
      document.getElementById('detailStipend').innerText = job.stipend;
      document.getElementById('detailType').innerText = job.type;
      document.getElementById('detailDeadline').innerText = job.deadline;
      document.getElementById('detailDescription').innerText = job.description;
      document.getElementById('detailRequirements').innerText = job.requirements || 'No specific requirements listed.';
      
      const applyBtn = document.getElementById('detailApplyBtn');
      if (applyBtn) {
        applyBtn.onclick = () => {
          closeModal('jobDetailModal');
          openApplyModal(job.id, job.title, job.company_name);
        };
      }

      modal.classList.add('active');
    })
    .catch(err => console.error('Error fetching job details:', err));
}

function openStatusModal(appId, studentName, currentStatus, feedback) {
  const modal = document.getElementById('statusModal');
  if (!modal) return;

  document.getElementById('modalAppId').value = appId;
  document.getElementById('modalStudentName').innerText = studentName;
  document.getElementById('modalStatusSelect').value = currentStatus;
  document.getElementById('modalFeedbackText').value = feedback || '';

  modal.classList.add('active');
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.remove('active');
  }
}
