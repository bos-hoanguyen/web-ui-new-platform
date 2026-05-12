async function loadUserInfo() {
  try {
    const data = await initAuthNav();
    if (!data) {
      window.location.href = '/login';
      return;
    }

    document.getElementById('username').textContent = data.username;

    const created = new Date(data.created_at);
    document.getElementById('createdAt').textContent = created.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });

    if (data.jira_token) {
      document.getElementById('jiraToken').value = data.jira_token;
    }
  } catch (error) {
    console.error('Failed to load user info:', error);
    window.location.href = '/login';
  }
}

const form = document.getElementById('jiraForm');
const errorMessage = document.getElementById('errorMessage');
const successMessage = document.getElementById('successMessage');
const submitBtn = document.getElementById('submitBtn');

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  const jiraToken = document.getElementById('jiraToken').value;

  errorMessage.classList.remove('show');
  successMessage.classList.remove('show');

  submitBtn.disabled = true;
  submitBtn.textContent = 'Updating...';

  try {
    const response = await fetch('/auth/update-jira-token', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ jira_token: jiraToken }),
    });

    if (response.ok) {
      successMessage.textContent = 'Jira token updated successfully!';
      successMessage.classList.add('show');
      return;
    }

    const errorMsg = await getAuthErrorMessage(response, 'Update failed');
    errorMessage.textContent = errorMsg;
    errorMessage.classList.add('show');
  } catch (error) {
    errorMessage.textContent = getAuthNetworkErrorMessage(error);
    errorMessage.classList.add('show');
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = 'Update Jira Token';
  }
});

loadUserInfo();
